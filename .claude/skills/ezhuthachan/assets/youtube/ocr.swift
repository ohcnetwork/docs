// On-device text, QR code, face and photo finder for video frames, using macOS Vision.
// Nothing leaves the machine and nothing needs installing: blur.py compiles it once with
//   swiftc -O ocr.swift -o <cache>/ez-ocr
// and calls it with a list of PNG frames.
//
// Usage: ez-ocr <image> [<image> ...]
// Prints one JSON object per image, one per line:
//   {"file": path, "w": W, "h": H,
//    "lines":  [{"t": text, "c": confidence, "b": [x, y, w, h], "words": [[start, end, x, y, w, h], ...]}],
//    "codes":  [{"kind": symbology, "b": [x, y, w, h]}],     QR codes and barcodes
//    "faces":  [[x, y, w, h]],
//    "photos": [[x, y, w, h]]}                                  areas that look like a photo, not flat UI
// Boxes are in pixels from the top-left corner. Word offsets count Unicode code points, as Python does.

import CoreGraphics
import Foundation
import ImageIO
import Vision

func pixelBox(_ r: CGRect, _ w: Int, _ h: Int) -> [Int] {
    let x = r.origin.x * CGFloat(w)
    let y = (1 - r.origin.y - r.size.height) * CGFloat(h)
    return [Int(x.rounded()), Int(y.rounded()), Int((r.size.width * CGFloat(w)).rounded()), Int((r.size.height * CGFloat(h)).rounded())]
}

// Areas that look like a photograph or a camera view. Flat UI is made of runs of one exact colour
// with sharp edges; a photo changes a little from one pixel to the next almost everywhere. Each
// 24 px cell (12 px at half size) counts the neighbouring pixels that differ by a small step.
// Tested on 30 November 2026: a camera view scored about 0.8, screens of Care never above 0.6.
func photoBoxes(_ img: CGImage) -> [[Int]] {
    let scale = 2  // work at half size, in grey
    let w = img.width / scale, h = img.height / scale
    guard w > 0, h > 0 else { return [] }
    var buf = [UInt8](repeating: 0, count: w * h)
    let ok: Bool = buf.withUnsafeMutableBytes { raw -> Bool in
        guard let ctx = CGContext(data: raw.baseAddress, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w,
                                  space: CGColorSpaceCreateDeviceGray(), bitmapInfo: CGImageAlphaInfo.none.rawValue) else { return false }
        ctx.interpolationQuality = .medium
        ctx.draw(img, in: CGRect(x: 0, y: 0, width: w, height: h))
        return true
    }
    if !ok { return [] }
    let cell = 12
    let gw = w / cell, gh = h / cell
    var flag = [Bool](repeating: false, count: gw * gh)
    let pairs = Double(cell * (cell - 1))
    for gy in 0..<gh {
        for gx in 0..<gw {
            var soft = 0
            for y in (gy * cell)..<(gy * cell + cell) {
                let row = y * w + gx * cell
                for x in 0..<(cell - 1) {
                    let d = abs(Int(buf[row + x]) - Int(buf[row + x + 1]))
                    if d > 0 && d <= 10 { soft += 1 }
                }
            }
            flag[gy * gw + gx] = Double(soft) / pairs >= 0.6
        }
    }
    // Close small gaps: a cell with 5 or more flagged neighbours counts as flagged.
    var closed = flag
    for gy in 1..<max(1, gh - 1) {
        for gx in 1..<max(1, gw - 1) where !flag[gy * gw + gx] {
            var n = 0
            for dy in -1...1 { for dx in -1...1 where !(dx == 0 && dy == 0) { if flag[(gy + dy) * gw + gx + dx] { n += 1 } } }
            if n >= 5 { closed[gy * gw + gx] = true }
        }
    }
    // Connected areas, kept when at least 4 by 4 cells (about 96 px in the frame) and mostly filled.
    var label = [Int](repeating: -1, count: gw * gh)
    var boxes: [[Int]] = []
    for start in 0..<(gw * gh) where closed[start] && label[start] < 0 {
        var stack = [start]
        label[start] = start
        var minX = gw, minY = gh, maxX = 0, maxY = 0, count = 0
        while let c = stack.popLast() {
            let cx = c % gw, cy = c / gw
            count += 1
            minX = min(minX, cx); maxX = max(maxX, cx); minY = min(minY, cy); maxY = max(maxY, cy)
            for dy in -1...1 {
                for dx in -1...1 {
                    let nx = cx + dx, ny = cy + dy
                    if nx < 0 || ny < 0 || nx >= gw || ny >= gh { continue }
                    let n = ny * gw + nx
                    if closed[n] && label[n] < 0 { label[n] = start; stack.append(n) }
                }
            }
        }
        let bw = maxX - minX + 1, bh = maxY - minY + 1
        if bw >= 4 && bh >= 4 && Double(count) >= 0.35 * Double(bw * bh) {
            let k = cell * scale
            boxes.append([minX * k, minY * k, bw * k, bh * k])
        }
    }
    return boxes
}

func analyse(_ path: String) -> [String: Any] {
    var out: [String: Any] = ["file": path]
    guard let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: path) as CFURL, nil),
          let img = CGImageSourceCreateImageAtIndex(src, 0, nil) else {
        out["error"] = "cannot read image"
        return out
    }
    let w = img.width, h = img.height
    out["w"] = w
    out["h"] = h

    let text = VNRecognizeTextRequest()
    text.recognitionLevel = .accurate
    text.usesLanguageCorrection = false  // keep numbers and names as they are on screen
    let codes = VNDetectBarcodesRequest()
    let faces = VNDetectFaceRectanglesRequest()
    let handler = VNImageRequestHandler(cgImage: img, options: [:])
    do { try handler.perform([text, codes, faces]) } catch {
        out["error"] = "\(error)"
    }

    var lines: [[String: Any]] = []
    for obs in text.results ?? [] {
        guard let top = obs.topCandidates(1).first else { continue }
        let s = top.string
        var words: [[Int]] = []
        var i = s.startIndex
        var offset = 0
        var wordStart: String.Index? = nil
        var wordOffset = 0
        func closeWord(_ end: String.Index, _ endOffset: Int) {
            guard let ws = wordStart else { return }
            if let r = try? top.boundingBox(for: ws..<end) {
                words.append([wordOffset, endOffset] + pixelBox(r.boundingBox, w, h))
            }
            wordStart = nil
        }
        while i < s.endIndex {
            let ch = s[i]
            if ch.isWhitespace {
                closeWord(i, offset)
            } else if wordStart == nil {
                wordStart = i
                wordOffset = offset
            }
            offset += ch.unicodeScalars.count
            i = s.index(after: i)
        }
        closeWord(s.endIndex, offset)
        lines.append(["t": s, "c": Double(top.confidence), "b": pixelBox(obs.boundingBox, w, h), "words": words])
    }
    out["lines"] = lines
    out["codes"] = (codes.results ?? []).map { ["kind": $0.symbology.rawValue, "b": pixelBox($0.boundingBox, w, h)] as [String: Any] }
    out["faces"] = (faces.results ?? []).map { pixelBox($0.boundingBox, w, h) }
    out["photos"] = photoBoxes(img)
    return out
}

let args = Array(CommandLine.arguments.dropFirst())
if args.isEmpty {
    FileHandle.standardError.write("usage: ez-ocr <image> [<image> ...]\n".data(using: .utf8)!)
    exit(2)
}
for path in args {
    let result = analyse(path)
    if let data = try? JSONSerialization.data(withJSONObject: result, options: []), let line = String(data: data, encoding: .utf8) {
        print(line)
        fflush(stdout)
    }
}
