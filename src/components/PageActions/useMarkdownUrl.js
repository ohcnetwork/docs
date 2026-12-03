import useDocusaurusContext from '@docusaurus/useDocusaurusContext';
import {useDoc, useDocsVersion} from '@docusaurus/plugin-content-docs/client';

/**
 * Where the Markdown copy of the current doc is served, or null when the
 * build makes none.
 *
 * @signalwire/docusaurus-plugin-llms-txt writes one for every page of the
 * default locale's latest version, at the page's route + ".md":
 * /concepts/clinical/patient → /concepts/clinical/patient.md, and
 * /apps/ai-vision/ → /apps/ai-vision.md. There are none in `npm start`.
 *
 * @returns {{path: string, url: string} | null}
 */
export default function useMarkdownUrl() {
  const {siteConfig, i18n} = useDocusaurusContext();
  const {metadata} = useDoc();
  const version = useDocsVersion();
  if (i18n.currentLocale !== i18n.defaultLocale || !version.isLast) {
    return null;
  }
  const path = `${metadata.permalink.replace(/\/$/, '') || '/index'}.md`;
  return {path, url: `${siteConfig.url.replace(/\/$/, '')}${path}`};
}
