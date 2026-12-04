# <img src="./public/favicon.png" alt="" width="28" height="28"> Hugging Face Agents Course 中文译站

Hugging Face《Agents Course》的独立简体中文译站。从智能体基础、工具调用和大语言模型入手，用 smolagents、LlamaIndex 或 LangGraph 做框架练习，再通过 Agentic RAG 和结业项目把这些知识用起来。

[开始学习](https://cixiangtao.github.io/agents-course-zh/unit0/introduction/) · [浏览课程目录](https://cixiangtao.github.io/agents-course-zh/#course-catalog-title) · [阅读英文原版](https://huggingface.co/learn/agents-course/en/unit0/introduction)

章节跟随英文原版编排。每页底部的原文链接指向该页所依据的上游提交，方便对照代码、插图和测验。部分译文由模型生成，遇到措辞或术语问题时可以对照原文。

## 本地预览

使用 Node.js 24 和 [`package.json`](package.json) 中指定的 pnpm 版本。仓库已包含构建所需的译文。

```sh
git clone https://github.com/cixiangtao/agents-course-zh.git
cd agents-course-zh
pnpm install --frozen-lockfile
pnpm dev
```

打开终端显示的开发地址，站点位于 `/agents-course-zh/`。用 `pnpm build` 生成 `dist/`，用 `pnpm preview` 预览构建结果。安装有 Python 3 时，可以在构建后运行 `python3 scripts/verify.py`，检查课程页面、站内链接、锚点、搜索索引和 SEO 元数据。

站点使用 Astro、Starlight 和 Starlight Black 构建，通过 GitHub Pages 发布。[主题文档](https://starlight-theme-black.vercel.app/getting-started/) · [部署记录](https://github.com/cixiangtao/agents-course-zh/actions/workflows/pages.yml)

## 同步与发布

1. GitHub Actions 每 15 分钟检查一次上游 `main` 分支的 `units/en/`。发现变化后，锁定英文提交，并按 `_toctree.yml` 更新章节与顺序。[英文源文件](https://github.com/huggingface/agents-course/tree/main/units/en)
2. 同步脚本复用已经译过的片段，只把新增或变更的文字交给翻译模型。代码、链接目标、章节锚点和测验答案由程序保留。模型通过 llama.cpp 在运行器上执行，无需 API 密钥。[翻译模型](https://huggingface.co/tencent/HY-MT1.5-1.8B-GGUF)
3. 构建与检查通过后，工作流才提交译文并触发发布。定时任务也会核对线上版本，补发已提交的更新。

> [!TIP]
> 可以在 [Sync English course](https://github.com/cixiangtao/agents-course-zh/actions/workflows/sync.yml) 中选择 **Run workflow** 立即同步。需要测试实际推理时，勾选 `verify_engine`。

### 在本地运行同步

同步使用 Python 3.12。自带的模型启动脚本支持 macOS arm64 和 Linux x86_64，首次运行会下载并校验模型。在已安装 pnpm 依赖的仓库根目录运行以下命令。

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r scripts/requirements.txt
git clone --branch main --depth 1 --filter=blob:none --sparse https://github.com/huggingface/agents-course.git .upstream
git -C .upstream sparse-checkout set units/en
bash scripts/start-translator.sh
.venv/bin/python scripts/sync.py .upstream
pnpm build
.venv/bin/python scripts/verify.py
```

以后同步前，用 `git -C .upstream pull --ff-only` 更新英文检出。翻译服务默认使用 `http://127.0.0.1:8785/v1/chat/completions`，也可以通过 `TRANSLATION_ENDPOINT` 指定兼容端点。

## 维护入口

| 文件或目录 | 用途 |
| --- | --- |
| [`course/reviewed.json`](course/reviewed.json) | 保存英文片段到中文译文的人工修订 |
| [`course/reviewed-blocks.json`](course/reviewed-blocks.json) | 按英文块指纹保存已审阅的整块译文 |
| [`course/descriptions.json`](course/descriptions.json) | 设置指定章节的搜索摘要 |
| [`course/state.json`](course/state.json) | 查看当前同步的英文提交和章节数 |
| [`course/pages/`](course/pages/) | 同步生成的课件数据 |
| [`scripts/`](scripts/) · [`src/`](src/) | 翻译与验证脚本、站点页面与主题 |

校对后的译文可以写进人工修订文件，再运行同步生成课程页。

英文课程由 Hugging Face 和上游贡献者编写，课程及译文沿用 [Apache License 2.0](LICENSE)。
