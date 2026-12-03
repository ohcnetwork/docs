import React, {useEffect, useId, useRef, useState} from 'react';
import {translate} from '@docusaurus/Translate';
import useMarkdownUrl from './useMarkdownUrl';
import styles from './styles.module.css';

const RESET_AFTER_MS = 2000;

function fetchText(path) {
  return fetch(path).then((response) => {
    if (!response.ok) throw new Error(`${response.status} ${path}`);
    return response.text();
  });
}

// The older way to copy, for browsers that refuse the Clipboard API.
function copyWithTextarea(value) {
  const area = document.createElement('textarea');
  area.value = value;
  area.setAttribute('readonly', '');
  area.style.position = 'fixed';
  area.style.opacity = '0';
  document.body.appendChild(area);
  area.select();
  try {
    return document.execCommand('copy');
  } finally {
    area.remove();
  }
}

// Browsers allow a clipboard write only while the click is still being
// handled. If the text has not arrived yet, hand Safari and Chrome the
// pending text as a ClipboardItem; otherwise write the text, and as a last
// resort fall back to execCommand.
async function copyMarkdown(textPromise) {
  if (typeof ClipboardItem !== 'undefined' && navigator.clipboard?.write) {
    try {
      const blob = textPromise.then((t) => new Blob([t], {type: 'text/plain'}));
      await navigator.clipboard.write([new ClipboardItem({'text/plain': blob})]);
      return;
    } catch {
      // Try the next way.
    }
  }
  const text = await textPromise;
  try {
    await navigator.clipboard.writeText(text);
  } catch (error) {
    if (!copyWithTextarea(text)) throw error;
  }
}

function askUrl(base, markdownUrl) {
  const prompt = `Read ${markdownUrl} and answer my questions about it. It is a page of the documentation for Care, an open-source EMR.`;
  return `${base}${encodeURIComponent(prompt)}`;
}

function CopyIcon() {
  return (
    <svg viewBox="0 0 24 24" width="15" height="15" aria-hidden="true">
      <rect x="9" y="9" width="11" height="11" rx="2" fill="none" stroke="currentColor" strokeWidth="2" />
      <path d="M5 15V5a2 2 0 0 1 2-2h8" fill="none" stroke="currentColor" strokeWidth="2" />
    </svg>
  );
}

function ChevronIcon() {
  return (
    <svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true">
      <path d="m6 9 6 6 6-6" fill="none" stroke="currentColor" strokeWidth="2" />
    </svg>
  );
}

/**
 * "Copy page" and a menu to view the page as Markdown or open it in an AI
 * assistant. Shown only where the build makes a Markdown copy of the page.
 */
export default function PageActions() {
  const markdown = useMarkdownUrl();
  const [status, setStatus] = useState('idle');
  const [open, setOpen] = useState(false);
  const container = useRef(null);
  const loaded = useRef(null);
  const menuId = useId();

  useEffect(() => {
    if (status === 'idle') return undefined;
    const timer = setTimeout(() => setStatus('idle'), RESET_AFTER_MS);
    return () => clearTimeout(timer);
  }, [status]);

  useEffect(() => {
    if (!open) return undefined;
    const onPointerDown = (event) => {
      if (!container.current?.contains(event.target)) setOpen(false);
    };
    const onKeyDown = (event) => {
      if (event.key === 'Escape') {
        setOpen(false);
        container.current?.querySelector('[aria-expanded]')?.focus();
      }
    };
    document.addEventListener('pointerdown', onPointerDown);
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('pointerdown', onPointerDown);
      document.removeEventListener('keydown', onKeyDown);
    };
  }, [open]);

  if (!markdown) return null;

  // Start fetching when the pointer or focus reaches the button, so that the
  // text is usually here by the click and can be written straight away.
  const load = () => {
    if (loaded.current?.path !== markdown.path) {
      const text = fetchText(markdown.path);
      text.catch(() => {
        if (loaded.current?.text === text) loaded.current = null;
      });
      loaded.current = {path: markdown.path, text};
    }
    return loaded.current.text;
  };

  const copy = () => {
    copyMarkdown(load()).then(
      () => setStatus('copied'),
      () => setStatus('failed'),
    );
  };

  const copyLabel = {
    idle: translate({id: 'pageActions.copy', message: 'Copy page'}),
    copied: translate({id: 'pageActions.copied', message: 'Copied'}),
    failed: translate({id: 'pageActions.copyFailed', message: 'Copy failed'}),
  }[status];

  const links = [
    {
      href: markdown.url,
      label: translate({id: 'pageActions.viewMarkdown', message: 'View as Markdown'}),
      hint: translate({id: 'pageActions.viewMarkdown.hint', message: 'Plain text for AI tools'}),
    },
    {
      href: askUrl('https://claude.ai/new?q=', markdown.url),
      label: translate({id: 'pageActions.openClaude', message: 'Open in Claude'}),
      hint: translate({id: 'pageActions.openClaude.hint', message: 'Ask questions about this page'}),
    },
    {
      href: askUrl('https://chatgpt.com/?hints=search&q=', markdown.url),
      label: translate({id: 'pageActions.openChatGPT', message: 'Open in ChatGPT'}),
      hint: translate({id: 'pageActions.openChatGPT.hint', message: 'Ask questions about this page'}),
    },
  ];

  return (
    <div
      className={styles.actions}
      ref={container}
      onBlur={(event) => {
        if (!container.current?.contains(event.relatedTarget)) setOpen(false);
      }}>
      <button
        type="button"
        className={styles.copy}
        onPointerEnter={load}
        onFocus={load}
        onClick={copy}
        title={translate({
          id: 'pageActions.copy.title',
          message: 'Copy this page as Markdown, to paste into an AI assistant',
        })}>
        <CopyIcon />
        <span aria-live="polite">{copyLabel}</span>
      </button>
      <button
        type="button"
        className={styles.toggle}
        aria-expanded={open}
        aria-controls={menuId}
        aria-label={translate({id: 'pageActions.more', message: 'More ways to use this page'})}
        onClick={() => setOpen((value) => !value)}>
        <ChevronIcon />
      </button>
      {/* Always rendered, so the links are in the HTML for agents to find. */}
      <ul id={menuId} className={styles.menu} hidden={!open}>
        {links.map((link) => (
          <li key={link.label}>
            <a
              className={styles.item}
              href={link.href}
              target="_blank"
              rel="noopener noreferrer"
              onClick={() => setOpen(false)}>
              <span className={styles.itemLabel}>{link.label}</span>
              <span className={styles.itemHint}>{link.hint}</span>
            </a>
          </li>
        ))}
      </ul>
    </div>
  );
}
