import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import starlightThemeBlack from 'starlight-theme-black';
import groups from './course/navigation.json' with { type: 'json' };

export default defineConfig({
  site: 'https://cixiangtao.github.io',
  base: '/agents-course-zh',
  integrations: [
    starlight({
      title: 'Hugging Face 智能体课程',
      favicon: '/favicon.png',
      customCss: ['./src/styles/theme-compat.css'],
      plugins: [
        starlightThemeBlack({
          navLinks: [
            { label: '首页', link: '/' },
            { label: '课程', link: '/unit0/introduction/' },
          ],
          sidebar: { useDropdowns: true },
          // The generated course pages render translated HTML and have no Markdown body.
          docs: { showMarkdownActions: false },
        }),
      ],
      social: [{ icon: 'github', label: 'GitHub', href: 'https://github.com/cixiangtao/agents-course-zh' }],
      locales: { root: { label: '简体中文', lang: 'zh-CN' } },
      sidebar: groups.map(({ label, items }) => ({
        label,
        collapsed: true,
        items: items.map(({ label, slug }) => ({ label, link: '/' + slug + '/' })),
      })),
    }),
  ],
});
