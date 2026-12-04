import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import starlightThemeBlack from 'starlight-theme-black';
import groups from './course/navigation.json' with { type: 'json' };

const courseCover = 'https://huggingface.co/datasets/agents-course/course-images/resolve/d500ca088f407051ab7a1ef0789bdee1d2d01a3f/en/unit0/thumbnail.jpg';

export default defineConfig({
  site: 'https://cixiangtao.github.io',
  base: '/agents-course-zh',
  integrations: [
    starlight({
      title: 'Hugging Face 智能体课程',
      routeMiddleware: './src/seo-route.ts',
      head: [
        { tag: 'meta', attrs: { property: 'og:locale', content: 'zh_CN' } },
        { tag: 'meta', attrs: { property: 'og:image', content: courseCover } },
        { tag: 'meta', attrs: { property: 'og:image:width', content: '1920' } },
        { tag: 'meta', attrs: { property: 'og:image:height', content: '1080' } },
        { tag: 'meta', attrs: { property: 'og:image:alt', content: 'Hugging Face 智能体课程封面' } },
      ],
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
