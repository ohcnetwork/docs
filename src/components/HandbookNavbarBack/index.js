import React from 'react';
import Link from '@docusaurus/Link';
import Translate from '@docusaurus/Translate';
import styles from './styles.module.css';

export default function HandbookNavbarBack({handbook, onNavigate}) {
  return (
    <div className={styles.handbookNav}>
      <Link
        className={styles.handbookBack}
        to="/intro"
        onClick={onNavigate}
        aria-label="Back to documentation">
        <svg
          className={styles.handbookBackIcon}
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true">
          <path d="m12 19-7-7 7-7" />
          <path d="M19 12H5" />
        </svg>
        <Translate id="handbook.nav.back">Documentation</Translate>
      </Link>
      <span className={styles.handbookBadge}>
        <Translate
          id="handbook.nav.badge"
          values={{handbook: handbook.label}}>
          {'{handbook} handbook'}
        </Translate>
      </span>
    </div>
  );
}
