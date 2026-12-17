# -*- coding: utf-8 -*-
"""
生成自包含的写作过程卡（单文件 HTML，可直接打开和打印 A4）。

输入：
    --draft     成稿（Markdown 或 txt）
    --segments  段落来源 JSON：[{"index":1,"source":"original|rewritten|ai","note":"..."}]
    --profile   profile.json
    --question  题目与骨架来源自由文本

输出：
    exports/process-card-<日期>.html
    exports/process-cards.json（索引）
    viewer/process-cards.js（查看器数据）

只使用 Python 标准库，不联网。
"""

from __future__ import annotations

import argparse
import difflib
import html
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

from check_draft import analyze_draft, compute_drift, load_profile, read_text  # noqa: E402

ALLOWED_SOURCES = {
    "original": "原创",
    "rewritten": "改写",
    "ai": "AI 起稿",
}

DISPLAY_SOURCES = {
    "original": "原创",
    "rewritten": "改写",
    "ai": "AI 起稿",
    "unverified": "未核验",
}

SOURCE_CLASS = {
    "original": "is-original",
    "rewritten": "is-rewritten",
    "ai": "is-ai",
    "unverified": "is-unverified",
}

MIN_REWRITE_DIFF = 0.25

CSS = """
:root {
  --ink: #1b1b19;
  --ink-soft: #3e3d39;
  --muted: #77736b;
  --line: #d9d5cc;
  --line-strong: #b9b4a9;
  --accent: #b4472f;
  --accent-soft: #f0dfd8;
  --paper: #fbfaf7;
  --paper-2: #f7f5f0;
  --green: #3f6547;
  --green-soft: #e9efe7;
  --amber: #8a6425;
  --amber-soft: #f3ead7;
}
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body {
  margin: 0;
  background: #e8e6e0;
  color: var(--ink);
  font-family: "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif;
  font-size: 10pt;
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
}
.page {
  width: 210mm;
  min-height: 297mm;
  margin: 20px auto;
  padding: 13mm 15mm 12mm;
  background: var(--paper);
  box-shadow: 0 20px 60px rgba(27, 27, 25, 0.14);
}
.kicker {
  margin: 0 0 8px;
  font-size: 7pt;
  letter-spacing: 0.22em;
  color: var(--muted);
}
h1 {
  margin: 0;
  font-family: "Songti SC", "STSong", "Noto Serif CJK SC", "SimSun", serif;
  font-size: 22pt;
  font-weight: 600;
  line-height: 1.2;
  letter-spacing: -0.02em;
}
.meta {
  display: flex;
  flex-wrap: wrap;
  gap: 5px 14px;
  margin-top: 8px;
  padding-bottom: 9px;
  border-bottom: 2px solid var(--ink);
  font-size: 8pt;
  letter-spacing: 0.04em;
  color: var(--muted);
}
.section { margin-top: 13px; }
.section h2 {
  margin: 0 0 8px;
  padding-bottom: 6px;
  border-bottom: 1px solid var(--line);
  font-size: 8.5pt;
  font-weight: 600;
  letter-spacing: 0.16em;
  color: var(--muted);
}
.section p { margin: 0; }
.question {
  padding: 8px 11px;
  border-left: 3px solid var(--accent);
  background: var(--paper-2);
  font-size: 9pt;
  line-height: 1.7;
}
.stats {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 1px;
  border: 1px solid var(--line);
  background: var(--line);
}
.stat {
  padding: 7px 10px;
  background: var(--paper);
}
.stat strong {
  display: block;
  font-family: "Songti SC", "STSong", serif;
  font-size: 19pt;
  font-weight: 600;
  line-height: 1;
}
.stat span { display: block; margin-top: 3px; font-size: 8pt; color: var(--muted); }
.stat em { font-style: normal; font-size: 8pt; color: var(--muted); }
.stat.is-original strong { color: var(--green); }
.stat.is-rewritten strong { color: var(--accent); }
.stat.is-ai strong { color: var(--amber); }
.stat.is-unverified strong { color: var(--muted); }
.hint {
  margin-top: 7px !important;
  font-size: 8pt;
  color: var(--muted);
}
.paragraphs { display: grid; gap: 7px; }
.paragraph {
  padding: 7px 10px 8px 12px;
  border: 1px solid var(--line);
  border-left: 4px solid var(--line-strong);
  background: #fff;
}
.paragraph.is-original { border-left-color: var(--green); }
.paragraph.is-rewritten { border-left-color: var(--accent); }
.paragraph.is-ai { border-left-color: var(--amber); }
.paragraph.is-unverified { border-left-color: var(--muted); border-left-style: dashed; }
.paragraph-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 5px;
}
.paragraph-index {
  font-family: "Songti SC", "STSong", serif;
  font-size: 13pt;
  line-height: 1;
  color: var(--muted);
}
.badge {
  padding: 2px 7px;
  border-radius: 999px;
  font-size: 7.5pt;
  letter-spacing: 0.06em;
  border: 1px solid var(--line-strong);
  color: var(--muted);
}
.is-original .badge { border-color: var(--green); background: var(--green-soft); color: var(--green); }
.is-rewritten .badge { border-color: var(--accent); background: var(--accent-soft); color: var(--accent); }
.is-ai .badge { border-color: var(--amber); background: var(--amber-soft); color: var(--amber); }
.is-unverified .badge { border-color: var(--muted); background: var(--paper-2); color: var(--muted); }
.paragraph-note { font-size: 8pt; color: var(--muted); }
.paragraph p { margin: 0; font-size: 9.3pt; line-height: 1.7; }
.drift-summary {
  margin-bottom: 7px;
  font-size: 8.5pt;
  color: var(--ink-soft);
}
.drift-item {
  padding: 6px 10px;
  margin-bottom: 5px;
  border: 1px solid var(--line);
  border-left: 4px solid var(--line-strong);
  background: #fff;
}
.drift-item.is-mild { border-left-color: var(--amber); }
.drift-item.is-major { border-left-color: var(--accent); background: #fdf6f3; }
.drift-top {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px;
}
.drift-name { font-size: 9.5pt; font-weight: 600; }
.drift-verdict { font-size: 8pt; letter-spacing: 0.04em; color: var(--muted); }
.drift-item.is-major .drift-verdict { color: var(--accent); }
.drift-values {
  margin-top: 2px;
  font-size: 8pt;
  color: var(--muted);
}
.drift-values b { color: var(--ink); font-weight: 600; }
.drift-detail {
  margin-top: 3px !important;
  font-size: 7.8pt;
  color: var(--muted);
  line-height: 1.55;
}
.drift-detail .drift-loc { font-style: italic; margin-right: 6px; }
details.drift-normal {
  margin-top: 4px;
  border: 1px solid var(--line);
  background: var(--paper-2);
}
details.drift-normal summary {
  padding: 8px 12px;
  font-size: 8.5pt;
  color: var(--muted);
  cursor: pointer;
}
details.drift-normal .drift-item { margin: 0; border: 0; border-top: 1px solid var(--line); background: transparent; }
.profile-line { font-size: 8.5pt; color: var(--muted); }
.profile-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 1px;
  margin-top: 8px;
  border: 1px solid var(--line);
  background: var(--line);
}
.profile-grid div { padding: 8px 10px; background: var(--paper); }
.profile-grid span { display: block; font-size: 7.5pt; color: var(--muted); }
.profile-grid strong { display: block; margin-top: 3px; font-family: "Songti SC", "STSong", serif; font-size: 13pt; font-weight: 600; }
footer {
  margin-top: 22px;
  padding-top: 10px;
  border-top: 1px solid var(--line);
  font-size: 8pt;
  line-height: 1.7;
  color: var(--muted);
}
@media print {
  @page { size: A4; margin: 14mm; }
  body { background: #fff; }
  .page {
    width: auto;
    min-height: auto;
    margin: 0;
    padding: 0;
    box-shadow: none;
  }
  .section, .paragraph, .drift-item { break-inside: avoid; }
  .section { break-inside: auto; }
}
"""


def escape(value) -> str:
    return html.escape(str(value), quote=True)


def format_question(text: str) -> str:
    return escape(text).replace("\n", "<br>")


def load_segments(path: Path, count: int) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    raw_segments = data if isinstance(data, list) else data.get("segments", [])
    if not isinstance(raw_segments, list):
        raise RuntimeError("segments JSON 必须是数组，或包含 segments 数组的对象。")

    by_index = {}
    for item in raw_segments:
        try:
            index = int(item["index"])
        except (KeyError, TypeError, ValueError) as exc:
            raise RuntimeError(f"segments 里有无效的 index：{item!r}") from exc
        source = item.get("source")
        if source not in ALLOWED_SOURCES:
            raise RuntimeError(
                f"第 {index} 段 source={source!r} 不合法；只能是 original / rewritten / ai。"
            )
        if index in by_index:
            raise RuntimeError(f"segments 里第 {index} 段重复。")
        by_index[index] = {
            "index": index,
            "source": source,
            "note": str(item.get("note", "")).strip(),
            "ai_draft": str(item.get("ai_draft", "")).strip(),
        }

    missing = [i for i in range(1, count + 1) if i not in by_index]
    extra = sorted(i for i in by_index if i < 1 or i > count)
    if missing or extra:
        raise RuntimeError(
            f"segments 必须逐段覆盖 1–{count} 段；缺失 {missing or '无'}，越界 {extra or '无'}。"
        )
    return [by_index[i] for i in range(1, count + 1)]


def normalize_for_diff(text: str) -> str:
    return re.sub(r"\s+", "", text)


def verify_segments(segments: list[dict], paragraphs: list[str]) -> list[dict]:
    """按 ai_draft 与成稿段落的字符差异，核验 rewritten 是否成立。"""
    verified = []
    for segment, paragraph in zip(segments, paragraphs):
        source = segment["source"]
        ai_draft = segment["ai_draft"]
        note = segment["note"]
        diff_ratio = None
        auto_note = ""

        if source == "rewritten":
            if not ai_draft:
                source = "unverified"
                auto_note = "缺 AI 原稿，未核验"
            else:
                similarity = difflib.SequenceMatcher(
                    None,
                    normalize_for_diff(ai_draft),
                    normalize_for_diff(paragraph),
                    autojunk=False,
                ).ratio()
                diff_ratio = 1 - similarity
                if diff_ratio < MIN_REWRITE_DIFF:
                    source = "ai"
                    auto_note = f"改动不足，按 AI 起稿计（字符差异 {diff_ratio * 100:.1f}%）"
                else:
                    auto_note = f"已核验改写（字符差异 {diff_ratio * 100:.1f}%）"

        if desired := [part for part in (auto_note, note) if part]:
            note = "；".join(desired)

        verified.append({
            "index": segment["index"],
            "source": source,
            "note": note,
            "ai_draft": ai_draft,
            "diff_ratio": diff_ratio,
            "verified": source == "rewritten" and diff_ratio is not None,
        })
    return verified


def render_drift_item(item: dict, extra_class: str = "") -> str:
    if item["deviation_pct"] is None:
        deviation = "档案为 0"
    else:
        deviation = f"{item['deviation_pct']:+.1f}% {item['direction']}"
    marker = " · 偏了" if item["flagged"] else ""
    quote = ""
    if item["location_quote"]:
        quote = f"「{escape(item['location_quote'])}」"
    return f"""
      <div class="drift-item {extra_class}">
        <div class="drift-top">
          <span class="drift-name">{escape(item['dimension'])} · {escape(item['label'])}</span>
          <span class="drift-verdict">{escape(item['verdict'])}{marker}</span>
        </div>
        <div class="drift-values">档案 <b>{escape(item['profile_display'])}</b> → 本篇 <b>{escape(item['draft_display'])}</b> · {escape(deviation)}</div>
        <p class="drift-detail"><span class="drift-loc">定位：{escape(item['location'])}{quote}</span>{escape(item['explanation'])}</p>
      </div>"""


def render_card(draft: dict, report: dict, profile: dict, segments: list[dict], question: str, date: str) -> str:
    profile_meta = profile.get("meta", {})
    version = profile_meta.get("profile_version_label", "v1")
    mode = profile_meta.get("mode", "personal")

    stats = {key: 0 for key in DISPLAY_SOURCES}
    for segment in segments:
        stats[segment["source"]] += 1
    total = len(segments) or 1

    stats_html = "\n".join(
        f"""<div class="stat {SOURCE_CLASS[key]}">
          <strong>{stats[key]}</strong>
          <span>{label} · {stats[key] / total * 100:.0f}%</span>
          <em>{stats[key]} / {total} 段</em>
        </div>"""
        for key, label in DISPLAY_SOURCES.items()
    )

    paragraph_html = []
    for paragraph, segment in zip(draft["paragraphs"], segments):
        note = f'<span class="paragraph-note">{escape(segment["note"])}</span>' if segment["note"] else ""
        label = DISPLAY_SOURCES[segment["source"]]
        if segment["source"] == "rewritten" and segment.get("diff_ratio") is not None:
            label += f" · 差异 {segment['diff_ratio'] * 100:.1f}%"
        paragraph_html.append(f"""
      <article class="paragraph {SOURCE_CLASS[segment['source']]}">
        <div class="paragraph-head">
          <span class="paragraph-index">{segment['index']:02d}</span>
          <span class="badge">{label}</span>
          {note}
        </div>
        <p>{escape(paragraph)}</p>
      </article>""")

    drift_items = report["items"]
    abnormal = [item for item in drift_items if item["verdict"] != "正常"]
    normal = [item for item in drift_items if item["verdict"] == "正常"]
    abnormal_html = "\n".join(
        render_drift_item(item, "is-mild" if item["verdict"] == "轻度偏离" else "is-major")
        for item in abnormal
    )
    normal_html = "\n".join(render_drift_item(item) for item in normal)
    summary = report["summary"]

    d1 = next(d for d in profile["dimensions"] if d["key"] == "D1_function_words")
    d2 = next(d for d in profile["dimensions"] if d["key"] == "D2_sentence_structure")
    d3 = next(d for d in profile["dimensions"] if d["key"] == "D3_sentence_rhythm")

    page_title = f"过程卡 · {draft['title']}"
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>{escape(page_title)}</title>
<style>{CSS}</style>
</head>
<body>
<div class="page">
  <p class="kicker">WRITING PROCESS CARD / 写作过程卡</p>
  <h1>{escape(draft['title'])}</h1>
  <div class="meta">
    <span>完成日期 {escape(date)}</span>
    <span>档案 {escape(version)} / {escape(mode)}</span>
    <span>{draft['cjk']} 字 · {draft['n_sent']} 句 · {draft['n_paragraphs']} 段</span>
  </div>

  <section class="section">
    <h2>题目与骨架来源</h2>
    <div class="question">{format_question(question)}</div>
  </section>

  <section class="section">
    <h2>段落来源统计</h2>
    <div class="stats">{stats_html}</div>
    <p class="hint">改写 = 有 AI 原稿且字符差异 ≥ 25%；改动不足会自动降级为 AI 起稿；缺 AI 原稿标为“未核验”，不计入改写。</p>
  </section>

  <section class="section">
    <h2>逐段标注</h2>
    <div class="paragraphs">{''.join(paragraph_html)}</div>
  </section>

  <section class="section">
    <h2>漂移检查</h2>
    <p class="drift-summary">正常 {summary['normal']} · 轻度偏离 {summary['mild']} · 明显偏离 {summary['major']} · 漂移合计 {summary['drift_count']} 项</p>
    {abnormal_html}
    <details class="drift-normal">
      <summary>正常项（{len(normal)}）</summary>
      {normal_html}
    </details>
  </section>

  <section class="section">
    <h2>档案口径</h2>
    <p class="profile-line">档案版本 {escape(version)} · {escape(mode)} · 生成于 {escape(profile_meta.get('generated_at', '—'))}</p>
    <div class="profile-grid">
      <div><span>虚词 · 口语连接词簇</span><strong>{d1['value']['colloquial']['per_1000']:.2f} 次/千字</strong></div>
      <div><span>句式 · 长定语句占比</span><strong>{d2['value']['long_attributive_sentence_ratio'] * 100:.1f}%</strong></div>
      <div><span>节奏 · 平均句长</span><strong>{d3['value']['mean_sentence_len']:.1f} 字/句</strong></div>
    </div>
  </section>

  <footer>
    <p>本卡由用户本人语言档案生成，证据可回指原文。</p>
    <p>不设总分、不排名。生成于 {escape(datetime.now().strftime('%Y-%m-%d %H:%M'))} · 仅本机。</p>
  </footer>
</div>
</body>
</html>
"""


def load_index(path: Path) -> list[dict]:
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError):
        return []
    cards = data if isinstance(data, list) else data.get("cards", [])
    return [item for item in cards if isinstance(item, dict)]


def main() -> int:
    parser = argparse.ArgumentParser(description="生成写作过程卡（自包含 HTML，A4 可打印）")
    parser.add_argument("--draft", required=True, help="成稿 Markdown 或 txt")
    parser.add_argument("--segments", required=True, help="段落来源 JSON")
    parser.add_argument("--profile", required=True, help="profile.json")
    parser.add_argument("--question", required=True, help="题目与骨架来源自由文本")
    parser.add_argument("--date", default=datetime.now().strftime("%Y-%m-%d"), help="完成日期 YYYY-MM-DD")
    parser.add_argument("--slug", default="", help="过程卡标识，默认取成稿文件名")
    parser.add_argument("--diagnosis-slug", default="", help="关联的训练诊断 slug，可选")
    parser.add_argument("--out", default=None, help="输出 HTML；默认 exports/process-card-<日期>.html")
    parser.add_argument("--index", default=None, help="过程卡索引 JSON；默认 exports/process-cards.json")
    parser.add_argument("--viewer-data", default=None, help="查看器数据；默认 viewer/process-cards.js")
    parser.add_argument("--no-viewer", action="store_true", help="不写查看器数据，只输出 HTML 与索引")
    args = parser.parse_args()

    if not re.match(r"^\d{4}-\d{2}-\d{2}$", args.date):
        print("--date 必须是 YYYY-MM-DD。", file=sys.stderr)
        return 2

    draft_path = Path(args.draft).expanduser().resolve()
    segments_path = Path(args.segments).expanduser().resolve()
    profile_path = Path(args.profile).expanduser().resolve()
    for path, label in ((draft_path, "成稿"), (segments_path, "segments"), (profile_path, "档案")):
        if not path.is_file():
            print(f"找不到{label}：{path}", file=sys.stderr)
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
    segments = verify_segments(
        load_segments(segments_path, draft["n_paragraphs"]),
        draft["paragraphs"],
    )

    compact_date = args.date.replace("-", "")
    out_path = (
        Path(args.out).expanduser().resolve()
        if args.out
        else PROJECT_ROOT / "exports" / f"process-card-{compact_date}.html"
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)

    card_html = render_card(draft, report, profile, segments, args.question, args.date)
    out_path.write_text(card_html, encoding="utf-8")

    index_path = (
        Path(args.index).expanduser().resolve()
        if args.index
        else PROJECT_ROOT / "exports" / "process-cards.json"
    )
    viewer_data = (
        None
        if args.no_viewer
        else (
            Path(args.viewer_data).expanduser().resolve()
            if args.viewer_data
            else PROJECT_ROOT / "viewer" / "process-cards.js"
        )
    )
    viewer_dir = out_path.parent if viewer_data is None else viewer_data.parent
    if viewer_data is not None:
        viewer_dir.mkdir(parents=True, exist_ok=True)
    index_path.parent.mkdir(parents=True, exist_ok=True)

    href = os.path.relpath(out_path, viewer_dir).replace("\\", "/")
    entry = {
        "file": out_path.name,
        "href": href,
        "slug": args.slug or draft_path.stem,
        "diagnosis_slug": args.diagnosis_slug,
        "title": draft["title"],
        "date": args.date,
        "mode": profile.get("meta", {}).get("mode", "personal"),
        "cjk": draft["cjk"],
        "drift_count": report["summary"]["drift_count"],
        "major_count": report["summary"]["major"],
        "normal_count": report["summary"]["normal"],
        "items_total": report["summary"]["total"],
    }

    cards = [
        item for item in load_index(index_path)
        if item.get("file") != out_path.name and item.get("href")
    ]
    cards = [
        item for item in cards
        if (viewer_dir / item["href"]).resolve().is_file()
    ]
    cards.append(entry)
    cards.sort(key=lambda item: (item.get("date", ""), item.get("file", "")), reverse=True)

    index_path.write_text(
        json.dumps({
            "schema": "yucang.process-cards.v1",
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "cards": cards,
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    if viewer_data is not None:
        viewer_data.write_text(
            "window.YUCANG_PROCESS_CARDS = " + json.dumps({
                "schema": "yucang.process-cards.viewer.v1",
                "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "cards": cards,
            }, ensure_ascii=False, indent=2) + ";\n",
            encoding="utf-8",
        )

    print(f"过程卡：{out_path}")
    print(f"索  引：{index_path}")
    if viewer_data is not None:
        print(f"页面数据：{viewer_data}")
    source_counts = {key: 0 for key in DISPLAY_SOURCES}
    for segment in segments:
        source_counts[segment["source"]] += 1
    print(
        "来源核验：原创 {original} · 改写 {rewritten} · AI {ai} · 未核验 {unverified}".format(
            **source_counts
        )
    )
    print(
        f"漂移：正常 {report['summary']['normal']} · 轻度 {report['summary']['mild']} · "
        f"明显 {report['summary']['major']}（合计 {report['summary']['drift_count']} 项）"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
