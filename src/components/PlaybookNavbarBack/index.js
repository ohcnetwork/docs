import React from 'react';
import Link from '@docusaurus/Link';
import Translate from '@docusaurus/Translate';
import styles from './styles.module.css';

export default function PlaybookNavbarBack({deployment, onNavigate}) {
  return (
    <div className={styles.playbookNav}>
      <Link
        className={styles.playbookBack}
        to="/intro"
        onClick={onNavigate}
        aria-label="Back to documentation">
        <svg
          className={styles.playbookBackIcon}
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
        <Translate id="playbook.nav.back">Documentation</Translate>
      </Link>
      <span className={styles.playbookBadge}>
        <Translate
          id="playbook.nav.badge"
          values={{deployment: deployment.label}}>
          {'{deployment} playbook'}
        </Translate>
      </span>
    </div>
  );
}
