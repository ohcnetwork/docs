import React from 'react';
import Link from '@docusaurus/Link';
import styles from './journey.module.css';

/**
 * The patient journeys of a handbook, drawn as stages from left to right
 * (top to bottom on narrow screens). Each journey links to its page.
 *
 * <JourneyMap stages={[
 *   {title: 'Arrives', journeys: [
 *     {title: 'Outpatient visit', to: '/handbooks/hospital/journeys/outpatient-visit',
 *      who: 'Front office, doctor', text: 'Registration to consultation.'},
 *   ]},
 * ]} />
 */
export default function JourneyMap({stages, label = 'Patient journeys'}) {
  return (
    <nav className={styles.map} aria-label={label}>
      <ol className={styles.stages}>
        {stages.map((stage) => (
          <li key={stage.title} className={styles.stage}>
            <span className={styles.stageTitle}>{stage.title}</span>
            <ul className={styles.journeys}>
              {stage.journeys.map((j) => (
                <li key={j.to}>
                  <Link className={styles.journey} to={j.to}>
                    <span className={styles.journeyTitle}>{j.title}</span>
                    {j.text && <span className={styles.journeyText}>{j.text}</span>}
                    {j.who && <span className={styles.who}>{j.who}</span>}
                  </Link>
                </li>
              ))}
            </ul>
          </li>
        ))}
      </ol>
    </nav>
  );
}
