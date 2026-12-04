import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import groups from './course/navigation.json' with { type: 'json' };

export default defineConfig({
  site: 'https://cixiangtao.github.io',
  base: '/agents-course-zh',
  integrations: [
    starlight({
      title: 'Hugging Face 智能体课程',
      favicon: '/favicon.png',
      customCss: ['./src/styles/course.css'],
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
