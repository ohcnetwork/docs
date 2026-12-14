// Route rules for @signalwire/docusaurus-plugin-llms-txt, built from the
// sidebar's own folder labels (_category_.json) so that /llms.txt has the same
// sections, names and order as the sidebar.
//
// Every folder becomes one section. Its heading is the folder's breadcrumb,
// such as "Flows › Clinical › Encounter", so that a section still makes sense
// when an agent reads it on its own. A folder whose label repeats an
// ancestor's (flows/facility/facility) is folded into that ancestor.

import fs from 'node:fs';
import path from 'node:path';

const SITE_DIR = path.resolve(__dirname, '..', '..');

/** Content folders on disk, and the route each one is served at. */
const ROOTS = [
  {dir: 'versioned_docs/version-3.1', route: ''},
  {dir: 'handbooks', route: '/handbooks', label: 'Handbooks', position: 5},
  {dir: 'deployment', route: '/deployment', label: 'Deployment', position: 6},
  {dir: 'contributing', route: '/contributing', label: 'Contributing', position: 7},
];

/** Labels for folders that have no _category_.json. */
const FALLBACK_LABELS = {
  '/apps': 'Apps',
  '/apps/abdm': 'ABDM',
  '/apps/ai-vision': 'AI Vision',
  '/apps/filly': 'Filly',
  '/handbooks/hospital': 'Hospital',
  '/handbooks/palliative': 'Palliative care',
};

/** Top-level sections in the order llms.txt lists them. */
export const SECTION_ORDER = [
  '/intro',
  '/concepts/**',
  '/flows/**',
  '/references/**',
  '/apps/**',
  '/handbooks/**',
  '/deployment/**',
  '/contributing/**',
];

function readCategory(dir) {
  const file = path.join(dir, '_category_.json');
  if (!fs.existsSync(file)) return {};
  return JSON.parse(fs.readFileSync(file, 'utf8'));
}

function titleCase(segment) {
  return segment.replace(/-/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
}

function walk(dir, route, crumbs, rules) {
  const children = fs
    .readdirSync(dir, {withFileTypes: true})
    .filter((e) => e.isDirectory())
    .map((e) => {
      const childDir = path.join(dir, e.name);
      const childRoute = `${route}/${e.name}`;
      const category = readCategory(childDir);
      return {
        dir: childDir,
        route: childRoute,
        label: category.label ?? FALLBACK_LABELS[childRoute] ?? titleCase(e.name),
        position: category.position ?? Number.POSITIVE_INFINITY,
      };
    })
    .sort((a, b) => a.position - b.position || a.label.localeCompare(b.label));

  const kept = [];
  for (const child of children) {
    if (crumbs.includes(child.label)) {
      // Same name as an ancestor: list its pages in that ancestor's section.
      walk(child.dir, child.route, crumbs, rules);
      continue;
    }
    const childCrumbs = [...crumbs, child.label];
    kept.push(child);
    const rule = {
      route: `${child.route}/**`,
      categoryName: childCrumbs.join(' › '),
      depth: child.route.split('/').filter(Boolean).length,
    };
    rules.push(rule);
    const order = walk(child.dir, child.route, childCrumbs, rules);
    if (order.length) rule.includeOrder = order;
  }
  return kept.map((c) => `${c.route}/**`);
}

/** Build the plugin's `content.routeRules`. */
export function buildRouteRules() {
  const rules = [{route: '/intro', categoryName: 'Start here', depth: 1}];
  for (const root of ROOTS) {
    const dir = path.join(SITE_DIR, root.dir);
    if (!root.route) {
      walk(dir, '', [], rules);
      continue;
    }
    const rule = {route: `${root.route}/**`, categoryName: root.label, depth: 1};
    rules.push(rule);
    const order = walk(dir, root.route, [root.label], rules);
    if (order.length) rule.includeOrder = order;
  }
  return rules;
}
