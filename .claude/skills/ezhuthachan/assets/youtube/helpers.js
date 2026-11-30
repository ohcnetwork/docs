// YouTube Studio upload helpers, for the Claude in Chrome tools in the user's own signed-in Chrome.
// Inject the whole file once per page load with javascript_tool on studio.youtube.com; the helpers
// live on window.__yt until the tab navigates. Studio's markup was read on 29 November 2026; if a
// step returns { err }, look at the page and fix the selector here, do not click around it.
//
// One video, in order (upload_queue.py next prints the values):
//   1. await __yt.open()                        opens Create > Upload videos
//   2. file_upload the MP4 into the dialog's file input (find "Filedata"); never click the input
//   3. await __yt.details(title, description, { playlist, altered })
//        altered: "yes" or "no", the user's answer for this batch to YouTube's altered or
//        synthetic content question. Without it the helper stops: the skill does not decide it.
//   4. await __yt.thumbnail()                   finds the custom thumbnail input; then file_upload
//                                               the JPG into it; then await __yt.thumbnailSet()
//   5. await __yt.toSubtitles()                 then file_upload the VTT into the "with timing" input
//   6. await __yt.finish()                      Public, Publish; returns the youtu.be link
//
// There is deliberately no helper that deletes, appeals or answers a strike or removal notice.
// Never confirm a YouTube delete, strike, warning or appeal dialog automatically: show it to the
// user and let them click. (On 30 November 2026 a script confirmed "Deleting this video ... will
// prevent you from appealing" and an appeal was lost.)
window.__yt = {
  sleep: ms => new Promise(r => setTimeout(r, ms)),
  dlg: () => document.querySelector('ytcp-uploads-dialog'),
  async waitFor(fn, ms = 20000) {
    const t = Date.now();
    while (Date.now() - t < ms) { const v = fn(); if (v) return v; await this.sleep(300); }
    return null;
  },
  vis: e => !!(e && e.offsetParent),
  btn(re, root = document) {
    return [...root.querySelectorAll('ytcp-button, button, tp-yt-paper-button')].find(b =>
      re.test((b.innerText || b.getAttribute('aria-label') || '').trim()) && this.vis(b) &&
      !b.hasAttribute('disabled') && b.getAttribute('aria-disabled') !== 'true');
  },
  dismissPopups() {
    const n = this.btn(/^No thanks$/); if (n) n.click();
  },
  // Refuse to act while a dangerous dialog is open; the user handles those.
  guard() {
    const d = [...document.querySelectorAll('ytcp-dialog, tp-yt-paper-dialog, ytcp-confirmation-dialog')].find(e => this.vis(e) &&
      !e.closest('ytcp-uploads-dialog') && /delete|strike|appeal|warning|community guidelines|removed/i.test(e.innerText || ''));
    return d ? { err: 'a delete, strike or removal dialog is open; stop and show it to the user', text: d.innerText.slice(0, 300) } : null;
  },
  setText(box, text) {
    box.focus();
    document.execCommand('selectAll', false);
    document.execCommand('insertText', false, text);
    box.dispatchEvent(new Event('input', { bubbles: true }));
  },
  // Step 1: close leftovers and open the Upload videos dialog.
  async open() {
    const g = this.guard(); if (g) return g;
    this.dismissPopups();
    const share = [...document.querySelectorAll('ytcp-video-share-dialog, ytcp-dialog')].find(e => this.vis(e) && /Video published/.test(e.innerText));
    if (share) { this.btn(/^Close$/, share)?.click(); await this.sleep(800); }
    if (this.vis(this.dlg()) && this.dlg().querySelector('#title-textarea')) return { err: 'an upload dialog is still open' };
    if (/Daily upload limit reached/i.test(document.body.innerText)) return { err: 'daily upload limit reached' };
    [...document.querySelectorAll('button')].find(b => this.vis(b) && b.getAttribute('aria-label') === 'Create')?.click();
    const item = await this.waitFor(() => [...document.querySelectorAll('tp-yt-paper-item')].find(e => this.vis(e) && /Upload videos/.test(e.innerText)), 5000);
    if (!item) return { err: 'no Upload videos menu item' };
    item.click();
    const input = await this.waitFor(() => document.querySelector('ytcp-uploads-dialog input[name=Filedata]'), 8000);
    return { ok: !!input };
  },
  // Step 3: details page: title, description, playlist, not made for kids, altered content.
  async details(title, desc, opts = {}) {
    const g = this.guard(); if (g) return g;
    if (opts.altered !== 'yes' && opts.altered !== 'no') return { err: 'ask the user the altered or synthetic content question for this batch and pass altered: "yes" or "no"' };
    if (!opts.playlist) return { err: 'pass the playlist name' };
    const d = this.dlg();
    if (/Daily upload limit reached/i.test(d?.innerText || '')) return { err: 'daily upload limit reached' };
    const tbox = await this.waitFor(() => d.querySelector('#title-textarea #textbox'), 30000);
    if (!tbox) return { err: 'no title box' };
    await this.sleep(500);
    this.setText(tbox, title);
    const dbox = d.querySelector('#description-textarea #textbox');
    this.setText(dbox, desc);
    d.querySelector('ytcp-video-metadata-playlists ytcp-dropdown-trigger, ytcp-video-metadata-playlists #basics')?.click();
    const esc = opts.playlist.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const cb = await this.waitFor(() => [...document.querySelectorAll('tp-yt-paper-checkbox, ytcp-checkbox-lit')].find(c => this.vis(c) &&
      new RegExp(esc).test(c.closest('li, ytcp-ve, label, div')?.innerText || c.innerText || '')), 6000);
    let pl = 'no-checkbox';
    if (cb) { if (cb.getAttribute('aria-checked') !== 'true') cb.click(); pl = 'ticked'; }
    await this.sleep(300);
    this.btn(/^Done$/)?.click();
    await this.sleep(500);
    d.querySelector('tp-yt-paper-radio-button[name="VIDEO_MADE_FOR_KIDS_NOT_MFK"]')?.click();
    const more = d.querySelector('#toggle-button'); if (more && /Show/.test(more.innerText)) more.click();
    await this.sleep(800);
    const radios = [...d.querySelectorAll('tp-yt-paper-radio-button')];
    const want = opts.altered === 'yes'
      ? radios.find(r => /^Yes, AI was used/.test(r.getAttribute('aria-label') || '')) ||
        radios.find(r => /altered|synthetic/i.test(r.closest('[id], section, div')?.innerText || '') && /^Yes/.test(r.innerText.trim() || r.getAttribute('aria-label') || ''))
      : radios.find(r => /^No/.test(r.getAttribute('aria-label') || '') && /altered|synthetic|AI/i.test(r.closest('[id], section, div')?.innerText || ''));
    want?.click();
    await this.sleep(300);
    return {
      title: tbox.innerText.trim(),
      playlist: d.querySelector('ytcp-video-metadata-playlists')?.innerText.trim().slice(0, 60), pl,
      kids: d.querySelector('tp-yt-paper-radio-button[name="VIDEO_MADE_FOR_KIDS_NOT_MFK"]')?.getAttribute('aria-checked'),
      altered: want ? want.getAttribute('aria-checked') : 'not-found',
      link: d.querySelector('a[href*="youtu.be"]')?.href,
    };
  },
  // Step 4: the custom thumbnail. Returns the state of the uploader; the JPG then goes into its
  // file input with the file_upload tool (find "thumbnail" or "file-loader"). Custom thumbnails
  // need a verified channel; without it Studio shows the upload button disabled.
  async thumbnail() {
    const g = this.guard(); if (g) return g;
    const d = this.dlg();
    const box = await this.waitFor(() => d.querySelector('ytcp-thumbnail-uploader, ytcp-thumbnails-compact-editor-uploader, #still-picker'), 8000);
    if (!box) return { err: 'no thumbnail section on the details page' };
    box.scrollIntoView({ block: 'center' });
    const input = d.querySelector('ytcp-thumbnail-uploader input[type=file], ytcp-thumbnails-compact-editor-uploader input[type=file], input#file-loader');
    const upload = [...box.querySelectorAll('button, ytcp-button, #select-button')].find(b => /upload/i.test(b.innerText || b.getAttribute('aria-label') || ''));
    const disabled = upload && (upload.hasAttribute('disabled') || upload.getAttribute('aria-disabled') === 'true');
    if (disabled || /verify|verification/i.test(box.innerText)) return { err: 'custom thumbnails need a verified channel; ask the user to verify it (Studio > Settings > Channel > Feature eligibility)' };
    return { ok: !!input, input: input ? (input.id || input.name || 'file input') : 'not found' };
  },
  async thumbnailSet() {
    const d = this.dlg();
    const img = await this.waitFor(() => d.querySelector('ytcp-thumbnail-uploader img[src^="blob:"], ytcp-thumbnails-compact-editor-uploader img[src^="blob:"], ytcp-thumbnail-uploader img[src*="data:"]'), 15000);
    return { custom: !!img };
  },
  // Step 5: Video elements > Subtitles > Upload file (leaves the "with timing" dialog open with its file input).
  async toSubtitles() {
    const g = this.guard(); if (g) return g;
    const d = this.dlg();
    d.querySelector('#next-button').click();
    const add = await this.waitFor(() => d.querySelector('#subtitles-button'), 8000);
    if (!add) return { err: 'no subtitles add button' };
    add.click();
    const up = await this.waitFor(() => { const b = document.querySelector('#choose-upload-file'); return this.vis(b) && b; }, 15000);
    if (!up) return { err: 'no Upload file option' };
    this.dismissPopups();
    up.click();
    const input = await this.waitFor(() => document.querySelector('ytve-captions-editor-upload-dialog input[type=file]'), 5000);
    return { ok: !!input };
  },
  // Step 6: save subtitles, go to Visibility, Public, Publish; returns the link.
  async finish() {
    const g = this.guard(); if (g) return g;
    const d = this.dlg();
    const done = await this.waitFor(() => this.btn(/^Done$/), 15000);
    if (!done) return { err: 'no Done in subtitle editor' };
    await this.sleep(1000);
    done.click();
    await this.waitFor(() => !this.vis(document.querySelector('ytve-captions-editor-upload-dialog')), 8000);
    const subs = await this.waitFor(() => { const t = d.querySelector('ytcp-video-elements')?.innerText || d.innerText; return /English by you/.test(t) && 'English by you'; }, 10000);
    await this.sleep(400);
    d.querySelector('#next-button').click(); await this.sleep(1200);
    d.querySelector('#next-button').click(); await this.sleep(1200);
    const pub = await this.waitFor(() => d.querySelector('tp-yt-paper-radio-button[name="PUBLIC"]'), 8000);
    if (!pub) return { err: 'no Public radio' };
    pub.click(); await this.sleep(500);
    const state = { subtitles: subs || 'not seen', public: pub.getAttribute('aria-checked'), link: d.querySelector('a[href*="youtu.be"]')?.href };
    d.querySelector('#done-button').click();
    // "Publish anyway" appears when Studio's checks are still running; it is not a policy warning.
    const anyway = await this.waitFor(() => this.btn(/^Publish anyway$/) || [...document.querySelectorAll('ytcp-video-share-dialog, ytcp-dialog')].find(e => this.vis(e) && /Video published/.test(e.innerText)), 15000);
    if (anyway && /Publish anyway/.test(anyway.innerText || '')) { anyway.click(); state.anyway = true; }
    const share = await this.waitFor(() => [...document.querySelectorAll('ytcp-video-share-dialog, ytcp-dialog')].find(e => this.vis(e) && /Video published/.test(e.innerText)), 20000);
    state.published = !!share;
    if (share) { this.btn(/^Close$/, share)?.click(); }
    return state;
  },
};
'helpers ready';
