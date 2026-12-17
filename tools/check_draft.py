# -*- coding: utf-8 -*-
"""
成稿漂移检查：把一篇 draft 与 profile.json 的三项 P0 对照。

只使用 Python 标准库，不联网。输出可读文本和 JSON。

用法：
    python tools/check_draft.py --draft draft.md --profile profile.json
    python tools/check_draft.py --draft draft.md --profile profile.json --json exports/drift.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
_env_root = os.environ.get("YUCANG_WORKSPACE")
if _env_root:
    PROJECT_ROOT = Path(_env_root).expanduser().resolve()
elif (TOOLS_DIR.parent / "workspace-template").is_dir():
    PROJECT_ROOT = TOOLS_DIR.parent
else:
    PROJECT_ROOT = Path.cwd().resolve()
sys.path.insert(0, str(TOOLS_DIR))

from build_profile import (  # noqa: E402
    COLLOQUIAL,
    FUNCTION_WORDS,
    WRITTEN,
    cjk_len,
    clean_text,
    count_words,
    is_long_attributive,
    read_text,
    split_sentences,
)

NORMAL_LIMIT = 15.0
MILD_LIMIT = 30.0


def split_paragraphs(raw: str) -> list[str]:
    """按空行切段；每段单独清洗，去掉标题与署名行。"""
    paragraphs: list[str] = []
    for block in re.split(r"\n\s*\n", raw):
        cleaned = clean_text(block).strip()
        if cleaned:
            paragraphs.append(cleaned)
    if not paragraphs:
        body = clean_text(raw).strip()
        if body:
            paragraphs = [body]
    return paragraphs


def cluster_count(text: str, words: list[str]) -> int:
    return sum(count_words(text, words).values())


def analyze_draft(raw: str, title: str, path: str) -> dict:
    paragraphs = split_paragraphs(raw)
    body = "\n".join(paragraphs)
    sentences = []
    for para_index, paragraph in enumerate(paragraphs, start=1):
        for sent_index, text in enumerate(split_sentences(paragraph), start=1):
            sentences.append({
                "text": text,
                "cjk": cjk_len(text),
                "para": para_index,
                "sent": sent_index,
                "commas": text.count("，"),
                "colloq": cluster_count(text, COLLOQUIAL),
                "written": cluster_count(text, WRITTEN),
                "long_attr": bool(is_long_attributive(text)),
            })

    n_sent = len(sentences)
    total_cjk = cjk_len(body)
    lengths = [item["cjk"] for item in sentences]
    fw_counts = count_words(body, FUNCTION_WORDS)
    colloq_count = sum(fw_counts[word] for word in COLLOQUIAL)
    written_count = sum(fw_counts[word] for word in WRITTEN)

    return {
        "title": title,
        "path": path,
        "raw": raw,
        "body": body,
        "paragraphs": paragraphs,
        "sentences": sentences,
        "n_sent": n_sent,
        "n_paragraphs": len(paragraphs),
        "cjk": total_cjk,
        "mean_sent_len": total_cjk / n_sent if n_sent else 0.0,
        "short_ratio": (sum(1 for length in lengths if length < 20) / n_sent) if n_sent else 0.0,
        "comma_per_100": (body.count("，") / total_cjk * 100) if total_cjk else 0.0,
        "long_attr_ratio": (sum(1 for item in sentences if item["long_attr"]) / n_sent) if n_sent else 0.0,
        "colloq_per_1000": (colloq_count / total_cjk * 1000) if total_cjk else 0.0,
        "written_per_1000": (written_count / total_cjk * 1000) if total_cjk else 0.0,
        "counts": {
            "colloquial": colloq_count,
            "written": written_count,
            "long_attr": sum(1 for item in sentences if item["long_attr"]),
            "commas": body.count("，"),
        },
    }


def load_profile(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    dims = {dim.get("key"): dim for dim in data.get("dimensions", [])}
    for key in ("D1_function_words", "D2_sentence_structure", "D3_sentence_rhythm"):
        if key not in dims:
            raise RuntimeError(f"profile.json 缺少维度：{key}")
    return data


def deviation(profile_value: float, draft_value: float) -> tuple[float | None, str, str, bool]:
    if abs(profile_value) < 1e-9:
        if abs(draft_value) < 1e-9:
            return 0.0, "正常", "持平", False
        return None, "明显偏离", "偏高", True
    pct = (draft_value - profile_value) / abs(profile_value) * 100
    absolute = abs(pct)
    if absolute <= NORMAL_LIMIT:
        verdict = "正常"
    elif absolute <= MILD_LIMIT:
        verdict = "轻度偏离"
    else:
        verdict = "明显偏离"
    direction = "偏高" if pct > 0 else "偏低" if pct < 0 else "持平"
    return pct, verdict, direction, verdict == "明显偏离"


def pick_sentence(sentences: list[dict], key, reverse: bool = True, predicate=None):
    pool = [item for item in sentences if (predicate is None or predicate(item))]
    if not pool:
        return None
    return sorted(pool, key=key, reverse=reverse)[0]


def location_of(sentence: dict | None) -> tuple[str, str]:
    if not sentence:
        return "全文", ""
    text = sentence["text"]
    quote = text if len(text) <= 60 else text[:60] + "…"
    return f"第 {sentence['para']} 段第 {sentence['sent']} 句", quote


def fmt(value: float, unit: str, decimals: int = 2) -> str:
    if unit == "%":
        return f"{value:.{decimals}f}%"
    return f"{value:.{decimals}f} {unit}"


def build_item(key, dimension, label, unit, profile_value, draft_value, decimals,
               sentence, explanation) -> dict:
    pct, verdict, direction, flagged = deviation(profile_value, draft_value)
    location, quote = location_of(sentence)
    return {
        "key": key,
        "dimension": dimension,
        "label": label,
        "unit": unit,
        "profile_value": round(profile_value, 4),
        "draft_value": round(draft_value, 4),
        "profile_display": fmt(profile_value, unit, decimals),
        "draft_display": fmt(draft_value, unit, decimals),
        "deviation_pct": None if pct is None else round(pct, 1),
        "direction": direction,
        "verdict": verdict,
        "flagged": flagged,
        "location": location,
        "location_quote": quote,
        "explanation": explanation,
    }


def compute_drift(profile: dict, draft: dict) -> dict:
    d1 = next(d for d in profile["dimensions"] if d["key"] == "D1_function_words")
    d2 = next(d for d in profile["dimensions"] if d["key"] == "D2_sentence_structure")
    d3 = next(d for d in profile["dimensions"] if d["key"] == "D3_sentence_rhythm")

    p_mean = float(d3["value"]["mean_sentence_len"])
    p_short = float(d3["value"]["short_sentence_ratio_under20"]) * 100
    p_comma = float(d3["value"]["comma_per_100"])
    p_colloq = float(d1["value"]["colloquial"]["per_1000"])
    p_written = float(d1["value"]["written"]["per_1000"])
    p_long = float(d2["value"]["long_attributive_sentence_ratio"]) * 100

    sentences = draft["sentences"]
    items = []

    longer = draft["mean_sent_len"] > p_mean
    mean_sentence = pick_sentence(sentences, key=lambda s: s["cjk"], reverse=longer)
    mean_pct, mean_verdict, mean_dir, _ = deviation(p_mean, draft["mean_sent_len"])
    if mean_verdict == "明显偏离":
        mean_note = f"这篇平均 {draft['mean_sent_len']:.1f} 字，你平时 {p_mean:.1f} 字，读起来像换了个人。"
    elif mean_verdict == "轻度偏离":
        mean_note = f"这篇平均 {draft['mean_sent_len']:.1f} 字，比档案的 {p_mean:.1f} 字略{'长' if longer else '短'}。"
    else:
        mean_note = f"这篇平均 {draft['mean_sent_len']:.1f} 字，和档案的 {p_mean:.1f} 字接近。"
    items.append(build_item(
        "mean_sentence_len", "句子节奏", "平均句长", "字/句",
        p_mean, draft["mean_sent_len"], 1, mean_sentence, mean_note,
    ))

    short_high = draft["short_ratio"] * 100 > p_short
    short_sentence = pick_sentence(
        sentences,
        key=lambda s: -s["cjk"] if short_high else s["cjk"],
        reverse=False,
        predicate=lambda s: s["cjk"] < 20,
    ) if short_high else pick_sentence(sentences, key=lambda s: s["cjk"])
    short_verdict = deviation(p_short, draft["short_ratio"] * 100)[1]
    if short_verdict == "正常":
        short_note = f"20 字以下短句占 {draft['short_ratio']*100:.1f}%，档案是 {p_short:.1f}%，节奏接近。"
    elif short_verdict == "轻度偏离":
        short_note = (
            f"20 字以下短句占 {draft['short_ratio']*100:.1f}%，档案是 {p_short:.1f}%，"
            f"短句略{'多' if short_high else '少'}。"
        )
    else:
        short_note = (
            f"20 字以下短句占 {draft['short_ratio']*100:.1f}%，档案是 {p_short:.1f}%，"
            f"短句明显{'更多' if short_high else '更少'}。"
        )
    items.append(build_item(
        "short_ratio", "句子节奏", "20 字以下短句占比", "%",
        p_short, draft["short_ratio"] * 100, 1, short_sentence, short_note,
    ))

    comma_high = draft["comma_per_100"] > p_comma
    comma_sentence = pick_sentence(
        sentences,
        key=lambda s: (s["commas"], s["cjk"]) if comma_high else (-s["cjk"]),
        reverse=comma_high,
    )
    comma_verdict = deviation(p_comma, draft["comma_per_100"])[1]
    if comma_verdict == "正常":
        comma_note = f"每 100 字 {draft['comma_per_100']:.2f} 个逗号，档案 {p_comma:.2f} 个，停顿习惯接近。"
    else:
        comma_note = (
            f"每 100 字 {draft['comma_per_100']:.2f} 个逗号，档案 {p_comma:.2f} 个，"
            f"{'句子更碎' if comma_high else '句子更整'}。"
        )
    items.append(build_item(
        "comma_per_100", "句子节奏", "逗号密度", "个/100 字",
        p_comma, draft["comma_per_100"], 2, comma_sentence, comma_note,
    ))

    colloq_high = draft["colloq_per_1000"] > p_colloq
    colloq_sentence = pick_sentence(
        sentences, key=lambda s: (s["colloq"], s["cjk"]),
        predicate=lambda s: s["colloq"] > 0,
    )
    colloq_verdict = deviation(p_colloq, draft["colloq_per_1000"])[1]
    if colloq_verdict == "正常":
        colloq_note = f"口语连接词 {draft['colloq_per_1000']:.2f} 次/千字，档案 {p_colloq:.2f}，口语味接近。"
    else:
        colloq_note = (
            f"口语连接词 {draft['colloq_per_1000']:.2f} 次/千字，档案 {p_colloq:.2f}，"
            f"{'口语味更重' if colloq_high else '口语味更淡'}。"
        )
    items.append(build_item(
        "colloq_per_1000", "虚词与功能词", "口语连接词簇", "次/千字",
        p_colloq, draft["colloq_per_1000"], 2, colloq_sentence, colloq_note,
    ))

    written_high = draft["written_per_1000"] > p_written
    written_sentence = pick_sentence(
        sentences, key=lambda s: (s["written"], s["cjk"]),
        predicate=lambda s: s["written"] > 0,
    )
    written_verdict = deviation(p_written, draft["written_per_1000"])[1]
    if p_written == 0 and draft["written_per_1000"] == 0:
        written_note = "档案与本篇都未观测到书面虚词簇，暂时一致。"
    elif p_written == 0:
        written_note = f"档案未观测到书面虚词，本篇出现 {draft['written_per_1000']:.2f} 次/千字，书面腔更重。"
    elif written_verdict == "正常":
        written_note = f"书面虚词 {draft['written_per_1000']:.2f} 次/千字，档案 {p_written:.2f}，书面腔接近。"
    else:
        written_note = (
            f"书面虚词 {draft['written_per_1000']:.2f} 次/千字，档案 {p_written:.2f}，"
            f"{'书面腔更重' if written_high else '书面腔更淡'}。"
        )
    items.append(build_item(
        "written_per_1000", "虚词与功能词", "书面虚词簇", "次/千字",
        p_written, draft["written_per_1000"], 2, written_sentence, written_note,
    ))

    long_high = draft["long_attr_ratio"] * 100 > p_long
    long_sentence = pick_sentence(
        sentences, key=lambda s: s["cjk"],
        predicate=lambda s: s["long_attr"],
    )
    long_verdict = deviation(p_long, draft["long_attr_ratio"] * 100)[1]
    if long_verdict == "正常":
        long_note = f"长定语句占 {draft['long_attr_ratio']*100:.1f}%，档案 {p_long:.1f}%，修饰密度接近。"
    elif long_verdict == "轻度偏离":
        long_note = (
            f"长定语句占 {draft['long_attr_ratio']*100:.1f}%，档案 {p_long:.1f}%，"
            f"修饰语略{'密' if long_high else '少'}。"
        )
    else:
        long_note = (
            f"长定语句占 {draft['long_attr_ratio']*100:.1f}%，档案 {p_long:.1f}%，"
            f"修饰语明显{'更密' if long_high else '更少'}。"
        )
    items.append(build_item(
        "long_attr_ratio", "句式结构", "长定语句占比", "%",
        p_long, draft["long_attr_ratio"] * 100, 1, long_sentence, long_note,
    ))

    normal = sum(1 for item in items if item["verdict"] == "正常")
    mild = sum(1 for item in items if item["verdict"] == "轻度偏离")
    major = sum(1 for item in items if item["verdict"] == "明显偏离")

    return {
        "schema": "yucang.drift.v1",
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "draft": {
            "path": draft["path"],
            "title": draft["title"],
            "cjk": draft["cjk"],
            "sentences": draft["n_sent"],
            "paragraphs": draft["n_paragraphs"],
        },
        "profile": {
            "version": profile.get("meta", {}).get("profile_version_label", "v1"),
            "mode": profile.get("meta", {}).get("mode", "personal"),
            "generated_at": profile.get("meta", {}).get("generated_at"),
        },
        "items": items,
        "summary": {
            "total": len(items),
            "normal": normal,
            "mild": mild,
            "major": major,
            "drift_count": mild + major,
            "flagged": major,
        },
    }


def format_report(report: dict) -> str:
    draft = report["draft"]
    profile = report["profile"]
    lines = [
        f"漂移检查 · {draft['title']}",
        f"档案：{profile['version']} / {profile['mode']} · 生成于 {profile['generated_at']}",
        f"本篇：{draft['cjk']} 字 · {draft['sentences']} 句 · {draft['paragraphs']} 段",
        "",
    ]
    for item in report["items"]:
        deviation_text = "档案为 0" if item["deviation_pct"] is None else f"{item['deviation_pct']:+.1f}%"
        mark = " · 偏了" if item["flagged"] else ""
        lines.append(
            f"[{item['dimension']}] {item['label']}："
            f"档案 {item['profile_display']} · 本篇 {item['draft_display']} · "
            f"{deviation_text} {item['direction']} · {item['verdict']}{mark}"
        )
        quote = f"「{item['location_quote']}」" if item["location_quote"] else ""
        lines.append(f"  定位：{item['location']}{quote}")
        lines.append(f"  {item['explanation']}")
        lines.append("")

    summary = report["summary"]
    lines.append(
        f"汇总：正常 {summary['normal']} · 轻度偏离 {summary['mild']} · "
        f"明显偏离 {summary['major']}（漂移 {summary['drift_count']} 项）"
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="对照 profile.json 检查成稿漂移")
    parser.add_argument("--draft", required=True, help="Markdown 或 txt 成稿")
    parser.add_argument("--profile", required=True, help="profile.json")
    parser.add_argument("--json", default=None, help="JSON 输出路径；默认 exports/drift-<文件名>.json")
    parser.add_argument("--quiet", action="store_true", help="只写 JSON，不打印报告")
    args = parser.parse_args()

    draft_path = Path(args.draft).expanduser().resolve()
    profile_path = Path(args.profile).expanduser().resolve()
    if not draft_path.is_file():
        print(f"找不到成稿：{draft_path}", file=sys.stderr)
        return 2
    if not profile_path.is_file():
        print(f"找不到档案：{profile_path}", file=sys.stderr)
        return 2

    raw = read_text(draft_path)
    title = draft_path.stem
    for line in raw.splitlines():
        match = re.match(r"^#{1,6}\s+(.+?)\s*$", line.strip())
        if match:
            title = match.group(1)
            break

    draft = analyze_draft(raw, title, str(draft_path))
    profile = load_profile(profile_path)
    report = compute_drift(profile, draft)

    json_path = (
        Path(args.json).expanduser().resolve()
        if args.json
        else PROJECT_ROOT / "exports" / f"drift-{draft_path.stem}.json"
    )
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    if not args.quiet:
        print(format_report(report))
        print(f"\nJSON：{json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
