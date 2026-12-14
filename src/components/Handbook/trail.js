// The way back from a flow page to the handbook that sent the reader there.
// Kept in sessionStorage, so it lasts while the tab is open and the reader
// moves between flow and concept pages.

const KEY = 'care-handbook-trail';

export function readTrail() {
  if (typeof window === 'undefined') return null;
  try {
    return JSON.parse(window.sessionStorage.getItem(KEY) ?? 'null');
  } catch {
    return null;
  }
}

export function writeTrail(trail) {
  if (typeof window === 'undefined') return;
  window.sessionStorage.setItem(KEY, JSON.stringify(trail));
}

export function clearTrail() {
  if (typeof window === 'undefined') return;
  window.sessionStorage.removeItem(KEY);
}

/**
 * Records the trail when a reader follows a link out of a handbook.
 * It keeps every flow of the handbook page, in page order, so the bar on the
 * flow page can offer the next task. The task is the flow card the link is
 * in, or else the last one above it; the way back returns to that task, or to
 * the last heading above the link.
 * @param {Element} link the link the reader followed
 */
export function saveTrail(link) {
  if (typeof window === 'undefined') return;
  const all = [...document.querySelectorAll('[data-handbook-task]')];
  const above = (el) =>
    el.compareDocumentPosition(link) & Node.DOCUMENT_POSITION_FOLLOWING;
  const task =
    link.closest('[data-handbook-task]') ?? all.filter(above).pop() ?? null;
  const headings = [
    ...document.querySelectorAll('article h2[id], article h3[id]'),
  ].filter(above);
  const heading = headings.pop();
  const title = document.querySelector('article h1');
  writeTrail({
    handbookTitle: title?.textContent?.trim() ?? document.title,
    handbookPath: window.location.pathname,
    returnAnchor: task?.id ?? heading?.id ?? '',
    tasks: all.map((el) => ({
      title: el.dataset.flowTitle,
      permalink: el.dataset.flowPermalink,
      anchor: el.id,
    })),
    index: task ? all.indexOf(task) : -1,
  });
}
