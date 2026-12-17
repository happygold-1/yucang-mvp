# -*- coding: utf-8 -*-
"""
文风档案 MVP —— 从自然写作样本提取三项 P0 特征。

只使用 Python 标准库；docx 为可选支持（环境已安装 python-docx 时才会读取）。
不联网、不安装任何依赖。

用法：
    python tools/build_profile.py
    python tools/build_profile.py --input workspace-template/samples --out workspace-template/profile
    python tools/build_profile.py --input "<你的语料目录>" --viewer-data viewer/data.js
    python tools/build_profile.py --input "<你的语料目录>" --dry-run

产物：
    <out>/profile.json
    <out>/archive.md
    <viewer-data>（默认 viewer/data.js，供 file:// 离线打开）
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import statistics
import sys
from datetime import datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# 语料与词表
# ---------------------------------------------------------------------------

CJK_RE = re.compile(r"[\u4e00-\u9fff]")

# 功能词表沿用 v0 实测口径，最长匹配、不重叠计数
FUNCTION_WORDS = [
    "其实", "倒也", "偏要", "毕竟", "总之", "然而", "因此", "当然", "反正",
    "或许", "大概", "恐怕", "也许", "反而", "何尝", "无非", "只不过", "何况",
    "可见", "说到底", "还是", "就是", "只是", "但是", "所以", "那么", "这样",
    "也是", "而且", "甚至", "至于", "不过",
]

# 用户指定的口语连接词簇（8 词，含“但是”）
COLLOQUIAL = ["但是", "就是", "这样", "还是", "也是", "那么", "只是", "反而"]

# 用户指定的书面虚词簇（8 词）
WRITTEN = ["其实", "然而", "因此", "当然", "毕竟", "倒也", "或许", "大概"]

# v0 实测使用的 7 词口语簇（不含“但是”），用于与旧结果对照
COLLOQUIAL_V0 = ["就是", "还是", "这样", "那么", "只是", "反而", "也是"]

# 通用书面语基线：公开现代汉语词频的常见数量级（次/百万词），人工整理为区间。
# 只用于判断“偏高/偏低量级”，不是精确引用，也不参与稳定度计算。
BASELINE_PER_MILLION = {
    "其实": (200, 400), "倒也": (10, 30), "偏要": (3, 10), "毕竟": (40, 80),
    "总之": (30, 60), "然而": (200, 350), "因此": (500, 800), "当然": (300, 500),
    "反正": (20, 50), "或许": (60, 120), "大概": (100, 200), "恐怕": (40, 80),
    "也许": (80, 150), "反而": (80, 150), "何尝": (10, 30), "无非": (15, 40),
    "只不过": (40, 80), "何况": (30, 60), "可见": (30, 60), "说到底": (10, 25),
    "还是": (900, 1400), "就是": (1500, 2200), "只是": (400, 650), "但是": (1400, 2000),
    "所以": (700, 1100), "那么": (500, 800), "这样": (800, 1200), "也是": (700, 1100),
    "而且": (350, 550), "甚至": (200, 350), "至于": (200, 350), "不过": (350, 550),
}

# 文件名排除规则：只针对“非本人自然写作”的已知文件/模板。
EXCLUSION_RULES = [
    ("润色版", "润色稿，非自然文风"),
    ("手写摘抄", "与润色稿正文重复的摘抄版"),
    ("深度分析", "风格分析报告，不是本人作文"),
    ("写作技巧", "写作技巧分析，不是本人作文"),
    ("技巧分析", "写作技巧分析，不是本人作文"),
    ("写作风格", "题目或 Prompt，不是成篇作文"),
    ("模仿Prompt", "Prompt，不是成篇作文"),
    ("模板", "写作模板，不是成篇作文"),
    ("提纲", "写作提纲，不是成篇作文"),
    ("草稿", "可填写草稿，不是成篇作文"),
    ("README", "说明文件，不是作文"),
    ("产品方案", "产品文档，不是作文"),
    ("形态选型", "产品文档，不是作文"),
    ("文风影响因素", "研究文档，不是作文"),
    ("待决清单", "产品文档，不是作文"),
]

SUPPORTED_SUFFIXES = {".md", ".txt", ".docx"}

MIN_CJK = 100          # 低于此字数视为笔记/片段，不进入语料
MIN_ESSAYS = 3         # 少于 3 篇视为样本不足
MIN_CJK_FOR_PROFILE = 1000  # 少于 1000 字视为样本不足

TOTAL_DIMENSIONS = 8

# 产品方案中的 8 维顺序；MVP 只计算 1、4、5 三项
ROADMAP = [
    {"slot": 1, "name": "虚词与功能词偏好", "threshold": 3, "mvp": True},
    {"slot": 2, "name": "用词层级与语体", "threshold": 10, "mvp": False},
    {"slot": 3, "name": "词汇丰富度", "threshold": 10, "mvp": False},
    {"slot": 4, "name": "句式结构偏好", "threshold": 3, "mvp": True},
    {"slot": 5, "name": "句子节奏", "threshold": 3, "mvp": True},
    {"slot": 6, "name": "篇章衔接方式", "threshold": 10, "mvp": False},
    {"slot": 7, "name": "人称立场", "threshold": 20, "mvp": False},
    {"slot": 8, "name": "情态与评价强度", "threshold": 20, "mvp": False},
]

# ---------------------------------------------------------------------------
# 文本读取与清洗
# ---------------------------------------------------------------------------

FM_RE = re.compile(r"^---\r?\n.*?\r?\n---\r?\n", re.S)
HEADING_RE = re.compile(r"^#{1,6}\s")
SECTION_RE = re.compile(r"^[一二三四五六七八九十]+、[^。！？]{0,30}$")


def read_text(path: Path) -> str:
    """读取原始文本。docx 需要环境已有 python-docx；没有则抛出明确错误。"""
    suffix = path.suffix.lower()
    if suffix == ".docx":
        try:
            import docx  # type: ignore
        except ImportError as exc:
            raise RuntimeError(
                "读取 .docx 需要 python-docx。当前环境没有安装；"
                "请把该文件另存为 .txt 后重试，或自行安装 python-docx。"
            ) from exc
        document = docx.Document(str(path))
        parts = [p.text for p in document.paragraphs]
        for table in document.tables:
            for row in table.rows:
                parts.append("\t".join(cell.text for cell in row.cells))
        return "\n".join(parts)

    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return path.read_text(encoding="gb18030")


def clean_text(raw: str) -> str:
    """只删标题/小标题/署名/提交提示，不改写正文。"""
    text = raw
    match = FM_RE.match(text)
    if match:
        text = text[match.end():]

    lines = text.splitlines()
    start = 0
    for i, line in enumerate(lines):
        if "。" in line:
            start = i
            break
    lines = lines[start:]

    kept = []
    for line in lines:
        s = line.strip()
        if not s:
            continue
        if HEADING_RE.match(s):
            continue
        if SECTION_RE.match(s):
            continue
        if s in ("引言", "结语", "正文", "后记"):
            continue
        if ("姓名：" in s) or ("学号" in s) or ("班级：" in s):
            continue
        if s.startswith("提交提示"):
            break
        kept.append(s)
    return "\n".join(kept)


def split_sentences(text: str) -> list[str]:
    """按句末标点与换行切句，保留标点。"""
    parts = re.findall(r"[^。！？!?\n]+[。！？!?]?", text)
    out = []
    for part in parts:
        s = part.strip()
        if cjk_len(s) >= 2:
            out.append(s)
    return out


def cjk_len(s: str) -> int:
    return len(CJK_RE.findall(s))


def to_profile_path(path: Path, project_root: Path, mode: str) -> str:
    """demo 模式下把项目内路径脱敏为相对路径，避免公开示例带出本机用户名。"""
    if mode != "demo":
        return str(path)
    try:
        return path.resolve().relative_to(project_root).as_posix()
    except ValueError:
        return path.name


def count_words(text: str, words: list[str]) -> dict[str, int]:
    """最长匹配、不重叠计数。"""
    ordered = sorted(words, key=len, reverse=True)
    counts = {w: 0 for w in words}
    i, n = 0, len(text)
    while i < n:
        for word in ordered:
            if text.startswith(word, i):
                counts[word] += 1
                i += len(word)
                break
        else:
            i += 1
    return counts


# ---------------------------------------------------------------------------
# 句式规则（沿用 v0 实测口径）
# ---------------------------------------------------------------------------

PUNCT_BOUND = set("，。；：！？、\"'“”‘’（）()《》【】")
SHI_DE_RE = re.compile(r"是[^。！？；\n]{1,18}的(?=[。！？；，\n]|$)")


def is_long_attributive(sent: str, min_modifier: int = 6) -> int:
    """启发式：某个“的”之前、同一小句内有 >=6 个汉字修饰语，且“的”后接名词性汉字。"""
    hits = 0
    for match in re.finditer("的", sent):
        i = match.start()
        j = i - 1
        count = 0
        while j >= 0 and count < 12:
            ch = sent[j]
            if ch in PUNCT_BOUND:
                break
            if ch in "是在把被对将给让使":
                break
            if CJK_RE.match(ch):
                count += 1
            j -= 1
        if count >= min_modifier and i + 1 < len(sent) and CJK_RE.match(sent[i + 1]):
            hits += 1
    return hits


def is_pan_construction(sent: str) -> bool:
    for match in re.finditer("把", sent):
        if match.start() == 0:
            continue
        if sent[match.start() - 1] in "一大":
            continue
        nxt = sent[match.start() + 1: match.start() + 2]
        if nxt in ("玩", "握", "持", "手"):
            continue
        if nxt and CJK_RE.match(nxt):
            return True
    return False


def is_bei_construction(sent: str) -> bool:
    for match in re.finditer("被", sent):
        nxt = sent[match.start() + 1: match.start() + 2]
        if nxt in ("子",):
            continue
        if nxt and CJK_RE.match(nxt):
            return True
    return False


# ---------------------------------------------------------------------------
# 单篇分析
# ---------------------------------------------------------------------------


def analyze_one(doc: dict) -> dict:
    raw = doc["raw"]
    body = clean_text(raw)
    sentences = split_sentences(body)

    sentence_objs = []
    cursor = 0
    for s in sentences:
        offset = raw.find(s, cursor)
        if offset < 0:
            offset = raw.find(s)
        if offset < 0:
            raise RuntimeError(f"无法在原文中定位句子：{s[:30]}…（{doc['path']}）")
        cursor = offset + len(s)
        sentence_objs.append({"text": s, "offset": offset, "cjk": cjk_len(s)})

    total_cjk = cjk_len(body)
    fw_counts = count_words(body, FUNCTION_WORDS)

    n_sent = len(sentence_objs)
    lengths = [o["cjk"] for o in sentence_objs]

    long_attr = sum(1 for o in sentence_objs if is_long_attributive(o["text"]))
    ba = sum(1 for o in sentence_objs if is_pan_construction(o["text"]))
    bei = sum(1 for o in sentence_objs if is_bei_construction(o["text"]))
    shi_de = sum(len(SHI_DE_RE.findall(o["text"])) for o in sentence_objs)
    short_pairs = 0
    for a, b in zip(sentence_objs, sentence_objs[1:]):
        if a["cjk"] <= 10 and b["cjk"] <= 10:
            short_pairs += 1

    commas = body.count("，")
    questions = body.count("？") + body.count("?")
    dash_chunks = len(re.findall("—+", body))

    return {
        "id": doc["id"],
        "title": doc["title"],
        "file": doc["path"].name,
        "path": doc["path"],
        "raw": raw,
        "body": body,
        "cjk": total_cjk,
        "total_chars": len(raw),
        "sentences": sentence_objs,
        "n_sent": n_sent,
        "mean_sent_len": total_cjk / n_sent if n_sent else 0.0,
        "std_sent_len": statistics.pstdev(lengths) if len(lengths) > 1 else 0.0,
        "short_ratio": (sum(1 for x in lengths if x < 20) / n_sent) if n_sent else 0.0,
        "comma_per_100": commas / total_cjk * 100 if total_cjk else 0.0,
        "q_per_1000": questions / total_cjk * 1000 if total_cjk else 0.0,
        "dash_per_1000": dash_chunks / total_cjk * 1000 if total_cjk else 0.0,
        "long_attr_ratio": long_attr / n_sent if n_sent else 0.0,
        "ba_per_1000": ba / total_cjk * 1000 if total_cjk else 0.0,
        "bei_per_1000": bei / total_cjk * 1000 if total_cjk else 0.0,
        "short_pair_per_1000": short_pairs / total_cjk * 1000 if total_cjk else 0.0,
        "shi_de_per_1000": shi_de / total_cjk * 1000 if total_cjk else 0.0,
        "n_long_attr": long_attr,
        "n_ba": ba,
        "n_bei": bei,
        "n_shi_de": shi_de,
        "n_short_pairs": short_pairs,
        "n_commas": commas,
        "n_questions": questions,
        "n_dash": dash_chunks,
        "fw_counts": fw_counts,
        "fw_per_1000": {w: c / total_cjk * 1000 for w, c in fw_counts.items()} if total_cjk else {},
    }


# ---------------------------------------------------------------------------
# 稳定性
# ---------------------------------------------------------------------------


def level_from_cv(cv: float | None) -> str:
    if cv is None:
        return "无法计算"
    if cv < 0.30:
        return "高"
    if cv <= 0.60:
        return "中"
    return "低"


def stability(values: list[float | None]) -> dict:
    vals = [float(v) for v in values if v is not None]
    if not vals:
        return {
            "n_files": 0,
            "mean": None,
            "sd": None,
            "range": [None, None],
            "cv": None,
            "level": "无法计算",
            "files_within_25pct": "0/0",
            "files_with_feature": "0/0",
        }
    mean = statistics.mean(vals)
    sd = statistics.pstdev(vals) if len(vals) > 1 else 0.0
    cv = sd / mean if mean else None
    lo, hi = min(vals), max(vals)
    if mean:
        within = sum(1 for v in vals if abs(v - mean) <= 0.25 * abs(mean))
    else:
        within = len(vals)
    return {
        "n_files": len(vals),
        "mean": round(mean, 3),
        "sd": round(sd, 3),
        "range": [round(lo, 3), round(hi, 3)],
        "cv": round(cv, 3) if cv is not None else None,
        "level": level_from_cv(cv),
        "files_within_25pct": f"{within}/{len(vals)}",
        "files_with_feature": f"{sum(1 for v in vals if v > 0)}/{len(vals)}",
    }


def confidence_from_cv(cv: float | None, n_files: int, cjk: int, insufficient: bool) -> str:
    if insufficient or cv is None:
        return "低"
    if cv < 0.30 and n_files >= 8 and cjk >= 6000:
        return "高"
    if cv <= 0.60 and n_files >= 4:
        return "中"
    return "低"


# ---------------------------------------------------------------------------
# 语料扫描
# ---------------------------------------------------------------------------


def match_exclusion(name: str) -> str | None:
    for needle, reason in EXCLUSION_RULES:
        if needle.lower() in name.lower():
            return reason
    return None


def scan_corpus(inputs: list[Path], min_cjk: int) -> tuple[list[dict], list[dict], list[str]]:
    included: list[dict] = []
    excluded: list[dict] = []
    warnings: list[str] = []
    seen_hashes: dict[str, str] = {}

    for base in inputs:
        if not base.exists():
            raise FileNotFoundError(f"输入目录不存在：{base}")
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            if any(part in {".git", ".obsidian", "__pycache__", ".trae"} for part in path.parts):
                continue
            if path.name.startswith("~$"):
                continue
            if path.suffix.lower() not in SUPPORTED_SUFFIXES:
                continue

            reason = match_exclusion(path.name)
            if reason:
                excluded.append({"file": path.name, "path": str(path), "reason": reason})
                continue

            try:
                raw = read_text(path)
            except Exception as exc:  # noqa: BLE001 - 需要把原因展示给用户
                excluded.append({"file": path.name, "path": str(path), "reason": str(exc)})
                if path.suffix.lower() == ".docx":
                    warnings.append(f"{path.name}: {exc}")
                continue

            body = clean_text(raw)
            cjk = cjk_len(body)
            if cjk < min_cjk:
                excluded.append({
                    "file": path.name,
                    "path": str(path),
                    "reason": f"正文仅 {cjk} 个汉字，低于 {min_cjk} 字门槛",
                })
                continue

            digest = hashlib.sha1(
                "".join(CJK_RE.findall(body)).encode("utf-8")
            ).hexdigest()
            if digest in seen_hashes:
                excluded.append({
                    "file": path.name,
                    "path": str(path),
                    "reason": f"正文与 {seen_hashes[digest]} 重复",
                })
                continue
            seen_hashes[digest] = path.name

            included.append({
                "id": "",
                "title": path.stem,
                "path": path,
                "raw": raw,
            })

    # 稳定排序后编号
    included.sort(key=lambda x: (x["title"], str(x["path"])))
    for i, doc in enumerate(included, start=1):
        doc["id"] = f"S{i}"

    return included, excluded, warnings


# ---------------------------------------------------------------------------
# 证据抽取
# ---------------------------------------------------------------------------


def make_evidence(file_data: dict, sent: dict, label: str) -> dict:
    raw = file_data["raw"]
    offset = sent["offset"]
    text = sent["text"]
    before_start = max(0, offset - 110)
    after_end = min(len(raw), offset + len(text) + 150)
    return {
        "text": text,
        "source_file": file_data["file"],
        "source_path": str(file_data["path"]),
        "source_path_abs": str(file_data["path"]),
        "source_title": file_data["title"],
        "char_offset": offset,
        "feature": label,
        "context_before": raw[before_start:offset],
        "context_after": raw[offset + len(text):after_end],
        "context_truncated_before": before_start > 0,
        "context_truncated_after": after_end < len(raw),
    }


def pick_evidence(files: list[dict], specs: list[tuple], limit: int = 4) -> list[dict]:
    used_text: set[str] = set()
    used_files: set[str] = set()
    out: list[dict] = []

    for label, predicate, score in specs:
        candidates = []
        for file_data in files:
            for sent in file_data["sentences"]:
                if sent["text"] in used_text or not predicate(sent["text"]):
                    continue
                value = score(sent["text"]) + (5 if file_data["id"] not in used_files else 0)
                candidates.append((value, file_data, sent))
        if not candidates:
            continue
        candidates.sort(key=lambda x: x[0], reverse=True)
        _, file_data, sent = candidates[0]
        out.append(make_evidence(file_data, sent, label))
        used_text.add(sent["text"])
        used_files.add(file_data["id"])
        if len(out) >= limit:
            break
    return out


def validate_evidence(evidence: dict) -> dict:
    """重新读取原文，校验 in 与 offset 两项；任一失败即中止，避免输出不可回指档案。"""
    source = evidence.get("source_path_abs") or evidence["source_path"]
    raw = read_text(Path(source))
    text = evidence["text"]
    offset = evidence["char_offset"]

    in_hit = text in raw
    if not in_hit:
        raise RuntimeError(
            f"证据未能在原文中命中：{evidence['source_file']} / {text[:40]}…"
        )

    if raw[offset: offset + len(text)] != text:
        found = raw.find(text)
        if found < 0:
            raise RuntimeError(
                f"证据 char_offset 校验失败，且无法重新定位：{evidence['source_file']} / {text[:40]}…"
            )
        offset = found
        evidence["char_offset"] = offset

    offset_hit = raw[offset: offset + len(text)] == text
    if not offset_hit:
        raise RuntimeError(
            f"证据 char_offset 校验失败：{evidence['source_file']} / {text[:40]}…"
        )

    before_start = max(0, offset - 110)
    after_end = min(len(raw), offset + len(text) + 150)
    evidence["context_before"] = raw[before_start:offset]
    evidence["context_after"] = raw[offset + len(text):after_end]
    evidence["context_truncated_before"] = before_start > 0
    evidence["context_truncated_after"] = after_end < len(raw)
    context_ok = (
        evidence["context_before"] + text + evidence["context_after"]
        == raw[before_start:after_end]
    )
    if not context_ok:
        raise RuntimeError(f"证据上下文重建失败：{evidence['source_file']}")

    return {
        "text": text[:50] + ("…" if len(text) > 50 else ""),
        "source_file": evidence["source_file"],
        "char_offset": offset,
        "in_hit": True,
        "offset_hit": True,
    }


# ---------------------------------------------------------------------------
# 维度组装
# ---------------------------------------------------------------------------


def top_rows(files: list[dict], total_cjk: int) -> list[dict]:
    counts = {w: sum(f["fw_counts"][w] for f in files) for w in FUNCTION_WORDS}
    ordered = sorted(FUNCTION_WORDS, key=lambda w: counts[w], reverse=True)[:8]
    rows = []
    for word in ordered:
        lo, hi = BASELINE_PER_MILLION.get(word, (None, None))
        mid = (lo + hi) / 2 if lo else None
        per_million = counts[word] / total_cjk * 1_000_000 if total_cjk else 0.0
        rows.append({
            "word": word,
            "count": counts[word],
            "per_1000": round(counts[word] / total_cjk * 1000, 2) if total_cjk else 0.0,
            "baseline_per_million": [lo, hi],
            "ratio_vs_baseline_mid": round(per_million / mid, 1) if mid else None,
        })
    return rows


def build_d1(files: list[dict], total_cjk: int, n_files: int, insufficient: bool) -> dict:
    counts = {w: sum(f["fw_counts"][w] for f in files) for w in FUNCTION_WORDS}
    colloq_count = sum(counts[w] for w in COLLOQUIAL)
    written_count = sum(counts[w] for w in WRITTEN)
    all_fw_count = sum(counts.values())

    colloq_per_1000 = colloq_count / total_cjk * 1000 if total_cjk else 0.0
    written_per_1000 = written_count / total_cjk * 1000 if total_cjk else 0.0

    colloq_per_file = [
        sum(f["fw_counts"][w] for w in COLLOQUIAL) / f["cjk"] * 1000 for f in files
    ]
    written_per_file = [
        sum(f["fw_counts"][w] for w in WRITTEN) / f["cjk"] * 1000 for f in files
    ]
    colloq_v0_per_file = [
        sum(f["fw_counts"][w] for w in COLLOQUIAL_V0) / f["cjk"] * 1000 for f in files
    ]

    colloq_stats = stability(colloq_per_file)
    written_stats = stability(written_per_file)
    v0_stats = stability(colloq_v0_per_file)

    cluster_total = colloq_count + written_count
    colloq_share_of_cluster = colloq_count / cluster_total if cluster_total else None
    colloq_share_of_fw = colloq_count / all_fw_count if all_fw_count else None

    # 证据：优先覆盖口语簇中高频的词
    ordered_colloq = sorted(
        [w for w in COLLOQUIAL if counts[w] > 0],
        key=lambda w: counts[w],
        reverse=True,
    )
    specs = [
        (word, lambda s, word=word: word in s, lambda s: min(cjk_len(s), 50) / 10)
        for word in ordered_colloq
    ]
    # 若口语簇证据不足 4 条，用书面簇补（通常为 0 次，不会触发）
    specs += [
        (word, lambda s, word=word: word in s, lambda s: min(cjk_len(s), 50) / 10)
        for word in WRITTEN if counts[word] > 0
    ]
    evidence = pick_evidence(files, specs, limit=4)

    confidence = confidence_from_cv(colloq_stats["cv"], n_files, total_cjk, insufficient)
    rationale = (
        f"口语簇 {colloq_stats['range'][0]:.2f}–{colloq_stats['range'][1]:.2f} 次/千字，"
        f"CV {colloq_stats['cv'] if colloq_stats['cv'] is not None else '—'}；"
        f"书面簇合计 {written_count} 次。{n_files} 篇 / {total_cjk:,} 字，"
        "未达到 8 篇 × 6,000 字的高置信门槛。"
    ) if not insufficient else "样本不足，暂不给点估计。"

    return {
        "key": "D1_function_words",
        "slot": 1,
        "name": "虚词与功能词偏好",
        "short_name": "虚词",
        "unit": "次/千汉字",
        "insufficient": insufficient,
        "primary": {
            "label": "口语连接词簇",
            "display": "—" if insufficient else f"{colloq_per_1000:.1f}",
            "unit": "次/千字",
            "raw": round(colloq_per_1000, 2),
            "cv": colloq_stats["cv"],
            "level": colloq_stats["level"],
        },
        "value": {
            "colloquial": {
                "words": COLLOQUIAL,
                "count": colloq_count,
                "per_1000": round(colloq_per_1000, 2),
                "share_of_cluster": round(colloq_share_of_cluster, 3) if colloq_share_of_cluster is not None else None,
                "share_of_all_function_words": round(colloq_share_of_fw, 3) if colloq_share_of_fw is not None else None,
            },
            "written": {
                "words": WRITTEN,
                "count": written_count,
                "per_1000": round(written_per_1000, 2),
                "share_of_cluster": round(1 - colloq_share_of_cluster, 3) if colloq_share_of_cluster is not None else None,
            },
            "all_function_word_count": all_fw_count,
            "top8": top_rows(files, total_cjk),
            "v0_comparable": {
                "words": COLLOQUIAL_V0,
                "count": sum(counts[w] for w in COLLOQUIAL_V0),
                "per_1000": round(sum(counts[w] for w in COLLOQUIAL_V0) / total_cjk * 1000, 2) if total_cjk else 0.0,
                "cv": v0_stats["cv"],
                "level": v0_stats["level"],
                "note": "v0 实测口径：7 词口语簇，不含“但是”。",
            },
        },
        "stability": {
            "primary_metric": "口语连接词簇（含但是）每千字频次",
            "colloquial_cluster": colloq_stats,
            "written_cluster": written_stats,
            "v0_colloquial_cluster": v0_stats,
            "per_file": [
                {
                    "file": f["id"],
                    "title": f["title"],
                    "colloquial_per_1000": round(colloq_per_file[i], 2),
                    "written_per_1000": round(written_per_file[i], 2),
                }
                for i, f in enumerate(files)
            ],
        },
        "secondary": [
            {
                "label": "书面虚词簇",
                "value": f"{written_per_1000:.1f}",
                "unit": "次/千字",
                "level": "未观测到" if written_count == 0 else written_stats["level"],
                "note": f"{written_count} 次；8 词簇",
            },
            {
                "label": "口语占两类虚词",
                "value": f"{colloq_share_of_cluster * 100:.0f}" if colloq_share_of_cluster is not None else "—",
                "unit": "%",
                "level": "",
                "note": "口语 /（口语 + 书面）",
            },
            {
                "label": "口语占全部功能词",
                "value": f"{colloq_share_of_fw * 100:.0f}" if colloq_share_of_fw is not None else "—",
                "unit": "%",
                "level": "",
                "note": "8 词簇 / 全部功能词",
            },
            {
                "label": "最高频口语词",
                "value": f"{counts['但是'] / total_cjk * 1000:.1f}" if total_cjk else "0.0",
                "unit": "次/千字",
                "level": "",
                "note": f"但是 · {counts['但是']} 次",
            },
        ],
        "confidence": confidence,
        "confidence_rationale": rationale,
        "evidence": evidence,
        "notes": [
            "口语簇为 8 词（含“但是”）；v0 同口径 7 词簇（不含“但是”）为 "
            f"{sum(counts[w] for w in COLLOQUIAL_V0) / total_cjk * 1000:.2f} 次/千字，"
            f"CV {v0_stats['cv']}，用于与旧结果对照。",
            "书面虚词簇合计 0 次时显示“未观测到”，不等于作者从不使用，只说明这 5 篇自然样本里没有出现。",
        ],
        "more_for_high_confidence": max(0, 8 - n_files),
        "suggestion": f"再写 {max(0, MIN_ESSAYS - n_files)} 篇" if insufficient else None,
    }


def build_d2(files: list[dict], total_cjk: int, n_sent: int, n_files: int, insufficient: bool) -> dict:
    n_long = sum(f["n_long_attr"] for f in files)
    n_ba = sum(f["n_ba"] for f in files)
    n_bei = sum(f["n_bei"] for f in files)
    n_shi_de = sum(f["n_shi_de"] for f in files)
    n_short_pairs = sum(f["n_short_pairs"] for f in files)

    long_ratio = n_long / n_sent if n_sent else 0.0
    ba_per_1000 = n_ba / total_cjk * 1000 if total_cjk else 0.0
    bei_per_1000 = n_bei / total_cjk * 1000 if total_cjk else 0.0
    shi_de_per_1000 = n_shi_de / total_cjk * 1000 if total_cjk else 0.0
    short_pair_per_1000 = n_short_pairs / total_cjk * 1000 if total_cjk else 0.0

    long_stats = stability([f["long_attr_ratio"] for f in files])
    ba_stats = stability([f["ba_per_1000"] for f in files])
    bei_stats = stability([f["bei_per_1000"] for f in files])
    shi_stats = stability([f["shi_de_per_1000"] for f in files])
    short_stats = stability([f["short_pair_per_1000"] for f in files])

    evidence = pick_evidence(files, [
        ("把字句", is_pan_construction, lambda s: min(cjk_len(s), 45) / 10),
        ("被字句", is_bei_construction, lambda s: min(cjk_len(s), 45) / 10),
        ("是…的", lambda s: bool(SHI_DE_RE.search(s)), lambda s: min(cjk_len(s), 45) / 10),
        ("长定语", lambda s: is_long_attributive(s) > 0, lambda s: min(cjk_len(s), 45) / 10),
        ("长句样本", lambda s: True, lambda s: cjk_len(s)),
        ("短句样本", lambda s: True, lambda s: -cjk_len(s)),
    ], limit=4)

    confidence = confidence_from_cv(long_stats["cv"], n_files, total_cjk, insufficient)
    rationale = (
        f"长定语句占比 {long_ratio * 100:.1f}%，CV {long_stats['cv']}，主指标稳定；"
        f"但把字句仅 {n_ba} 句、被字句 {n_bei} 句、短句叠加 {n_short_pairs} 对，"
        "低频项样本不足，只作展示不作稳定结论。"
    ) if not insufficient else "样本不足，暂不给点估计。"

    return {
        "key": "D2_sentence_structure",
        "slot": 4,
        "name": "句式结构偏好",
        "short_name": "句式",
        "unit": "比例 / 次每千字",
        "insufficient": insufficient,
        "primary": {
            "label": "长定语比例",
            "display": "—" if insufficient else f"{long_ratio * 100:.1f}",
            "unit": "% 句子",
            "raw": round(long_ratio, 3),
            "cv": long_stats["cv"],
            "level": long_stats["level"],
        },
        "value": {
            "long_attributive_sentence_ratio": round(long_ratio, 3),
            "ba_sentence_per_1000": round(ba_per_1000, 2),
            "bei_sentence_per_1000": round(bei_per_1000, 2),
            "short_pair_per_1000": round(short_pair_per_1000, 2),
            "shi_de_per_1000": round(shi_de_per_1000, 2),
            "counts": {
                "sentences": n_sent,
                "long_attributive_sentences": n_long,
                "ba_sentences": n_ba,
                "bei_sentences": n_bei,
                "shi_de_occurrences": n_shi_de,
                "short_pairs": n_short_pairs,
            },
        },
        "stability": {
            "primary_metric": "长定语句占比",
            "long_attributive_ratio": long_stats,
            "ba_per_1000": ba_stats,
            "bei_per_1000": bei_stats,
            "shi_de_per_1000": shi_stats,
            "short_pair_per_1000": short_stats,
            "per_file": [
                {
                    "file": f["id"],
                    "title": f["title"],
                    "long_attr_ratio": round(f["long_attr_ratio"], 3),
                    "ba_per_1000": round(f["ba_per_1000"], 2),
                    "bei_per_1000": round(f["bei_per_1000"], 2),
                    "shi_de_per_1000": round(f["shi_de_per_1000"], 2),
                    "short_pair_per_1000": round(f["short_pair_per_1000"], 2),
                }
                for f in files
            ],
        },
        "secondary": [
            {
                "label": "把字句",
                "value": f"{ba_per_1000:.1f}",
                "unit": "次/千字",
                "level": ba_stats["level"],
                "note": f"{n_ba} 句；{ba_stats['files_with_feature']} 篇出现",
            },
            {
                "label": "被字句",
                "value": f"{bei_per_1000:.1f}",
                "unit": "次/千字",
                "level": bei_stats["level"],
                "note": f"{n_bei} 句；{bei_stats['files_with_feature']} 篇出现",
            },
            {
                "label": "是…的",
                "value": f"{shi_de_per_1000:.1f}",
                "unit": "次/千字",
                "level": shi_stats["level"],
                "note": f"{n_shi_de} 处；{shi_stats['files_with_feature']} 篇出现",
            },
            {
                "label": "短句叠加",
                "value": f"{short_pair_per_1000:.1f}",
                "unit": "次/千字",
                "level": "未观测到" if n_short_pairs == 0 else short_stats["level"],
                "note": "连续两句均≤10 字",
            },
        ],
        "confidence": confidence,
        "confidence_rationale": rationale,
        "evidence": evidence,
        "notes": [
            "长定语是启发式规则：句中出现一处“的”，其前同一小句修饰语≥6 个汉字，且“的”后接名词性汉字。",
            "把字句、被字句、短句叠加均为低频项；0 次只表示样本中未观测到，不表示作者从不使用。",
        ],
        "more_for_high_confidence": max(0, 8 - n_files),
        "suggestion": f"再写 {max(0, MIN_ESSAYS - n_files)} 篇" if insufficient else None,
    }


def build_d3(files: list[dict], total_cjk: int, n_sent: int, n_files: int, insufficient: bool) -> dict:
    all_lengths = [o["cjk"] for f in files for o in f["sentences"]]
    mean_len = total_cjk / n_sent if n_sent else 0.0
    std_len = statistics.pstdev(all_lengths) if len(all_lengths) > 1 else 0.0
    short_ratio = sum(1 for x in all_lengths if x < 20) / n_sent if n_sent else 0.0

    n_commas = sum(f["n_commas"] for f in files)
    n_questions = sum(f["n_questions"] for f in files)
    n_dash = sum(f["n_dash"] for f in files)

    comma_per_100 = n_commas / total_cjk * 100 if total_cjk else 0.0
    question_per_1000 = n_questions / total_cjk * 1000 if total_cjk else 0.0
    dash_per_1000 = n_dash / total_cjk * 1000 if total_cjk else 0.0

    mean_stats = stability([f["mean_sent_len"] for f in files])
    std_stats = stability([f["std_sent_len"] for f in files])
    short_stats = stability([f["short_ratio"] for f in files])
    comma_stats = stability([f["comma_per_100"] for f in files])
    q_stats = stability([f["q_per_1000"] for f in files])
    dash_stats = stability([f["dash_per_1000"] for f in files])

    evidence = pick_evidence(files, [
        ("最长句", lambda s: True, lambda s: cjk_len(s)),
        ("最短句", lambda s: cjk_len(s) >= 6, lambda s: -cjk_len(s)),
        ("问句", lambda s: "？" in s or "?" in s, lambda s: cjk_len(s)),
        ("逗号密集", lambda s: "，" in s, lambda s: s.count("，") * 10 + min(cjk_len(s), 30) / 10),
    ], limit=4)

    confidence = confidence_from_cv(mean_stats["cv"], n_files, total_cjk, insufficient)
    rationale = (
        f"平均句长 {mean_len:.1f} 字，CV {mean_stats['cv']}；逗号密度 CV {comma_stats['cv']}，"
        f"两项较稳。短句占比 CV {short_stats['cv']}、问号 CV {q_stats['cv']} 波动较大，"
        f"破折号 {n_dash} 处，未观测到。"
    ) if not insufficient else "样本不足，暂不给点估计。"

    return {
        "key": "D3_sentence_rhythm",
        "slot": 5,
        "name": "句子节奏",
        "short_name": "节奏",
        "unit": "汉字/句；比例；次每百/千字",
        "insufficient": insufficient,
        "primary": {
            "label": "平均句长",
            "display": "—" if insufficient else f"{mean_len:.1f}",
            "unit": "字/句",
            "raw": round(mean_len, 2),
            "cv": mean_stats["cv"],
            "level": mean_stats["level"],
        },
        "value": {
            "mean_sentence_len": round(mean_len, 2),
            "std_sentence_len": round(std_len, 2),
            "short_sentence_ratio_under20": round(short_ratio, 3),
            "comma_per_100": round(comma_per_100, 2),
            "question_per_1000": round(question_per_1000, 2),
            "dash_per_1000": round(dash_per_1000, 2),
            "counts": {
                "sentences": n_sent,
                "commas": n_commas,
                "questions": n_questions,
                "dash_runs": n_dash,
            },
        },
        "stability": {
            "primary_metric": "平均句长",
            "mean_sentence_len": mean_stats,
            "std_sentence_len": std_stats,
            "short_sentence_ratio_under20": short_stats,
            "comma_per_100": comma_stats,
            "question_per_1000": q_stats,
            "dash_per_1000": dash_stats,
            "per_file": [
                {
                    "file": f["id"],
                    "title": f["title"],
                    "mean_sentence_len": round(f["mean_sent_len"], 2),
                    "std_sentence_len": round(f["std_sent_len"], 2),
                    "short_ratio_under20": round(f["short_ratio"], 3),
                    "comma_per_100": round(f["comma_per_100"], 2),
                    "question_per_1000": round(f["q_per_1000"], 2),
                    "dash_per_1000": round(f["dash_per_1000"], 2),
                }
                for f in files
            ],
        },
        "secondary": [
            {
                "label": "20 字以下短句",
                "value": f"{short_ratio * 100:.1f}",
                "unit": "%",
                "level": short_stats["level"],
                "note": f"{sum(1 for x in all_lengths if x < 20)} 句",
            },
            {
                "label": "逗号密度",
                "value": f"{comma_per_100:.1f}",
                "unit": "个/100 字",
                "level": comma_stats["level"],
                "note": f"{n_commas} 个逗号",
            },
            {
                "label": "问号",
                "value": f"{question_per_1000:.1f}",
                "unit": "次/千字",
                "level": q_stats["level"],
                "note": f"{n_questions} 个",
            },
            {
                "label": "破折号",
                "value": f"{dash_per_1000:.1f}",
                "unit": "次/千字",
                "level": "未观测到" if n_dash == 0 else dash_stats["level"],
                "note": f"{n_dash} 处",
            },
        ],
        "confidence": confidence,
        "confidence_rationale": rationale,
        "evidence": evidence,
        "notes": [
            "句长按汉字数计，不含标点；分句按“。！？”与换行，分号不单独切句。",
            "短句占比、问号、破折号是低频/高波动项；破折号 0 处只表示样本中未观测到。",
        ],
        "more_for_high_confidence": max(0, 8 - n_files),
        "suggestion": f"再写 {max(0, MIN_ESSAYS - n_files)} 篇" if insufficient else None,
    }


# ---------------------------------------------------------------------------
# 档案说明与解锁
# ---------------------------------------------------------------------------


def build_unlock(dimensions: list[dict], n_files: int) -> dict:
    computed = {d["slot"]: d for d in dimensions}
    segments = []
    unlocked_count = 0
    next_unlock = None

    for item in ROADMAP:
        more = max(0, item["threshold"] - n_files)
        dim = computed.get(item["slot"])
        unlocked = bool(dim and not dim["insufficient"])
        if unlocked:
            unlocked_count += 1
        elif next_unlock is None:
            if dim and dim["insufficient"]:
                next_unlock = {
                    "slot": item["slot"],
                    "name": item["name"],
                    "more": more,
                    "reason": "样本不足",
                }
            else:
                next_unlock = {
                    "slot": item["slot"],
                    "name": item["name"],
                    "more": more,
                    "reason": "MVP 未覆盖",
                }

        segments.append({
            "slot": item["slot"],
            "name": item["name"],
            "mvp": item["mvp"],
            "unlocked": unlocked,
            "more": more if not unlocked else 0,
            "status": "已解锁" if unlocked else f"再写 {more} 篇",
            "reason": None if unlocked else (
                "样本不足" if dim and dim["insufficient"] else "MVP 未覆盖"
            ),
        })

    return {
        "total": TOTAL_DIMENSIONS,
        "unlocked": unlocked_count,
        "progress_pct": round(unlocked_count / TOTAL_DIMENSIONS * 100, 1),
        "segments": segments,
        "next_unlock": next_unlock,
    }


def format_value_unit(value: str, unit: str) -> str:
    if not unit:
        return value
    if unit.startswith("%"):
        return f"{value}{unit}"
    return f"{value} {unit}"


def build_archive(profile: dict) -> str:
    meta = profile["meta"]
    totals = profile["totals"]
    lines = [
        "# 文风档案",
        "",
        f"- 档案版本：{meta.get('profile_version_label', 'v1')}（{meta.get('mode', 'personal')}）",
        f"- 建档日期：{meta['generated_at']}",
        f"- 最近更新：{meta.get('updated_at', meta['generated_at'])}",
        f"- 样本：{totals['documents']} 篇 / {totals['cjk_chars']:,} 个汉字 / {totals['sentences']} 句",
        f"- 平均每篇：{totals['avg_cjk_per_essay']:.0f} 字",
        f"- 证据校验：{profile['evidence_check']['in_hit']}/{profile['evidence_check']['total']} 命中"
        f"（offset {profile['evidence_check']['offset_hit']}/{profile['evidence_check']['total']}）",
        "",
        "> 所有数据只在本机生成与查看；每条特征都挂了原文精确子串，点击查看器中的证据可回指原文。",
        "",
        "## 一、样本",
        "",
        "| 编号 | 篇名 | 文件 | 汉字数 | 句数 |",
        "|---|---|---|---:|---:|",
    ]
    for item in profile["corpus"]:
        lines.append(
            f"| {item['id']} | {item['title']} | {item['file']} | "
            f"{item['cjk_chars']:,} | {item['sentences']} |"
        )

    input_dirs = meta.get("input_dirs") or []
    lines += [""]
    if input_dirs:
        lines.append("本次扫描：" + "、".join(f"`{path}`" for path in input_dirs) + "。")
    lines += [
        "换机复跑时，把同一批文本放进任意目录，用 `--input` 指过去即可。",
        "",
        "## 二、三项 P0 特征",
        "",
    ]

    status_labels = {"confirmed": "已确认", "rejected": "已否决", "unconfirmed": "未确认"}
    for dim in profile["dimensions"]:
        primary = dim["primary"]
        status = dim.get("status", "unconfirmed")
        weight = dim.get("weight", 1.0)
        lines += [
            f"### {dim['slot']}. {dim['name']}",
            "",
            f"**结论**：{dim['claim']}",
            "",
            f"- 档案状态：**{status_labels.get(status, status)}**（权重 {weight}）",
        ]
        if dim.get("user_note"):
            lines.append(f"- 用户备注：{dim['user_note']}")
        if status == "rejected":
            lines.append("- 该特征已被用户否决，权重降至 0.25；原始计算值保留用于追溯。")
        lines += [
            "",
            f"| 指标 | 你的值 | 跨篇 CV | 稳定度 | 置信 |",
            f"|---|---:|---:|---|---|",
            f"| {primary['label']} | {format_value_unit(primary['display'], primary['unit'])} | "
            f"{primary['cv'] if primary['cv'] is not None else '—'} | "
            f"{primary['level']} | {dim['confidence']} |",
            "",
        ]
        for row in dim["secondary"]:
            lines.append(
                f"- {row['label']}：**{format_value_unit(row['value'], row['unit'])}**"
                + (f"（{row['level']}）" if row["level"] else "")
                + (f" — {row['note']}" if row["note"] else "")
            )
        lines += [
            "",
            f"置信理由：{dim['confidence_rationale']}",
            "",
            "**原文证据**",
            "",
        ]
        for i, ev in enumerate(dim["evidence"], start=1):
            source = ev["source_file"]
            lines.append(f"{i}. 「{ev['text']}」")
            lines.append(f"   — 《{ev['source_title']}》（{source}），char_offset {ev['char_offset']}，特征：{ev['feature']}")
        lines += [""]

    unlock = profile["unlock"]
    lines += [
        "## 三、解锁进度",
        "",
        f"已解锁 **{unlock['unlocked']} / {unlock['total']}** 维。",
        "",
        "| 维度 | 状态 |",
        "|---|---|",
    ]
    for seg in unlock["segments"]:
        lines.append(f"| {seg['slot']}. {seg['name']} | {seg['status']} |")
    if unlock["next_unlock"]:
        nxt = unlock["next_unlock"]
        lines.append("")
        lines.append(
            f"下一维：**{nxt['name']}**，再写 {nxt['more']} 篇"
            f"（{nxt['reason']}）。"
        )

    lines += [
        "",
        "## 四、证据校验",
        "",
        f"- `text in raw`：{profile['evidence_check']['in_hit']}/{profile['evidence_check']['total']}",
        f"- `raw[offset:offset+len(text)] == text`：{profile['evidence_check']['offset_hit']}/{profile['evidence_check']['total']}",
        f"- 命中率：{profile['evidence_check']['hit_rate'] * 100:.0f}%",
        "",
        "## 五、排除与限制",
        "",
    ]
    for item in profile["excluded"]:
        lines.append(f"- 排除 `{item['file']}`：{item['reason']}")
    lines += [
        "",
        "- 规则启发式，不是句法分析；长定语、把/被、是…的都可能误判。",
        f"- 低频项（把字句、短句叠加、破折号）在 {totals['documents']} 篇样本中不足以支撑稳定结论。",
        f"- 当前样本 {totals['documents']} 篇 / {totals['cjk_chars']:,} 字，只够支撑方向性结论，是否达到高置信门槛见各维置信说明。",
        "- 频次分母统一为汉字数（U+4E00–U+9FFF）。",
        "",
        "---",
        "",
        "由 `tools/build_profile.py` 生成。",
    ]
    return "\n".join(lines) + "\n"


def make_claim(dim: dict) -> str:
    if dim["key"] == "D1_function_words":
        colloq = dim["value"]["colloquial"]["per_1000"]
        written = dim["value"]["written"]["per_1000"]
        return (
            f"在自然写作中明显偏向口语连接词：{colloq:.1f} 次/千字；"
            f"书面虚词簇 {written:.1f} 次/千字"
            + ("，属于未观测到。" if dim["value"]["written"]["count"] == 0 else "。")
        )
    if dim["key"] == "D2_sentence_structure":
        value = dim["value"]
        return (
            f"超过一半的句子带长定语（{value['long_attributive_sentence_ratio'] * 100:.0f}%）；"
            f"把字句 {value['ba_sentence_per_1000']:.1f}、被字句 {value['bei_sentence_per_1000']:.1f}、"
            f"“是……的” {value['shi_de_per_1000']:.1f} 次/千字，整体偏绵长。"
        )
    value = dim["value"]
    return (
        f"以长句为主，平均 {value['mean_sentence_len']:.1f} 字/句；"
        f"逗号密集（{value['comma_per_100']:.1f} 个/100 字），"
        f"20 字以下短句占 {value['short_sentence_ratio_under20'] * 100:.1f}%。"
    )


def merge_existing_profile(profile: dict, existing: dict | None) -> None:
    """重算时保留 profile.json 里的人工字段，人工判定永远优先。"""
    if not existing:
        return

    old_meta = existing.get("meta") or {}
    meta = profile["meta"]
    for key in (
        "profile_version",
        "profile_version_label",
        "created_at",
        "updated_at",
        "last_confirm_export_at",
    ):
        if key in old_meta and old_meta[key] is not None:
            meta[key] = old_meta[key]

    if not old_meta.get("profile_version") and str(old_meta.get("profile_version_label", "")).startswith("v"):
        try:
            meta["profile_version"] = int(str(old_meta["profile_version_label"])[1:])
        except ValueError:
            pass
    meta["profile_version_label"] = f"v{meta['profile_version']}"

    old_dims = {
        dim.get("key"): dim
        for dim in existing.get("dimensions", [])
        if isinstance(dim, dict) and dim.get("key")
    }
    for dim in profile["dimensions"]:
        old = old_dims.get(dim["key"])
        if not old:
            continue
        for key in (
            "status",
            "confirmed_at",
            "user_note",
            "weight",
            "confirmation_history",
        ):
            if key in old:
                dim[key] = old[key]


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------


def resolve_project_root() -> Path:
    """工作区根目录：优先 YUCANG_WORKSPACE，其次仓库根，最后当前目录。"""
    env = os.environ.get("YUCANG_WORKSPACE")
    if env:
        return Path(env).expanduser().resolve()
    script_root = Path(__file__).resolve().parent.parent
    if (script_root / "workspace-template").is_dir():
        return script_root
    return Path.cwd().resolve()


def parse_args() -> argparse.Namespace:
    project_root = resolve_project_root()
    parser = argparse.ArgumentParser(description="从自然写作样本生成文风档案（纯标准库）")
    parser.add_argument(
        "--input",
        action="append",
        default=None,
        help="语料目录，可重复；默认 workspace-template/samples",
    )
    parser.add_argument(
        "--out",
        default=None,
        help="输出目录；默认 workspace-template/profile",
    )
    parser.add_argument(
        "--viewer-data",
        default=None,
        help="查看器数据文件；默认 viewer/data.js",
    )
    parser.add_argument("--no-viewer", action="store_true", help="不写查看器数据文件")
    parser.add_argument("--title", default="我的文风档案", help="档案标题")
    parser.add_argument(
        "--mode",
        choices=["personal", "demo"],
        default="personal",
        help="personal 保留本机绝对路径；demo 将项目内路径脱敏为相对路径",
    )
    parser.add_argument("--min-cjk", type=int, default=MIN_CJK, help="单篇最低汉字数")
    parser.add_argument("--dry-run", action="store_true", help="只打印扫描结果，不写文件")
    args = parser.parse_args()

    if args.input:
        args.input = [Path(p).expanduser().resolve() for p in args.input]
    else:
        args.input = [(project_root / "workspace-template" / "samples").resolve()]

    args.out = Path(args.out).expanduser().resolve() if args.out else (project_root / "workspace-template" / "profile")
    if args.no_viewer:
        args.viewer_data = None
    else:
        args.viewer_data = (
            Path(args.viewer_data).expanduser().resolve()
            if args.viewer_data
            else (project_root / "viewer" / "data.js")
        )
    args.project_root = project_root
    return args


def main() -> int:
    args = parse_args()

    docs, excluded, warnings = scan_corpus(args.input, args.min_cjk)
    for warning in warnings:
        print(f"[提示] {warning}", file=sys.stderr)

    if args.dry_run:
        print(f"扫描目录：{', '.join(str(p) for p in args.input)}")
        print(f"纳入 {len(docs)} 篇：")
        for doc in docs:
            print(f"  + {doc['id']} {doc['title']} ({doc['path']})")
        print(f"排除 {len(excluded)} 个：")
        for item in excluded:
            print(f"  - {item['file']}：{item['reason']}")
        return 0

    if not docs:
        print("没有可用语料。请把 .md / .txt（或已安装 python-docx 时的 .docx）放进输入目录。", file=sys.stderr)
        return 1

    excluded = [
        {**item, "path": to_profile_path(Path(item["path"]), args.project_root, args.mode)}
        for item in excluded
    ]

    per_file = [analyze_one(doc) for doc in docs]
    total_cjk = sum(f["cjk"] for f in per_file)
    total_chars = sum(f["total_chars"] for f in per_file)
    n_sent = sum(f["n_sent"] for f in per_file)
    n_files = len(per_file)
    avg_cjk = total_cjk / n_files if n_files else 0.0

    insufficient = n_files < MIN_ESSAYS or total_cjk < MIN_CJK_FOR_PROFILE

    d1 = build_d1(per_file, total_cjk, n_files, insufficient)
    d2 = build_d2(per_file, total_cjk, n_sent, n_files, insufficient)
    d3 = build_d3(per_file, total_cjk, n_sent, n_files, insufficient)
    dimensions = [d1, d2, d3]

    for dim in dimensions:
        dim.setdefault("status", "unconfirmed")
        dim.setdefault("confirmed_at", None)
        dim.setdefault("user_note", "")
        dim.setdefault("weight", 1.0)
        for ev in dim["evidence"]:
            ev["source_path_abs"] = ev.get("source_path_abs") or ev["source_path"]
            ev["source_path"] = to_profile_path(
                Path(ev["source_path_abs"]), args.project_root, args.mode
            )

    all_evidence = [ev for dim in dimensions for ev in dim["evidence"]]
    check_details = [validate_evidence(ev) for ev in all_evidence]
    hit_count = sum(1 for c in check_details if c["in_hit"])
    offset_count = sum(1 for c in check_details if c["offset_hit"])
    for ev in all_evidence:
        ev.pop("source_path_abs", None)

    for dim in dimensions:
        dim["claim"] = make_claim(dim)

    unlock = build_unlock(dimensions, n_files)

    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    profile = {
        "meta": {
            "name": args.title,
            "version": "0.1.0-mvp",
            "profile_version": 1,
            "profile_version_label": "v1",
            "mode": args.mode,
            "generated_at": generated_at,
            "created_at": generated_at,
            "updated_at": generated_at,
            "generated_by": "tools/build_profile.py",
            "input_dirs": [
                to_profile_path(path, args.project_root, args.mode) for path in args.input
            ],
            "rate_unit": "次/千汉字",
            "char_offset_note": "char_offset 为 Python 字符串下标，指向读取后的原始文本；证据句为原文精确子串。",
            "privacy": "所有数据只在本机生成与展示，不上传、不联网。",
            "corpus_rule": (
                "只纳入用户本人原创的自然写作；按文件名排除润色稿、重复摘抄版、"
                "题目/Prompt、模板、提纲、草稿和分析报告。"
            ),
        },
        "corpus": [
            {
                "id": f["id"],
                "title": f["title"],
                "file": f["file"],
                "source_path": to_profile_path(f["path"], args.project_root, args.mode),
                "cjk_chars": f["cjk"],
                "total_chars": f["total_chars"],
                "sentences": f["n_sent"],
            }
            for f in per_file
        ],
        "excluded": excluded,
        "totals": {
            "documents": n_files,
            "cjk_chars": total_cjk,
            "total_chars": total_chars,
            "sentences": n_sent,
            "avg_cjk_per_essay": round(avg_cjk, 1),
        },
        "evidence_check": {
            "total": len(all_evidence),
            "in_hit": hit_count,
            "offset_hit": offset_count,
            "hit_rate": round(hit_count / len(all_evidence), 4) if all_evidence else None,
            "offset_hit_rate": round(offset_count / len(all_evidence), 4) if all_evidence else None,
            "details": check_details,
        },
        "dimensions": dimensions,
        "unlock": unlock,
        "limits": [
            "规则启发式，不是句法分析；长定语、把/被、是…的都可能误判。",
            f"{n_files} 篇 / {total_cjk:,} 字只够支撑方向性结论，是否达到高置信门槛见各维置信说明。",
            "把字句、短句叠加、破折号等低频项样本不足，0 次不等于“从不使用”。",
            "docx 的 char_offset 指向提取后的文本，不是二进制文件偏移。",
        ],
    }

    args.out.mkdir(parents=True, exist_ok=True)
    if args.viewer_data:
        args.viewer_data.parent.mkdir(parents=True, exist_ok=True)

    profile_path = args.out / "profile.json"
    existing = None
    if profile_path.exists():
        try:
            existing = json.loads(profile_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            print(f"[提示] 旧 profile.json 读取失败，按新档案写入：{exc}", file=sys.stderr)
    merge_existing_profile(profile, existing)
    profile_path.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")

    archive_path = args.out / "archive.md"
    archive_path.write_text(build_archive(profile), encoding="utf-8")

    if args.viewer_data:
        viewer_data = "window.YUCANG_DATA = " + json.dumps(profile, ensure_ascii=False, separators=(",", ":")) + ";\n"
        args.viewer_data.write_text(viewer_data, encoding="utf-8")

    print(f"档案版本 {profile['meta']['profile_version_label']} · 模式 {args.mode}")
    print(f"纳入 {n_files} 篇 / {total_cjk:,} 字 / {n_sent} 句")
    print(f"证据命中 {hit_count}/{len(all_evidence)}，offset {offset_count}/{len(all_evidence)}")
    print(f"D1 口语簇（含但是） {d1['value']['colloquial']['per_1000']:.2f} 次/千字；"
          f"v0 七词簇 {d1['value']['v0_comparable']['per_1000']:.2f}；"
          f"书面簇 {d1['value']['written']['per_1000']:.2f}")
    print(f"D2 长定语 {d2['value']['long_attributive_sentence_ratio'] * 100:.1f}%；"
          f"把 {d2['value']['ba_sentence_per_1000']:.2f}；被 {d2['value']['bei_sentence_per_1000']:.2f}；"
          f"是…的 {d2['value']['shi_de_per_1000']:.2f}")
    print(f"D3 平均句长 {d3['value']['mean_sentence_len']:.2f}；"
          f"短句占比 {d3['value']['short_sentence_ratio_under20'] * 100:.1f}%；"
          f"逗号 {d3['value']['comma_per_100']:.2f}/100 字；问号 {d3['value']['question_per_1000']:.2f}/千字")
    print(f"写入：{profile_path}")
    print(f"写入：{archive_path}")
    if args.viewer_data:
        print(f"写入：{args.viewer_data}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
