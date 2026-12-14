import React from 'react';
import Content from '@theme-original/DocItem/Content';
import PageActions from '@site/src/components/PageActions';
import HandbookTrail from '@site/src/components/Handbook/HandbookTrail';

// The page actions sit outside .theme-doc-markdown, which is the part of the
// page that becomes the Markdown copy, so they never appear in it. The same
// holds for the handbook bar, shown on a page that a handbook opened.
export default function ContentWrapper(props) {
  return (
    <>
      <HandbookTrail />
      <PageActions />
      <Content {...props} />
    </>
  );
}
