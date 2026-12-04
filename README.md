# Hugging Face Agents Course 中文译站

《Hugging Face Agents Course》的独立简体中文译站，使用 Astro、Starlight 和 [Starlight Black](https://starlight-theme-black.vercel.app/getting-started/) 构建。课程目录、正文、代码、插图和测验答案均以 Hugging Face 的英文源文件为准。[在线课程](https://cixiangtao.github.io/agents-course-zh/) · [英文上游](https://github.com/huggingface/agents-course/tree/main/units/en) · [同步记录](https://github.com/cixiangtao/agents-course-zh/actions/workflows/sync.yml)

## 自动更新

GitHub Actions 每 15 分钟检查一次上游 `main` 分支的 `units/en/` 目录。GitHub 调度高峰期可能延迟。目录有变化时，工作流锁定对应提交，按 `_toctree.yml` 处理章节新增、改名、移动和删除。单纯更改导航顺序只会重新排列章节。

同步器提取正文、标题、图片说明和测验选项等可翻译文字。代码、URL、答案标记和原文章节锚点由程序处理。相同英文片段复用 `course/memory.json` 中的已有翻译。首次导入也直接翻译英文正文；每个片段独立推理，译文与英文一一对应。原有《智能体入门》的人工译文按英文块指纹保存在 `course/reviewed-blocks.json`。更正个别术语或句子时，可在 `course/reviewed.json` 添加英文到中文的映射并重新同步。

新增或变更的文字在运行器上由腾讯 HY-MT1.5-1.8B 翻译，无需服务商密钥。模型和 llama.cpp 运行时固定版本并校验 SHA-256。机器译文可能有术语或语序偏差，每页底部均有与该页内容对应的英文原文。[翻译模型](https://huggingface.co/tencent/HY-MT1.5-1.8B-GGUF)

翻译、全站构建和链接检查通过后，同步流程才提交更新并触发 Pages 发布。`main` 上的普通推送同样会触发部署。定时检查还会比对线上发布版本，重试已提交但尚未上线的版本。在 Actions 的 **Sync English course** 页面可以手动同步，也可以勾选真实模型验证。长期没有仓库活动时，GitHub 可能暂停公开仓库的定时工作流，可在该页面重新启用。

## 本地预览

使用 Node.js 24 和 `package.json` 指定的 pnpm 版本，在仓库根目录运行以下命令。

```sh
pnpm install --frozen-lockfile
pnpm dev
```

打开终端显示的本地地址，站点路径为 `/agents-course-zh/`。运行 `pnpm build` 构建静态站点，运行 `python3 scripts/verify.py` 验证每个章节、站内链接、锚点及搜索资源。

## 本地同步

使用 Python 3.12，准备英文课程的 Git 检出目录。模型启动脚本支持 macOS arm64 和 Linux x86_64。

```sh
python3.12 -m venv .venv
.venv/bin/pip install -r scripts/requirements.txt
git clone --depth 1 --filter=blob:none --sparse https://github.com/huggingface/agents-course.git .upstream
git -C .upstream sparse-checkout set units/en
bash scripts/start-translator.sh
.venv/bin/python scripts/sync.py .upstream
pnpm build
.venv/bin/python scripts/verify.py
```

后续同步前，运行 `git -C .upstream pull --ff-only` 更新英文检出。模型仅监听本机，默认端口 8785。可通过 `TRANSLATION_ENDPOINT` 指向自行管理的兼容服务。自动化先在临时工作区完成构建，失败时线上继续提供上一次成功发布的版本。

英文课程由 Hugging Face 及其贡献者编写，课程及中文译文沿用 [Apache License 2.0](LICENSE)。
