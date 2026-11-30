// Stand-in for a real camera: two cameras that film an invented document, such as a referral letter
// photographed on a desk. Replaces navigator.mediaDevices.getUserMedia/enumerateDevices before Care
// loads. "Integrated Camera" frames the image from further away; "USB Camera" frames it closer. A
// slight drift keeps it looking live. Nothing leaves the page. Inject it before the first page loads,
// with a data: URL of the image in place of the one placeholder below (media.md shows the line).
(() => {
  const img = new Image();
  img.src = "__IMG__";
  const devices = [
    { deviceId: "cam-integrated", kind: "videoinput", label: "Integrated Camera", groupId: "grp-1" },
    { deviceId: "cam-usb", kind: "videoinput", label: "USB Camera", groupId: "grp-2" },
  ].map((d) => ({ ...d, toJSON() { return { ...d }; } }));
  const md = navigator.mediaDevices;
  md.enumerateDevices = async () => devices;
  md.getUserMedia = async (c) => {
    if (!c || !c.video) throw new DOMException("Requested device not found", "NotFoundError");
    try { await img.decode(); } catch (_) {}
    const v = typeof c.video === "object" ? c.video : {};
    const want = v.deviceId && (v.deviceId.exact || v.deviceId.ideal || v.deviceId);
    const close = want === "cam-usb";
    const cv = document.createElement("canvas");
    cv.width = 1920; cv.height = 1080;
    const ctx = cv.getContext("2d");
    const t0 = performance.now();
    const draw = () => {
      const t = (performance.now() - t0) / 1000;
      const dx = Math.sin(t * 0.9) * 5 + Math.sin(t * 2.1) * 1.5;
      const dy = Math.cos(t * 0.7) * 4;
      const r = Math.sin(t * 0.5) * 0.003;
      const s = close ? 1.12 : 0.9;
      ctx.fillStyle = "#5e3a23";
      ctx.fillRect(0, 0, 1920, 1080);
      ctx.save();
      ctx.translate(960 + dx, (close ? 600 : 540) + dy);
      ctx.rotate(r + (close ? 0 : -0.02));
      ctx.scale(s, s);
      ctx.drawImage(img, -960, -540, 1920, 1080);
      ctx.restore();
    };
    draw();
    const timer = setInterval(draw, 33);
    const stream = cv.captureStream(30);
    for (const track of stream.getVideoTracks()) {
      const stop = track.stop.bind(track);
      track.stop = () => { clearInterval(timer); stop(); };
      const settings = track.getSettings.bind(track);
      track.getSettings = () => ({ ...settings(), deviceId: close ? "cam-usb" : "cam-integrated" });
    }
    return stream;
  };
})();
