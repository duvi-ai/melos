import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { defineConfig } from 'vitepress';
import { withMermaid } from 'vitepress-plugin-mermaid';

const BASE = process.env.DOCS_BASE ?? '/';
const SITE = 'https://duvi-ai.github.io/melos';
const REPO = 'https://github.com/duvi-ai/melos';
const BUILD = join(import.meta.dirname, '../build');

const tasks = readdirSync(BUILD)
  .filter((file) => /^\d\d-.*\.md$/.test(file))
  .sort()
  .map((file) => ({
    text: readFileSync(join(BUILD, file), 'utf8').match(/^# (.+)$/m)[1],
    link: `/build/${file.replace(/\.md$/, '')}`,
  }));

export default withMermaid(
  defineConfig({
    title: 'Melos',
    description: "Your team's work, told in everyone's own voice",
    lang: 'en-US',
    base: BASE,
    cleanUrls: true,
    mermaid: {
      sequence: { wrap: true, width: 140, actorMargin: 36 },
      flowchart: { nodeSpacing: 24, rankSpacing: 36, padding: 12 },
    },
    ignoreDeadLinks: 'localhostLinks',
    lastUpdated: true,
    appearance: 'dark',
    head: [
      ['meta', { name: 'theme-color', content: '#0d0f10' }],
      ['link', { rel: 'icon', type: 'image/svg+xml', href: `${BASE}logo.svg` }],
      ['meta', { property: 'og:image', content: `${SITE}/social.png` }],
      ['meta', { name: 'twitter:card', content: 'summary_large_image' }],
    ],
    vite: {
      optimizeDeps: {
        include: [
          'mermaid > cytoscape-fcose',
          'mermaid > dayjs/plugin/advancedFormat.js',
          'mermaid > dayjs/plugin/customParseFormat.js',
          'mermaid > dayjs/plugin/duration.js',
          'mermaid > dayjs/plugin/isoWeek.js',
        ],
      },
    },
    themeConfig: {
      logo: '/logo.svg',
      search: { provider: 'local' },
      outline: 'deep',
      socialLinks: [{ icon: 'github', link: REPO }],
      editLink: { pattern: `${REPO}/edit/main/docs/:path` },
      nav: [
        { text: 'Getting Started', link: '/getting-started/local-setup' },
        { text: 'Architecture', link: '/architecture/product' },
        { text: 'Standards', link: '/standards/' },
        { text: 'Build Plan', link: '/build/' },
      ],
      sidebar: [
        {
          text: 'Getting Started',
          items: [
            { text: 'Local Setup', link: '/getting-started/local-setup' },
            {
              text: 'Working with an AI Agent',
              link: '/getting-started/working-with-ai',
            },
            { text: 'Self-hosting', link: '/getting-started/self-hosting' },
          ],
        },
        {
          text: 'Architecture',
          items: [
            { text: 'The Product', link: '/architecture/product' },
            { text: 'What Runs', link: '/architecture/system' },
            { text: 'Data Model', link: '/architecture/data-model' },
            { text: 'The Agent', link: '/architecture/agent' },
            { text: 'Posts', link: '/architecture/posts' },
            { text: 'Search and Close Updates', link: '/architecture/search' },
            { text: 'MCP and Sign-in', link: '/architecture/mcp' },
            { text: 'Jobs', link: '/architecture/jobs' },
            { text: 'Live Updates', link: '/architecture/live-updates' },
            { text: 'Decisions', link: '/architecture/decisions' },
            { text: 'Open Questions', link: '/architecture/open-questions' },
          ],
        },
        {
          text: 'Standards',
          link: '/standards/',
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
        { text: 'Build Plan', link: '/build/', items: tasks },
        {
          text: 'Reference',
          items: [
            { text: 'Settings', link: '/reference/settings' },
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
