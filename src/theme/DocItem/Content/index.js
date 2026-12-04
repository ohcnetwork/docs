import React from 'react';
import Content from '@theme-original/DocItem/Content';
import PageActions from '@site/src/components/PageActions';

// The page actions sit outside .theme-doc-markdown, which is the part of the
// page that becomes the Markdown copy, so they never appear in it.
export default function ContentWrapper(props) {
  return (
    <>
      <PageActions />
      <Content {...props} />
    </>
  );
}
