# -*- coding: utf-8 -*-
"""
校验训练诊断记录：每条 evidence 是否为原文精确子串。

只使用 Python 标准库，不联网。默认读取项目根目录下的 diagnosis/*.json，
校验通过后生成 viewer/diagnosis.js，供离线查看器直接内嵌使用。

用法：
    python tools/check_diagnosis.py
    python tools/check_diagnosis.py --diagnosis diagnosis --viewer-data viewer/diagnosis.js
    python tools/check_diagnosis.py --no-viewer
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

_env_root = os.environ.get("YUCANG_WORKSPACE")
if _env_root:
    PROJECT_ROOT = Path(_env_root).expanduser().resolve()
else:
    _script_root = Path(__file__).resolve().parent.parent
    PROJECT_ROOT = (
        _script_root if (_script_root / "workspace-template").is_dir()
        else Path.cwd().resolve()
    )
CJK_RE = re.compile(r"[\u4e00-\u9fff]")

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from build_profile import read_text
except Exception:  # pragma: no cover - 只在脚本被单独拷走时触发
    def read_text(path: Path) -> str:
        try:
            return path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            return path.read_text(encoding="gb18030")


def resolve_source(value: str, diagnosis_dir: Path) -> Path | None:
    """source 相对项目根目录；也兼容相对 diagnosis 目录或绝对路径。"""
    path = Path(value)
    candidates = [path] if path.is_absolute() else [
        PROJECT_ROOT / path,
        diagnosis_dir / path,
        Path.cwd() / path,
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def evidence_items(record: dict):
    """产出 (字段标签, 证据文本)。"""
    for index, dimension in enumerate(record.get("dimensions") or []):
        key = dimension.get("key") or dimension.get("name") or str(index)
        value = dimension.get("evidence")
        if isinstance(value, list):
            for sub_index, item in enumerate(value):
                yield f"dimensions[{index}].{key}[{sub_index}]", item
        else:
            yield f"dimensions[{index}].{key}", value

    for index, question in enumerate(record.get("six_questions") or []):
        key = question.get("key") or str(index)
        value = question.get("evidence")
        if value is None or value == "":
            continue
        if isinstance(value, list):
            for sub_index, item in enumerate(value):
                yield f"six_questions[{index}].{key}[{sub_index}]", item
        else:
            yield f"six_questions[{index}].{key}", value


def snippet(text: str, limit: int = 42) -> str:
    flat = str(text).replace("\n", " ")
    return flat if len(flat) <= limit else flat[:limit] + "…"


def viewer_record(record: dict, check: dict) -> dict:
    """去掉原始路径，只保留查看器需要的字段。"""
    source = record.get("source")
    out = {
        key: record.get(key)
        for key in (
            "schema", "date", "slug", "title", "question_id", "question_title",
            "mode", "word_count", "dimensions", "six_questions", "notes",
            "next_focus",
        )
    }
    out["source_name"] = Path(source).name if source else ""
    out["evidence_check"] = check
    return out


def check_file(path: Path, diagnosis_dir: Path) -> tuple[dict | None, list[str], dict]:
    try:
        record = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        return None, [f"{path.name}: 无法解析 JSON：{exc}"], {"total": 0, "hit": 0}

    failures: list[str] = []
    items = list(evidence_items(record))
    total = len(items)
    hit = 0

    source_value = record.get("source")
    source_path = resolve_source(source_value, diagnosis_dir) if source_value else None
    text = ""
    if source_path is None:
        failures.append(f"{path.name}: 找不到原文 source={source_value!r}")
    else:
        try:
            text = read_text(source_path)
        except Exception as exc:
            failures.append(f"{path.name}: 读取原文失败：{exc}")

    for label, evidence in items:
        if not isinstance(evidence, str) or not evidence:
            failures.append(f"[MISS] {path.name} · {label} · 证据为空")
            continue
        if text and evidence in text:
            hit += 1
        else:
            reason = "原文中未找到" if text else "原文不可用"
            failures.append(f"[MISS] {path.name} · {label} · {reason} · “{snippet(evidence)}”")

    rate = (hit / total * 100) if total else 0.0
    print(f"[{'OK' if hit == total and text else 'FAIL'}] {path.name}: {hit}/{total} ({rate:.1f}%)")

    if text:
        counted = len(CJK_RE.findall(text))
        declared = record.get("word_count")
        if isinstance(declared, int) and declared != counted:
            print(f"[WARN] {path.name}: word_count={declared}，原文汉字数={counted}")

    check = {"total": total, "hit": hit, "rate": round(rate, 1)}
    return record, failures, check


def main() -> int:
    parser = argparse.ArgumentParser(description="校验 diagnosis/*.json 的证据是否精确回指原文")
    parser.add_argument("--diagnosis", default="diagnosis", help="诊断记录目录，默认 diagnosis")
    parser.add_argument("--viewer-data", default="viewer/diagnosis.js", help="生成的查看器数据文件")
    parser.add_argument("--no-viewer", action="store_true", help="只校验，不生成查看器数据")
    args = parser.parse_args()

    diagnosis_dir = Path(args.diagnosis)
    if not diagnosis_dir.is_absolute():
        diagnosis_dir = PROJECT_ROOT / diagnosis_dir
    if not diagnosis_dir.is_dir():
        print(f"未找到诊断目录：{diagnosis_dir}")
        return 2

    files = sorted(diagnosis_dir.glob("*.json"))
    if not files:
        print(f"诊断目录下没有 JSON：{diagnosis_dir}")
        return 2

    viewer_records = []
    all_failures = []
    total_all = 0
    hit_all = 0

    for path in files:
        record, failures, check = check_file(path, diagnosis_dir)
        total_all += check["total"]
        hit_all += check["hit"]
        all_failures.extend(failures)
        if record is not None:
            viewer_records.append(viewer_record(record, check))

    rate_all = (hit_all / total_all * 100) if total_all else 0.0
    print("-" * 60)
    print(f"汇总：{hit_all}/{total_all} ({rate_all:.1f}%) · 失败 {len(all_failures)} 条")
    for failure in all_failures:
        print(failure)

    if not args.no_viewer:
        viewer_records.sort(key=lambda item: (item.get("date") or "", item.get("slug") or ""), reverse=True)
        payload = {
            "schema": "yucang.diagnosis.viewer.v1",
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "records": viewer_records,
        }
        viewer_path = Path(args.viewer_data)
        if not viewer_path.is_absolute():
            viewer_path = PROJECT_ROOT / viewer_path
        viewer_path.parent.mkdir(parents=True, exist_ok=True)
        viewer_path.write_text(
            "window.YUCANG_DIAGNOSES = "
            + json.dumps(payload, ensure_ascii=False, indent=2)
            + ";\n",
            encoding="utf-8",
        )
        print(f"查看器数据：{viewer_path}")

    return 0 if hit_all == total_all and not all_failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
