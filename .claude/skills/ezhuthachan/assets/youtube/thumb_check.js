// Thumbnail pass, step 1. Paste with javascript_tool on a video's edit page
// (studio.youtube.com/video/<id>/edit) once it has loaded; upload_queue.py thumbs lists the pages.
// Returns "AUTO <file>" when the video still has a thumbnail YouTube picked ("Select from video" is
// shown), or "CUSTOM <file>" when it already has a custom one. <file> is the uploaded file's name as
// the page shows it (NNN.mp4, the queue's order): check it is the video you meant. The answer is kept
// in window.__pre for thumb_save.js. Ported from session 2026-11-28-draft-pr-review-583d (3 Dec 2026).
await (async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const vis = (e) => !!(e && e.offsetParent);
  for (let i = 0; i < 30 && !document.querySelector("ytcp-video-thumbnail-editor"); i++) await sleep(300);
  // A save right after the page loads failed now and then (an empty error overlay): let it settle.
  await sleep(4000);
  const auto = [...document.querySelectorAll("button, ytcp-button, div[role=button]")].some(
    (b) => vis(b) && /Select from video/.test(b.innerText || b.getAttribute("aria-label") || ""),
  );
  window.__pre = auto ? "AUTO" : "CUSTOM";
  return window.__pre + " " + (document.body.innerText.match(/\b\d{3}\.mp4\b/)?.[0] || "");
})();
