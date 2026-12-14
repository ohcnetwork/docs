import React, {useEffect, useState} from 'react';
import Link from '@docusaurus/Link';
import MDXContent from '@theme/MDXContent';
import loaders from '@handbook-flows/loaders';
import useFlow, {anchorFor} from './useFlow';
import styles from './styles.module.css';

/**
 * The flow's video: a poster beside the card's text. Playing it widens the
 * player to the card's full width, at the recordings' own 16:10 shape, so the
 * subtitles at the bottom stay in view.
 */
function Video({id, title, playing, onPlay}) {
  if (playing) {
    return (
      <div className={styles.video}>
        <iframe
          src={`https://www.youtube-nocookie.com/embed/${id}?autoplay=1&rel=0`}
          title={title}
          allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
          referrerPolicy="strict-origin-when-cross-origin"
          allowFullScreen
        />
      </div>
    );
  }
  return (
    <button
      type="button"
      className={styles.videoPoster}
      onClick={onPlay}
      aria-label={`Play the video: ${title}`}>
      <img
        src={`https://i.ytimg.com/vi/${id}/hqdefault.jpg`}
        alt=""
        loading="lazy"
      />
      <span className={styles.play} aria-hidden="true">
        <svg viewBox="0 0 24 24" fill="currentColor">
          <path d="M8 5.5v13l11-6.5z" />
        </svg>
      </span>
    </button>
  );
}

/**
 * The flow page's Steps section; styles.body hides the page's other sections.
 * Phone screenshots get phone width from the site's MDXComponents/Img.
 */
function Steps({id}) {
  const [Body, setBody] = useState(null);
  useEffect(() => {
    let live = true;
    loaders[id]().then((mod) => live && setBody(() => mod.default));
    return () => {
      live = false;
    };
  }, [id]);
  if (!Body) return <p className={styles.loading}>Loading the steps…</p>;
  return (
    <div className={styles.body}>
      <MDXContent>
        <Body />
      </MDXContent>
    </div>
  );
}

/**
 * A flow page, shown inside a handbook.
 * - Default: a card with the flow's title, summary and video; "Show steps"
 *   opens the Steps section of the flow page in place. The video stays.
 * - open: the Steps section is shown from the start.
 * Links out of a handbook remember the way back (see HandbookTrail).
 */
export default function Flow({id, open = false}) {
  const flow = useFlow(id);
  const [expanded, setExpanded] = useState(open);
  const [playing, setPlaying] = useState(false);
  const anchor = anchorFor(id);
  const showVideo = Boolean(flow.video);

  return (
    <section
      id={anchor}
      className={styles.card}
      data-handbook-task=""
      data-flow-title={flow.title}
      data-flow-permalink={flow.permalink}>
      <div className={showVideo && !playing ? styles.top : undefined}>
        <div className={styles.head}>
          <span className={styles.kicker}>Flow</span>
          <Link className={styles.title} to={flow.permalink}>
            {flow.title}
          </Link>
          <p className={styles.description}>{flow.description}</p>
          <div className={styles.actions}>
            {!open && (
              <button
                type="button"
                className={styles.toggle}
                aria-expanded={expanded}
                aria-controls={`${anchor}-steps`}
                onClick={() => setExpanded((v) => !v)}>
                {expanded ? 'Hide steps' : 'Show steps'}
                <svg viewBox="0 0 24 24" aria-hidden="true" className={expanded ? styles.chevronUp : undefined}>
                  <path d="m6 9 6 6 6-6" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </button>
            )}
            <Link className={styles.open} to={flow.permalink}>
              Open the full page
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <path d="M7 17 17 7M8 7h9v9" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </Link>
          </div>
        </div>
        {showVideo && (
          <Video
            id={flow.video}
            title={flow.title}
            playing={playing}
            onPlay={() => setPlaying(true)}
          />
        )}
      </div>
      {expanded && (
        <div id={`${anchor}-steps`}>
          <Steps id={id} />
        </div>
      )}
    </section>
  );
}

/** A plain link to a flow page. Links out of a handbook remember the way back. */
export function FlowLink({id, children}) {
  const flow = useFlow(id);
  return (
    <span
      id={anchorFor(id)}
      data-handbook-task=""
      data-flow-title={flow.title}
      data-flow-permalink={flow.permalink}>
      <Link to={flow.permalink}>{children ?? flow.title}</Link>
    </span>
  );
}
