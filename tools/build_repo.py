#!/usr/bin/env python3
"""把本地文字资产打包成 viewer/repo-data.js，供离线仓库浏览页读取。

用法：
    python tools/build_repo.py            # 扫描本地真实工作区（不入库）
    python tools/build_repo.py --demo     # 用 workspace-demo 的虚构示例生成公开演示数据

只打包文本类资产；PDF / PNG 记录路径与大小，由浏览页给出原文件链接。
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "viewer" / "repo-data.js"
MAX_TEXT_CHARS = 240_000

TEXT_EXT = {".md", ".json", ".html", ".css", ".js", ".txt", ".py", ".csv", ".yml", ".yaml"}
BINARY_EXT = {".pdf", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".zip"}

SECTIONS = [
    ("samples", "workspace-template/samples", "本人原创语料，建档只从这里取字"),
    ("profile", "workspace-template/profile", "档案正文、profile.json 与历史版本"),
    ("diagnosis", "diagnosis", "每次训练的五项诊断与六问结果"),
    ("exports", "exports", "过程卡、漂移报告与导出的 PDF / PNG"),
    ("question-bank", "question-bank", "12 道训练题的题库文件"),
]
ROOT_FILES = ["README.md", "我的文字资产.md", "confirm.json"]

# 公开演示只打包虚构示例，不读取任何真实语料、档案或训练记录。
DEMO_SECTIONS = [
    ("samples", "workspace-demo/samples", "虚构示例短文，仅用于公开演示"),
    ("profile", "workspace-demo/profile", "示例档案与可读版（虚构）"),
    ("question-bank", "question-bank", "12 道训练题的题库文件"),
]
DEMO_ROOT_FILES = ["README.md"]
DEMO_PROFILE = "workspace-demo/profile/profile.json"


def count_files(node: dict) -> int:
    if node["type"] == "file":
        return 1
    return sum(count_files(child) for child in node["children"])


def make_file(path: Path, repo_path: str) -> dict:
    ext = path.suffix.lower()
    node = {
        "type": "file",
        "name": path.name,
        "path": repo_path,
        "ext": ext.lstrip(".") or "text",
        "size": path.stat().st_size,
        "href": "../" + repo_path.replace("\\", "/"),
    }
    if ext in BINARY_EXT:
        node["binary"] = True
        return node

    try:
        text = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        node["binary"] = True
        return node

    if len(text) > MAX_TEXT_CHARS:
        text = text[:MAX_TEXT_CHARS]
        node["truncated"] = True
    node["lines"] = text.count("\n") + 1
    node["content"] = text
    return node


def walk(directory: Path, repo_path: str, note: str) -> dict:
    children = []
    for entry in sorted(directory.iterdir(), key=lambda item: (item.is_file(), item.name)):
        if entry.name.startswith("."):
            continue
        child_path = f"{repo_path}/{entry.name}"
        if entry.is_dir():
            children.append(walk(entry, child_path, ""))
        elif entry.suffix.lower() in TEXT_EXT | BINARY_EXT:
            children.append(make_file(entry, child_path))
    return {
        "type": "dir",
        "name": directory.name,
        "path": repo_path,
        "note": note,
        "children": children,
    }


def load_profile(rel: str) -> dict:
    path = ROOT / rel
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def main() -> None:
    parser = argparse.ArgumentParser(description="打包 viewer/repo-data.js")
    parser.add_argument("--demo", action="store_true", help="使用 workspace-demo 的虚构示例数据")
    args = parser.parse_args()

    sections = DEMO_SECTIONS if args.demo else SECTIONS
    root_files = DEMO_ROOT_FILES if args.demo else ROOT_FILES
    profile_rel = DEMO_PROFILE if args.demo else "workspace-template/profile/profile.json"

    tree = []
    for name, rel, note in sections:
        directory = ROOT / rel
        if directory.is_dir():
            tree.append(walk(directory, name, note))
    for name in root_files:
        path = ROOT / name
        if path.is_file():
            tree.append(make_file(path, name))

    profile = load_profile(profile_rel)
    totals = profile.get("totals", {})
    meta = profile.get("meta", {})
    file_count = sum(count_files(node) for node in tree)

    payload = {
        "repo": {
            "name": "yucang-demo" if args.demo else "yucang",
            "owner": "demo" if args.demo else "you",
            "title": "示例文字资产（虚构）" if args.demo else "我的文字资产",
            "branch": "main",
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "documents": totals.get("documents", 0),
            "cjk_chars": totals.get("cjk_chars", 0),
            "sentences": totals.get("sentences", 0),
            "version": meta.get("profile_version_label", "v1"),
            "file_count": file_count,
            "note": (
                "只读示例仓库：语料与档案均为虚构示例，真实数据请在本机生成。"
                if args.demo
                else "只读本地仓库：语料、档案、诊断、导出与题库都在这里。"
            ),
        },
        "tree": tree,
    }

    text = json.dumps(payload, ensure_ascii=False, indent=2)
    text = text.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("window.YUCANG_REPO = " + text + ";\n", encoding="utf-8")
    print("wrote " + str(OUT.relative_to(ROOT)) + " · " + str(file_count) + " files · " + str(OUT.stat().st_size) + " bytes")


if __name__ == "__main__":
    main()
