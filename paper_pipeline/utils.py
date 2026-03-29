from __future__ import annotations

import re
from collections import Counter


STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "in",
    "into",
    "is",
    "it",
    "of",
    "on",
    "or",
    "our",
    "that",
    "the",
    "their",
    "this",
    "to",
    "using",
    "we",
    "with",
    "paper",
    "papers",
    "study",
    "studies",
    "work",
    "works",
    "method",
    "methods",
    "system",
    "systems",
    "results",
    "result",
    "propose",
    "proposes",
    "present",
    "presents",
    "introduce",
    "introduces",
    "show",
    "shows",
    "approach",
    "approaches",
    "framework",
    "models",
    "model",
}

TERM_TRANSLATIONS = {
    "retrieval": "检索（retrieval）",
    "generation": "生成（generation）",
    "augmented": "增强（augmented）",
    "question": "问题（question）",
    "answering": "问答（answering）",
    "dense": "稠密（dense）",
    "encoder": "编码器（encoder）",
    "retriever": "检索器（retriever）",
    "passages": "段落（passages）",
    "context": "上下文（context）",
    "compression": "压缩（compression）",
    "latency": "时延（latency）",
    "precision": "精度（precision）",
    "recall": "召回率（recall）",
    "survey": "综述（survey）",
    "grounding": "可归因性（grounding）",
    "robustness": "鲁棒性（robustness）",
    "evaluation": "评测（evaluation）",
    "benchmark": "基准测试（benchmark）",
    "hallucination": "幻觉（hallucination）",
    "factuality": "事实性（factuality）",
    "evidence": "证据（evidence）",
    "open": "开放（open）",
    "domain": "领域（domain）",
    "memory": "内存（memory）",
    "expert": "专家（expert）",
    "experts": "专家（experts）",
    "routing": "路由（routing）",
    "load": "负载（load）",
    "balancing": "均衡（balancing）",
    "offloading": "卸载（offloading）",
    "buffering": "缓冲（buffering）",
    "gpu": "GPU",
    "cpu": "CPU",
    "npu": "NPU",
    "pim": "PIM",
    "nmp": "NMP",
    "natural": "自然（natural）",
    "questions": "问题集（questions）",
    "triviaqa": "TriviaQA",
    "exact": "精确（exact）",
    "match": "匹配（match）",
}


def normalize_text(text: str) -> str:
    lowered = text.lower().strip()
    lowered = re.sub(r"[^a-z0-9]+", " ", lowered)
    return re.sub(r"\s+", " ", lowered).strip()


def split_sentences(text: str) -> list[str]:
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return []
    parts = re.split(r"(?<=[.!?])\s+", cleaned)
    return [part.strip() for part in parts if part.strip()]


def select_sentences(sentences: list[str], patterns: list[str]) -> list[str]:
    matches: list[str] = []
    for sentence in sentences:
        lowered = sentence.lower()
        if any(pattern in lowered for pattern in patterns):
            matches.append(sentence)
    return matches


def extract_keywords(texts: list[str], limit: int = 8) -> list[str]:
    counter: Counter[str] = Counter()
    for text in texts:
        for token in normalize_text(text).split():
            if len(token) < 4 or token in STOPWORDS:
                continue
            counter[token] += 1
    return [token for token, _ in counter.most_common(limit)]


def unique_preserve_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for item in items:
        key = item.strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        ordered.append(item.strip())
    return ordered


def localize_token(token: str) -> str:
    lowered = token.strip().lower()
    return TERM_TRANSLATIONS.get(lowered, token)


def localize_tokens(tokens: list[str]) -> list[str]:
    return unique_preserve_order([localize_token(token) for token in tokens])


def summarize_keywords_in_chinese(
    texts: list[str],
    prefix: str,
    limit: int = 6,
    default: str = "",
) -> str:
    keywords = extract_keywords(texts, limit=limit)
    if not keywords:
        return default
    localized = localize_tokens(keywords)
    return f"{prefix}：{'、'.join(localized)}。"
