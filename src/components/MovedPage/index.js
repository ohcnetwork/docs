import React from 'react';
import Head from '@docusaurus/Head';
import {Redirect} from '@docusaurus/router';
import useBaseUrl from '@docusaurus/useBaseUrl';

/**
 * A page that has moved. The site is served as static files, so an old
 * address gets this page: it sends the reader to the new address, also
 * without JavaScript, and tells search engines where the page lives now.
 * Keep these while older pages (such as the unmaintained 3.0 docs) and
 * outside links still point to the old address.
 */
export default function MovedPage({to}) {
  const target = useBaseUrl(to);
  return (
    <>
      <Head>
        <meta httpEquiv="refresh" content={`0; url=${target}`} />
        <meta name="robots" content="noindex" />
        <link rel="canonical" href={target} />
      </Head>
      <Redirect to={target} />
    </>
  );
}
