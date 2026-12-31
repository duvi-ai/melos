import { defineConfig } from 'vitepress';
import { withMermaid } from 'vitepress-plugin-mermaid';

const BASE = process.env.DOCS_BASE ?? '/';
const SITE = 'https://docs.melos.duvi.ai';
const REPO = 'https://github.com/duvi-ai/melos';
const ABOUT =
  "Open source and self-hosted. Turns your team's finished work into LinkedIn posts, in each person's own voice.";

function addSearchTags(page) {
  const path = page.relativePath.replace(/(^|\/)index\.md$/, '$1');
  const address = `${SITE}/${path.replace(/\.md$/, '')}`;
  const title = page.title.startsWith('Melos:')
    ? page.title
    : `${page.title} | Melos`;
  const description = page.description || ABOUT;
  page.frontmatter.head ??= [];
  page.frontmatter.head.push(
    ['link', { rel: 'canonical', href: address }],
    ['meta', { property: 'og:url', content: address }],
    ['meta', { property: 'og:title', content: title }],
    ['meta', { property: 'og:description', content: description }],
  );
}

export default withMermaid(
  defineConfig({
    title: 'Melos',
    description: ABOUT,
    lang: 'en-US',
    base: BASE,
    cleanUrls: true,
    mermaid: {
      sequence: { wrap: true, width: 140, actorMargin: 36 },
      flowchart: { nodeSpacing: 24, rankSpacing: 36, padding: 12 },
    },
    ignoreDeadLinks: 'localhostLinks',
    lastUpdated: true,
    sitemap: { hostname: `${SITE}/` },
    transformPageData: addSearchTags,
    appearance: 'dark',
    head: [
      ['meta', { name: 'theme-color', content: '#0d0f10' }],
      ['link', { rel: 'icon', type: 'image/svg+xml', href: `${BASE}logo.svg` }],
      ['meta', { property: 'og:type', content: 'website' }],
      ['meta', { property: 'og:site_name', content: 'Melos' }],
      ['meta', { property: 'og:image', content: `${SITE}/social.png` }],
      ['meta', { property: 'og:image:width', content: '1280' }],
      ['meta', { property: 'og:image:height', content: '640' }],
      [
        'meta',
        {
          property: 'og:image:alt',
          content: "Melos. Your team's work, told in everyone's own voice",
        },
      ],
      ['meta', { name: 'twitter:card', content: 'summary_large_image' }],
    ],
    vite: {
      optimizeDeps: {
        include: ['mermaid'],
      },
    },
    themeConfig: {
      logo: '/logo.svg',
      search: { provider: 'local' },
      outline: 'deep',
      socialLinks: [{ icon: 'github', link: REPO }],
      editLink: { pattern: `${REPO}/edit/main/docs/:path` },
      nav: [
        { text: 'Guide', link: '/guide/' },
        { text: 'Self-hosting', link: '/self-hosting/' },
        { text: 'Contributing', link: '/contributing/' },
        { text: 'Roadmap', link: '/contributing/roadmap' },
      ],
      sidebar: [
        {
          text: 'Using Melos',
          items: [
            { text: 'Why Melos', link: '/guide/' },
            { text: 'How It Works', link: '/guide/how-it-works' },
            { text: 'Getting Started', link: '/guide/getting-started' },
            { text: 'Connecting a Coding Agent', link: '/guide/connect' },
            { text: 'Roles and Privacy', link: '/guide/roles-and-privacy' },
          ],
        },
        {
          text: 'Running Melos',
          items: [
            { text: 'Self-hosting', link: '/self-hosting/' },
            { text: 'Settings', link: '/reference/settings' },
          ],
        },
        {
          text: 'Contributing',
          items: [
            { text: 'Start Here', link: '/contributing/' },
            { text: 'Local Setup', link: '/contributing/local-setup' },
            { text: 'A Tour of the Code', link: '/contributing/tour' },
            { text: 'Common Changes', link: '/contributing/recipes' },
            {
              text: 'Working with an AI Agent',
              link: '/contributing/working-with-ai',
            },
            { text: 'Roadmap', link: '/contributing/roadmap' },
          ],
        },
        {
          text: 'Architecture',
          collapsed: true,
          items: [
            { text: 'What Runs', link: '/architecture/system' },
            { text: 'Data Model', link: '/architecture/data-model' },
            { text: 'The Agent', link: '/architecture/agent' },
            { text: 'Posts', link: '/architecture/posts' },
            { text: 'Search and Close Updates', link: '/architecture/search' },
            { text: 'MCP and Sign-in', link: '/architecture/mcp' },
            { text: 'Jobs', link: '/architecture/jobs' },
            { text: 'Live Updates', link: '/architecture/live-updates' },
            { text: 'Decisions', link: '/architecture/decisions' },
          ],
        },
        {
          text: 'Standards',
          link: '/standards/',
          collapsed: true,
          items: [
            { text: 'Structure', link: '/standards/structure' },
            { text: 'HTTP', link: '/standards/http' },
            { text: 'Data', link: '/standards/data' },
            { text: 'Runtime', link: '/standards/runtime' },
            { text: 'AI', link: '/standards/ai' },
            { text: 'Security', link: '/standards/security' },
            { text: 'Testing', link: '/standards/testing' },
            { text: 'Frontend', link: '/standards/frontend' },
            { text: 'Design', link: '/standards/design' },
            { text: 'Git and Releases', link: '/standards/git' },
            { text: 'Writing Docs', link: '/standards/docs' },
          ],
        },
        {
          text: 'Reference',
          collapsed: true,
          items: [
            { text: 'Routes', link: '/reference/routes' },
            { text: 'Tools', link: '/reference/tools' },
            { text: 'Limits', link: '/reference/limits' },
            { text: 'Errors', link: '/reference/errors' },
            { text: 'Words We Use', link: '/reference/glossary' },
          ],
        },
      ],
    },
  }),
);
