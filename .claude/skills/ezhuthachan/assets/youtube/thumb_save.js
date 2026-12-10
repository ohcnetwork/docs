// Thumbnail pass, step 2. Paste with javascript_tool after thumb_check.js said AUTO and the JPG went
// into the edit page's thumbnail input with file_upload. It saves and waits for Studio's "Changes
// saved". Save turns grey at once, but that message comes only 4 to 5 s later, and leaving the page
// before it drops the change: on 3 December 2026 about half of 71 thumbnails were lost that way.
// If thumb_check.js found a custom thumbnail, it undoes the upload and saves nothing.
// Returns { file, saved: true } (then upload_queue.py thumbset <order>), { limit: true } when YouTube's
// daily custom-thumbnail limit is reached (stop the pass and go on after it resets), or { err }.
// Ported from session 2026-11-28-draft-pr-review-583d (3 Dec 2026).
await (async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const vis = (e) => !!(e && e.offsetParent);
  const limit = () => /Daily custom thumbnail limit reached/i.test(document.body.innerText);
  const file = document.body.innerText.match(/\b\d{3}\.mp4\b/)?.[0];
  if (window.__pre === "CUSTOM") {
    [...document.querySelectorAll("ytcp-button")].find((b) => /^Undo changes$/.test((b.innerText || "").trim()) && vis(b))?.click();
    await sleep(1000);
    return { file, skipped: "already custom" };
  }
  await sleep(3000);
  let btn;
  for (let i = 0; i < 40 && !limit(); i++) {
    btn = [...document.querySelectorAll("ytcp-button")].find(
      (b) => /^Save$/.test((b.innerText || "").trim()) && vis(b) && b.getAttribute("aria-disabled") !== "true",
    );
    if (btn) break;
    await sleep(500);
  }
  if (!btn || limit()) return { file, limit: limit(), err: "save not enabled" };
  btn.click();
  let saved = false;
  for (let i = 0; i < 60; i++) {
    await sleep(500);
    if (limit()) break;
    const toast = [...document.querySelectorAll("tp-yt-paper-toast, ytcp-toast, #toast, [role=alert]")].filter(vis).map((e) => e.innerText || "").join(" ");
    if (/Changes saved/i.test(toast)) {
      saved = true;
      break;
    }
  }
  await sleep(500);
  return { file, saved, limit: limit() };
})();
