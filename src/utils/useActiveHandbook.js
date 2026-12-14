import {useLocation} from '@docusaurus/router';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';

/**
 * Returns the active handbook when the user is on a handbook route.
 * @returns {{ id: string, label: string, routeBasePath: string } | null}
 */
export function useActiveHandbook() {
  const {pathname} = useLocation();
  const {siteConfig} = useDocusaurusContext();
  const handbooks = siteConfig.customFields?.handbooks ?? [];

  return (
    handbooks.find((handbook) =>
      pathname.includes(`/${handbook.routeBasePath}`),
    ) ?? null
  );
}
