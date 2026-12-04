# Hugging Face Agents Course 中文译站

本项目是《Hugging Face Agents Course》的独立简体中文译站，使用 Astro 和 Starlight 构建。译文以 `huggingface/agents-course` 的 `main` 分支下的 `units/en/` 为底稿，章节顺序以英文目录为准。[英文源文件](https://github.com/huggingface/agents-course/tree/main/units/en) · [课程目录](https://github.com/huggingface/agents-course/blob/main/units/en/_toctree.yml)

首篇译文为[第 1 单元《智能体入门》](src/content/docs/unit1/introduction.md)。每页末尾保留所译版本的英文原文链接。

## 本地运行

使用 Node.js 24 LTS，在仓库根目录运行以下命令。

```sh
npm ci
npm run dev
```

`npm run build` 将静态站点输出到 `dist/`，`npm run preview` 可在本地预览构建结果。

## 课程来源

英文课程由 Hugging Face 及上游贡献者编写，本仓库对正文进行了中文翻译。课程及译文沿用 [Apache License 2.0](LICENSE)。
