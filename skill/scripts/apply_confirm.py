# -*- coding: utf-8 -*-
"""
把查看器导出的 confirm.json 合并进 profile.json。

规则：
- like / confirmed  -> status=confirmed, weight=1.0
- unlike / rejected -> status=rejected,  weight=0.25
- 写入 confirmed_at、user_note、confirmation_history
- profile_version 递增（v1 -> v2），旧版快照写入 profile/history/
- 同时重写 archive.md；可选更新 viewer/data.js

用法：
    python tools/apply_confirm.py --confirm confirm.json
    python tools/apply_confirm.py --confirm confirm.json --profile workspace-template/profile/profile.json
    python tools/apply_confirm.py --confirm confirm.json --viewer-data viewer/data.js
    python tools/apply_confirm.py --confirm confirm.json --dry-run
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_profile import build_archive  # noqa: E402

STATUS_MAP = {
    "like": "confirmed",
    "confirmed": "confirmed",
    "unlike": "rejected",
    "rejected": "rejected",
}

WEIGHTS = {
    "confirmed": 1.0,
    "rejected": 0.25,
    "unconfirmed": 1.0,
}


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def resolve_project_root() -> Path:
    env = os.environ.get("YUCANG_WORKSPACE")
    if env:
        return Path(env).expanduser().resolve()
    script_root = Path(__file__).resolve().parent.parent
    if (script_root / "workspace-template").is_dir():
        return script_root
    return Path.cwd().resolve()


def parse_args() -> argparse.Namespace:
    project_root = resolve_project_root()
    parser = argparse.ArgumentParser(description="把 confirm.json 合并进 profile.json")
    parser.add_argument("--confirm", default="confirm.json", help="查看器导出的 confirm.json")
    parser.add_argument(
        "--profile",
        default=str(project_root / "workspace-template" / "profile" / "profile.json"),
        help="目标 profile.json",
    )
    parser.add_argument(
        "--history-dir",
        default=None,
        help="历史快照目录；默认 profile.json 同级的 history/",
    )
    parser.add_argument(
        "--viewer-data",
        default=None,
        help="可选：同时写入查看器数据文件，例如 viewer/data.js",
    )
    parser.add_argument("--dry-run", action="store_true", help="只预览，不写文件")
    parser.add_argument("--force", action="store_true", help="允许 demo 确认应用到 personal 档案")
    args = parser.parse_args()

    args.confirm = Path(args.confirm).expanduser().resolve()
    args.profile = Path(args.profile).expanduser().resolve()
    args.history_dir = (
        Path(args.history_dir).expanduser().resolve()
        if args.history_dir
        else args.profile.parent / "history"
    )
    if args.viewer_data:
        args.viewer_data = Path(args.viewer_data).expanduser().resolve()
    args.project_root = project_root
    return args


def main() -> int:
    args = parse_args()

    if not args.confirm.exists():
        print(f"找不到 confirm.json：{args.confirm}", file=sys.stderr)
        return 1
    if not args.profile.exists():
        print(f"找不到 profile.json：{args.profile}", file=sys.stderr)
        return 1

    try:
        payload = read_json(args.confirm)
        profile = read_json(args.profile)
    except (json.JSONDecodeError, OSError) as exc:
        print(f"读取失败：{exc}", file=sys.stderr)
        return 1

    if isinstance(payload, list):
        confirmations = payload
        payload = {}
    else:
        confirmations = payload.get("confirmations", [])

    meta = profile.setdefault("meta", {})
    profile_mode = meta.get("mode", "personal")
    confirm_mode = payload.get("profile_mode")
    if confirm_mode and confirm_mode != profile_mode and not args.force:
        print(
            f"确认文件来源模式是 {confirm_mode}，目标档案模式是 {profile_mode}。"
            "为避免把示例确认误写进个人档案（或反向误写），已中止；确实需要请加 --force。",
            file=sys.stderr,
        )
        return 1

    dims = {
        dim.get("key"): dim
        for dim in profile.get("dimensions", [])
        if isinstance(dim, dict) and dim.get("key")
    }

    applied = []
    skipped = []
    for item in confirmations:
        if not isinstance(item, dict):
            skipped.append({"reason": "不是对象", "item": item})
            continue
        key = item.get("id") or item.get("dimension_id")
        if not key or key not in dims:
            skipped.append({"reason": "找不到对应特征", "id": key})
            continue
        verdict = str(item.get("verdict") or item.get("status") or "").lower()
        status = STATUS_MAP.get(verdict)
        if not status:
            skipped.append({"reason": f"未知判定 {verdict}", "id": key})
            continue

        revised_at = item.get("revised_at") or now_iso()
        note = str(item.get("user_note") or "").strip()[:500]
        dim = dims[key]
        dim["status"] = status
        dim["confirmed_at"] = revised_at
        dim["user_note"] = note
        dim["weight"] = WEIGHTS[status]
        history = dim.setdefault("confirmation_history", [])
        history.append({
            "status": status,
            "confirmed_at": revised_at,
            "user_note": note,
            "applied_at": now_iso(),
        })
        dim["confirmation_history"] = history[-20:]
        applied.append({
            "id": key,
            "name": dim.get("name", key),
            "status": status,
            "weight": WEIGHTS[status],
            "confirmed_at": revised_at,
            "user_note": note,
        })

    if not applied:
        print("confirm.json 里没有可应用的特征判定。")
        for item in skipped:
            print(f"  - 跳过：{item}")
        return 1

    old_version = int(meta.get("profile_version") or 1)
    new_version = old_version + 1
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    snapshot = args.history_dir / f"profile-v{old_version}-{stamp}.json"

    print(f"将应用 {len(applied)} 条判定：")
    for item in applied:
        print(
            f"  + {item['name']} -> {item['status']} "
            f"(weight {item['weight']}, {item['confirmed_at']})"
        )
    for item in skipped:
        print(f"  - 跳过：{item}")
    print(f"版本：v{old_version} -> v{new_version}")
    print(f"快照：{snapshot}")

    if args.dry_run:
        print("dry-run：未写文件。")
        return 0

    args.history_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(args.profile, snapshot)

    meta["profile_version"] = new_version
    meta["profile_version_label"] = f"v{new_version}"
    meta["updated_at"] = now_iso()
    meta["last_confirm_export_at"] = payload.get("exported_at")
    meta["last_confirm_applied_at"] = now_iso()

    args.profile.write_text(
        json.dumps(profile, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    archive_path = args.profile.parent / "archive.md"
    archive_path.write_text(build_archive(profile), encoding="utf-8")

    if args.viewer_data:
        args.viewer_data.parent.mkdir(parents=True, exist_ok=True)
        viewer_data = (
            "window.YUCANG_DATA = "
            + json.dumps(profile, ensure_ascii=False, separators=(",", ":"))
            + ";\n"
        )
        args.viewer_data.write_text(viewer_data, encoding="utf-8")
        print(f"写入：{args.viewer_data}")

    print(f"写入：{args.profile}")
    print(f"写入：{archive_path}")
    print(f"写入：{snapshot}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
