import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

export default defineConfig({
  integrations: [
    starlight({
      title: 'Hugging Face 智能体课程',
      locales: { root: { label: '简体中文', lang: 'zh-CN' } },
      sidebar: [
        { label: '第 1 单元', items: [{ autogenerate: { directory: 'unit1' } }] },
      ],
    }),
  ],
});
