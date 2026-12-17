// @ts-check
const {themes: prismThemes} = require('prism-react-renderer');
const tracks = require('./data/tracks.json').tracks;

const REPO = 'https://github.com/dhangerkapil/agentic-ai-immersion';

/** @type {import('@docusaurus/types').Config} */
const config = {
  title: 'Agentic AI Immersion',
  tagline: 'A hands-on community workshop: build, evaluate, secure and ship AI agents for financial services.',
  favicon: 'img/favicon.svg',
  url: 'https://dhangerkapil.github.io',
  baseUrl: '/agentic-ai-immersion/',
  organizationName: 'dhangerkapil',
  projectName: 'agentic-ai-immersion',
  trailingSlash: false,
  onBrokenLinks: 'throw',
  onBrokenAnchors: 'throw',
  markdown: {
    hooks: {onBrokenMarkdownLinks: 'throw'},
  },
  i18n: {defaultLocale: 'en', locales: ['en']},
  presets: [
    [
      'classic',
      /** @type {import('@docusaurus/preset-classic').Options} */
      ({
        docs: {
          sidebarPath: require.resolve('./sidebars.js'),
          editUrl: `${REPO}/tree/main/website/`,
        },
        blog: false,
        theme: {customCss: require.resolve('./src/css/custom.css')},
      }),
    ],
  ],
  themeConfig:
    /** @type {import('@docusaurus/preset-classic').ThemeConfig} */
    ({
      colorMode: {defaultMode: 'light', respectPrefersColorScheme: true},
      navbar: {
        title: 'Agentic AI Immersion',
        logo: {alt: 'Agentic AI Immersion home', src: 'img/logo.svg'},
        items: [
          {to: '/workshop', label: 'Workshop', position: 'left'},
          {to: '/plan', label: 'Plan', position: 'left'},
          {type: 'docSidebar', sidebarId: 'guide', label: 'Guide', position: 'left'},
          {
            type: 'dropdown',
            label: 'Tracks',
            position: 'left',
            items: tracks.map((t) => ({
              label: `${t.id} · ${t.name}`,
              to: `/docs/workshop-guide/${t.slug}`,
            })),
          },
          {to: '/docs/workshop-guide/ignite-2026-coverage', label: 'Ignite 2026 coverage', position: 'left'},
          {type: 'docSidebar', sidebarId: 'faq', label: 'FAQ', position: 'left'},
          {href: REPO, label: 'GitHub', position: 'right'},
        ],
      },
      footer: {
        style: 'light',
        links: [
          {
            title: 'Workshop',
            items: [
              {label: 'Workshop tracker', to: '/workshop'},
              {label: 'Plan', to: '/plan'},
              {label: 'Progress report', to: '/report'},
            ],
          },
          {
            title: 'Guide',
            items: [
              {label: 'Workshop guide', to: '/docs/workshop-guide'},
              {label: 'FAQ', to: '/docs/faq/general'},
            ],
          },
          {
            title: 'Source',
            items: [{label: 'GitHub repository', href: REPO}],
          },
        ],
        copyright: `Community workshop. Not an official Microsoft product. Code and content under the <a href="${REPO}/blob/main/LICENSE">MIT license</a>.`,
      },
      prism: {
        theme: prismThemes.github,
        darkTheme: prismThemes.dracula,
        additionalLanguages: ['powershell', 'bash', 'json'],
      },
    }),
};

module.exports = config;
