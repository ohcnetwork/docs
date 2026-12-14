import React from 'react';
import clsx from 'clsx';
import Link from '@docusaurus/Link';
import {useActivePluginAndVersion} from '@docusaurus/plugin-content-docs/client';
import styles from './journey.module.css';

/**
 * The steps of one journey at the top of its page: who does each step,
 * in order. Each step links to its section further down.
 *
 * <JourneyStrip steps={[
 *   {title: 'Find or register the patient', who: 'Front office', to: '#find-or-register-the-patient'},
 * ]} />
 */
export default function JourneyStrip({steps, label = 'Steps in this journey'}) {
  return (
    <nav className={styles.strip} aria-label={label}>
      <ol className={styles.steps}>
        {steps.map((step, i) => (
          <li key={step.to}>
            <a className={styles.step} href={step.to}>
              <span className={styles.number} aria-hidden="true">
                {i + 1}
              </span>
              <span className={styles.stepText}>
                <span className={styles.stepTitle}>{step.title}</span>
                {step.who && <span className={styles.who}>{step.who}</span>}
              </span>
            </a>
          </li>
        ))}
      </ol>
    </nav>
  );
}

/* Staff groups a Who line can name, and the staff guide (doc id) of each. */
const GUIDES = [
  [/^front office$/i, 'staff/front-office'],
  [/^billing( and cash counter)?$/i, 'staff/billing-and-cash-counter'],
  [/^doctors?$/i, 'staff/doctors'],
  [/^nurses?$/i, 'staff/nurses'],
  [/^(lab and imaging staff|laboratory|lab)$/i, 'staff/laboratory-and-imaging'],
  [/^(pharmacists?|pharmacy)$/i, 'staff/pharmacy'],
  [/^stores?$/i, 'staff/stores'],
  [/^hospital administrators?$/i, 'staff/hospital-administrator'],
];

/* "A (x, y), b or c" -> [{names: ['A'], note: 'x, y'}, {names: ['b', 'c']}].
   Commas inside brackets belong to the note. */
function parseWho(text) {
  const parts = [];
  let depth = 0;
  let current = '';
  for (const ch of text) {
    if (ch === '(') depth += 1;
    if (ch === ')') depth = Math.max(0, depth - 1);
    if (ch === ',' && depth === 0) {
      parts.push(current);
      current = '';
    } else {
      current += ch;
    }
  }
  parts.push(current);
  return parts
    .map((part) => part.trim())
    .filter(Boolean)
    .map((part) => {
      const match = part.match(/^(.*?)\s*\((.*)\)$/);
      const names = (match ? match[1] : part).split(/\s+or\s+/i);
      return {names, note: match ? match[2] : null};
    });
}

const capitalise = (name) => name.charAt(0).toUpperCase() + name.slice(1);

function PeopleIcon({many}) {
  return (
    <svg
      className={styles.whoIcon}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true">
      {many ? (
        <>
          <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" />
          <circle cx="9" cy="7" r="4" />
          <path d="M22 21v-2a4 4 0 0 0-3-3.87" />
          <path d="M16 3.13a4 4 0 0 1 0 7.75" />
        </>
      ) : (
        <>
          <circle cx="12" cy="8" r="5" />
          <path d="M20 21a8 8 0 0 0-16 0" />
        </>
      )}
    </svg>
  );
}

/**
 * Who does a step: shown under the step's heading on a journey page.
 * Each staff group is a chip that links to its staff guide, when the
 * handbook has one. A note in brackets follows the group in plain text.
 *
 * <Who>Hospital administrator (bed), doctor or nurse (departments)</Who>
 */
export function Who({children}) {
  const {activeVersion} = useActivePluginAndVersion() ?? {};
  const docs = activeVersion?.docs ?? [];
  const guidePath = (name) => {
    const guide = GUIDES.find(([pattern]) => pattern.test(name.trim()));
    return guide ? docs.find((doc) => doc.id === guide[1])?.path : undefined;
  };

  if (typeof children !== 'string') {
    return <p className={styles.whoLine}>{children}</p>;
  }

  const groups = parseWho(children);
  const count = groups.reduce((n, group) => n + group.names.length, 0);

  return (
    <div className={styles.whoLine}>
      <PeopleIcon many={count > 1} />
      <span className={styles.visuallyHidden}>Who does this step: </span>
      <ul className={styles.whoList}>
        {groups.map((group, i) => (
          <li key={i} className={styles.whoGroup}>
            {group.names.map((name, j) => {
              const label = capitalise(name.trim());
              const path = guidePath(name);
              return (
                <React.Fragment key={j}>
                  {j > 0 && <span className={styles.whoOr}>or</span>}
                  {path ? (
                    <Link
                      className={clsx(styles.person, styles.personLink)}
                      to={path}>
                      {label}
                    </Link>
                  ) : (
                    <span className={styles.person}>{label}</span>
                  )}
                </React.Fragment>
              );
            })}
            {group.note && (
              <span className={styles.whoNote}>({group.note})</span>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}
