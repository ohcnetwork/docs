import React from 'react';
import TOC from '@theme-original/TOC';
import Translate from '@docusaurus/Translate';

/**
 * Adds an "On this page" heading above the desktop table of contents, like
 * the section labels in Care. The wrapper takes over the sticky positioning
 * (see .care-toc in src/css/care/content.css) so the heading stays in view.
 * It reuses the theme's own translation key for the mobile TOC toggle.
 */
export default function TOCWrapper(props) {
  return (
    <nav className="care-toc" aria-labelledby="care-toc-title">
      <div id="care-toc-title" className="care-toc__title">
        <Translate id="theme.TOCCollapsible.toggleButtonLabel">
          On this page
        </Translate>
      </div>
      <TOC {...props} />
    </nav>
  );
}
