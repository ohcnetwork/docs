import React, {useEffect, useState} from 'react';
import Link from '@docusaurus/Link';
import {useLocation} from '@docusaurus/router';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';
import {useActivePlugin} from '@docusaurus/plugin-content-docs/client';
import {clearTrail, readTrail, saveTrail, writeTrail} from './trail';
import styles from './styles.module.css';

const strip = (p) => (p ?? '').replace(/\/$/, '');

/** On a handbook page: remember the way back when the reader follows a link out. */
function useRememberLinksOut(active) {
  useEffect(() => {
    if (!active) return undefined;
    const onClick = (event) => {
      const link = event.target.closest?.('article a[href^="/"]');
      if (!link || link.closest('nav')) return;
      saveTrail(link);
    };
    document.addEventListener('click', onClick, true);
    return () => document.removeEventListener('click', onClick, true);
  }, [active]);
}

/**
 * On a documentation page that a reader opened from a handbook: the way back
 * to the handbook, and the handbook's next task.
 */
export default function HandbookTrail() {
  const {pathname} = useLocation();
  const {siteConfig} = useDocusaurusContext();
  const plugin = useActivePlugin();
  const handbookIds = (siteConfig.customFields?.handbooks ?? []).map(
    (d) => d.id,
  );
  const onHandbook = handbookIds.includes(plugin?.pluginId);
  const [trail, setTrail] = useState(null);

  useRememberLinksOut(onHandbook);

  useEffect(() => {
    const saved = readTrail();
    if (!saved || onHandbook) return setTrail(null);
    const here = saved.tasks.findIndex(
      (t) => strip(t.permalink) === strip(pathname),
    );
    if (here >= 0 && here !== saved.index) {
      const moved = {...saved, index: here, returnAnchor: saved.tasks[here].anchor};
      writeTrail(moved);
      return setTrail(moved);
    }
    return setTrail(saved);
  }, [pathname, onHandbook]);

  if (!trail) return null;
  const after = trail.index >= 0 ? trail.tasks[trail.index + 1] : undefined;
  const back = trail.returnAnchor
    ? `${trail.handbookPath}#${trail.returnAnchor}`
    : trail.handbookPath;

  return (
    <nav className={styles.trail} aria-label="Handbook">
      <Link className={styles.trailBack} to={back}>
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path d="m12 19-7-7 7-7M19 12H5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        <span>
          Back to <strong>{trail.handbookTitle}</strong>
        </span>
      </Link>
      {trail.index >= 0 && (
        <span className={styles.trailCount}>
          Task {trail.index + 1} of {trail.tasks.length}
        </span>
      )}
      {after && (
        <Link className={styles.trailNext} to={after.permalink}>
          <span>
            Next: <strong>{after.title}</strong>
          </span>
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="m12 5 7 7-7 7M5 12h14" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </Link>
      )}
      <button
        type="button"
        className={styles.trailClose}
        aria-label="Hide the handbook bar"
        onClick={() => {
          clearTrail();
          setTrail(null);
        }}>
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path d="M18 6 6 18M6 6l12 12" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
        </svg>
      </button>
    </nav>
  );
}
