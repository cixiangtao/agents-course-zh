"""Incremental English → simplified Chinese translation through a local llama.cpp server."""

import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen

# Kept explicit so framework names are never accidentally translated as common nouns.
TERMS = {
    "Agent": "智能体",
    "Agents": "智能体",
    "Tool": "工具",
    "Tools": "工具",
    "LLM": "LLM",
    "LLMs": "大语言模型",
    "smolagents": "smolagents",
    "Hugging Face": "Hugging Face",
    "LangGraph": "LangGraph",
    "LlamaIndex": "LlamaIndex",
    "RAG": "RAG",
    "Google Colab": "Google Colab",
    "Introduction": "简介",
    "Conclusion": "小结",
    "Quiz": "测验",
}


NAMES = re.compile(
    r"\b(?:smolagents|LlamaIndex|LangGraph|LangChain|BM25|Hugging Face|GAIA|DeepSeek|OpenTelemetry|OpenAI|Gradio)\b",
    re.IGNORECASE,
)


def missing_names(source, translated):
    output = re.sub(r"\s+", "", translated.casefold())
    return [
        m.group()
        for m in NAMES.finditer(source)
        if re.sub(r"\s+", "", m.group().casefold()) not in output
    ]


def needs_translation(text):
    return bool(re.search("[A-Za-z]", text)) and not re.fullmatch(
        r"(?:https?://\S+|[\w.]+\(\)|[A-Z\d_-]{2,}|[a-z]+_[a-z_]+)", text
    )


def request(prompt):
    url = os.environ.get(
        "TRANSLATION_ENDPOINT", "http://127.0.0.1:8785/v1/chat/completions"
    )
    body = {
        "model": "course-translator",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": 3200,
        "stream": False,
    }
    req = Request(
        url,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(req, timeout=480) as res:
        answer = json.load(res)["choices"][0]
    if answer.get("finish_reason") != "stop":
        raise ValueError("Translation was truncated")
    return answer["message"]["content"].strip()


def translate_one(source):
    prompt = (
        "参考下面的翻译：Agent 翻译成 智能体，tool calling 翻译成 工具调用。"
        "保留 Hugging Face、smolagents、LlamaIndex、LangGraph 及其他库名。"
        "\n将以下 AI 开发课程片段翻译为简体中文，只输出此片段的译文，不要补写上下文：\n\n"
        + source
    )
    output = request(prompt)
    missing = missing_names(source, output)
    if missing:
        glossary = "\n".join(f"{name} 翻译成 {name}" for name in dict.fromkeys(missing))
        output = request("参考下面的翻译：\n" + glossary + "\n" + prompt)
    if missing_names(source, output):
        # Keep identifiers at their exact positions when the model still drops a name.
        parts, start = [], 0
        for match in NAMES.finditer(source):
            before = source[start : match.start()].strip()
            if before:
                parts.append(
                    translate_one(before)[1] if needs_translation(before) else before
                )
            parts.append(match.group())
            start = match.end()
        after = source[start:].strip()
        if after:
            parts.append(translate_one(after)[1] if needs_translation(after) else after)
        output = " ".join(parts)
    if not output:
        raise ValueError(f"Empty translation for {source[:50]!r}")
    return source, output


def fill_memory(strings, memory, checkpoint):
    pending = sorted({s for s in strings if s not in memory and needs_translation(s)})
    print(f"{len(pending)} new English text segments", flush=True)
    workers = int(os.environ.get("TRANSLATION_WORKERS", "4"))
    with ThreadPoolExecutor(workers) as pool:
        for i, (source, output) in enumerate(pool.map(translate_one, pending), 1):
            memory[source] = output
            if i % 100 == 0 or i == len(pending):
                checkpoint(memory)
                print(f"{i}/{len(pending)} segments translated", flush=True)
    return len(pending)
