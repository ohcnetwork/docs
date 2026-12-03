// Plugins for @signalwire/docusaurus-plugin-llms-txt, which makes the Markdown
// copy of each page from its built HTML.
//
// rehypeCleanForLlms (the default export) runs on the HTML first, and removes
// what is noise to a language model:
//
// - The "#" anchor that Docusaurus adds to every heading. Left in, every
//   heading ends in [​](#definition "Direct link to Definition").
// - Small images that the build inlines as base64 data. Each one is kilobytes
//   of text an agent cannot use; its alt text is kept instead.
//
// It also labels each embedded video, so an agent knows the link is a video
// and not another page.
//
// remarkFixMarkdownLinks runs on the Markdown last, after the plugin has
// pointed every internal link at its Markdown copy. For a page whose route
// ends in a slash (/apps/ai-vision/) the plugin writes /apps/ai-vision/.md,
// which does not exist; the file is /apps/ai-vision.md.

function classes(node) {
  const value = node.properties?.className;
  return Array.isArray(value) ? value : String(value ?? '').split(/\s+/);
}

function text(value) {
  return {type: 'text', value};
}

function youtubeWatchUrl(src) {
  const match = /youtube(?:-nocookie)?\.com\/embed\/([\w-]+)/.exec(src);
  return match ? `https://www.youtube.com/watch?v=${match[1]}` : null;
}

function clean(node) {
  if (!node.children) return;
  node.children = node.children.flatMap((child) => {
    if (child.type !== 'element') return [child];
    const {tagName, properties = {}} = child;

    if (tagName === 'a' && classes(child).includes('hash-link')) return [];

    if (tagName === 'img' && String(properties.src ?? '').startsWith('data:')) {
      return properties.alt ? [text(`[Image: ${properties.alt}]`)] : [];
    }

    if (tagName === 'iframe') {
      const url = youtubeWatchUrl(String(properties.src ?? ''));
      if (url) {
        const title = properties.title ? `Video: ${properties.title}` : 'Video';
        return [
          {
            type: 'element',
            tagName: 'p',
            properties: {},
            children: [{type: 'element', tagName: 'a', properties: {href: url}, children: [text(title)]}],
          },
        ];
      }
    }

    clean(child);
    return [child];
  });
}

export default function rehypeCleanForLlms() {
  return (tree) => clean(tree);
}

function fixLinks(node) {
  if ((node.type === 'link' || node.type === 'definition') && typeof node.url === 'string') {
    node.url = node.url.replace(/\/\.md(?=$|[#?])/, '.md');
  }
  node.children?.forEach(fixLinks);
}

/** A remark plugin: runs on the Markdown tree, after the links are rewritten. */
export function remarkFixMarkdownLinks() {
  return (tree) => fixLinks(tree);
}
