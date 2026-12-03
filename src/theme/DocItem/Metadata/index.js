import React from 'react';
import Head from '@docusaurus/Head';
import Metadata from '@theme-original/DocItem/Metadata';
import useMarkdownUrl from '@site/src/components/PageActions/useMarkdownUrl';

// Tells agents that read the HTML where the same page is as Markdown.
export default function MetadataWrapper(props) {
  const markdown = useMarkdownUrl();
  return (
    <>
      <Metadata {...props} />
      {markdown && (
        <Head>
          <link rel="alternate" type="text/markdown" href={markdown.url} />
        </Head>
      )}
    </>
  );
}
