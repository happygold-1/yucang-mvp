# 文风档案字段说明

本文档描述 `profile.json` 与 `confirm.json` 的字段。新增第 4–8 维时，先读“扩展维度”一节，保证字段兼容。

## 1. profile.json 顶层

| 字段 | 类型 | 说明 |
|---|---|---|
| `meta` | object | 档案元信息、版本、模式、时间、隐私说明 |
| `corpus` | array | 被纳入的语料清单 |
| `excluded` | array | 被排除的文件与原因 |
| `totals` | object | 总篇数、总字数、总句数 |
| `evidence_check` | object | 证据命中与 offset 校验结果 |
| `dimensions` | array | 三项（未来八项）特征 |
| `unlock` | object | 已解锁维度 / 8 与下一维提示 |
| `limits` | array | 本档案的已知限制 |

## 2. meta

| 字段 | 类型 | 说明 |
|---|---|---|
| `name` | string | 档案标题 |
| `version` | string | 引擎版本，例如 `0.1.0-mvp` |
| `profile_version` | integer | 档案内容版本，从 1 开始 |
| `profile_version_label` | string | `v1`、`v2`… |
| `mode` | string | `personal` 或 `demo` |
| `generated_at` | string | 本次构建时间，`YYYY-MM-DD HH:MM` |
| `created_at` | string | 首次建档时间 |
| `updated_at` | string | 最近一次应用修订时间；重算不覆盖 |
| `last_confirm_export_at` | string/null | 最近一次 confirm.json 的导出时间 |
| `last_confirm_applied_at` | string/null | 最近一次应用修订的时间 |
| `input_dirs` | array | 本次扫描目录；demo 模式为相对路径 |
| `rate_unit` | string | 频次单位，当前为“次/千汉字” |
| `char_offset_note` | string | offset 的口径说明 |
| `privacy` | string | 隐私声明 |
| `corpus_rule` | string | 语料纳入/排除规则 |

## 3. corpus[]

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | string | `S1`、`S2`… |
| `title` | string | 篇名（文件名去扩展名） |
| `file` | string | 文件名 |
| `source_path` | string | 原始路径；demo 模式为相对路径 |
| `cjk_chars` | integer | 汉字数 |
| `total_chars` | integer | 原始字符数 |
| `sentences` | integer | 句数 |

## 4. evidence_check

| 字段 | 类型 | 说明 |
|---|---|---|
| `total` | integer | 证据总数 |
| `in_hit` | integer | `text in raw` 命中数 |
| `offset_hit` | integer | `raw[offset:offset+len(text)] == text` 命中数 |
| `hit_rate` | number | 命中率 0–1 |
| `offset_hit_rate` | number | offset 命中率 0–1 |
| `details` | array | 每条证据的校验摘要 |

## 5. dimensions[]

每项维度都必须包含以下字段。

| 字段 | 类型 | 说明 |
|---|---|---|
| `key` | string | 稳定 id，例如 `D1_function_words` |
| `slot` | integer | 在 8 维路线图中的序号 1–8 |
| `name` | string | 中文维度名 |
| `short_name` | string | 卡片短名 |
| `unit` | string | 单位说明 |
| `claim` | string | 一句人话结论 |
| `primary` | object | 主指标：label/display/unit/raw/cv/level |
| `value` | object | 该维度的完整计算值 |
| `stability` | object | 主指标与各分项的 CV、区间、稳定度 |
| `secondary` | array | 卡片上的分项指标 |
| `confidence` | string | 高 / 中 / 低 |
| `confidence_rationale` | string | 置信理由 |
| `insufficient` | boolean | 样本是否不足 |
| `suggestion` | string/null | 样本不足时的“再写 N 篇” |
| `evidence` | array | 3–5 条原文证据 |
| `notes` | array | 口径说明 |
| `status` | string | `unconfirmed` / `confirmed` / `rejected` |
| `confirmed_at` | string/null | 用户确认或否决时间 |
| `user_note` | string | 用户备注 |
| `weight` | number | 权重；confirmed=1.0，rejected=0.25 |
| `confirmation_history` | array | 该维度最近的确认记录，最多 20 条 |

### primary

```json
{
  "label": "平均句长",
  "display": "36.5",
  "unit": "字/句",
  "raw": 36.52,
  "cv": 0.266,
  "level": "高"
}
```

### 稳定度口径

- `cv < 0.30`：高
- `0.30 <= cv <= 0.60`：中
- `cv > 0.60`：低
- 置信“高”还需要 ≥8 篇且 ≥6,000 字；“中”需要 ≥4 篇且 CV ≤0.60。

## 6. evidence[]

| 字段 | 类型 | 说明 |
|---|---|---|
| `text` | string | 原文精确子串 |
| `source_file` | string | 文件名 |
| `source_path` | string | 原始路径；demo 模式为相对路径 |
| `source_title` | string | 篇名 |
| `char_offset` | integer | 在原始文本中的字符下标 |
| `feature` | string | 命中的特征词/句式 |
| `context_before` | string | 命中句之前的上下文 |
| `context_after` | string | 命中句之后的上下文 |
| `context_truncated_before` | boolean | 前文是否被截断 |
| `context_truncated_after` | boolean | 后文是否被截断 |

## 7. unlock

| 字段 | 类型 | 说明 |
|---|---|---|
| `total` | integer | 总维度数，当前 8 |
| `unlocked` | integer | 已解锁维度数 |
| `progress_pct` | number | 解锁百分比 |
| `segments` | array | 8 个维度的状态、`more`、`status` |
| `next_unlock` | object/null | 下一维名称、还差几篇、原因 |

## 8. confirm.json

查看器“导出修订”下载的文件。

| 字段 | 类型 | 说明 |
|---|---|---|
| `schema` | string | 固定 `yucang.confirm.v1` |
| `exported_at` | string | 导出时间，ISO 8601 |
| `profile_mode` | string | 导出时页面模式：`personal` / `demo` |
| `profile_version` | string | 导出时档案版本，例如 `v1` |
| `profile_generated_at` | string | 导出时档案构建时间 |
| `confirmations` | array | 待应用的用户判定 |

### confirmations[]

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | string | 对应 `dimensions[].key` |
| `feature` | string | 维度中文名，便于人读 |
| `verdict` | string | `like` / `unlike` |
| `revised_at` | string | 用户最后一次改判/改备注的时间 |
| `user_note` | string | 用户备注，可为空 |

示例：

```json
{
  "schema": "yucang.confirm.v1",
  "exported_at": "2026-12-04T13:57:34.636Z",
  "profile_mode": "personal",
  "profile_version": "v1",
  "confirmations": [
    {
      "id": "D1_function_words",
      "feature": "虚词与功能词偏好",
      "verdict": "like",
      "revised_at": "2026-12-04T13:57:28.022Z",
      "user_note": "确实是我常用的口语连接方式"
    }
  ]
}
```

## 9. 版本与历史

- 新建档案：`profile_version=1`，label `v1`。
- 每次 `apply_confirm.py` 成功应用至少一条判定：版本 +1。
- 应用前把旧 `profile.json` 复制到 `profile/history/profile-v{旧版本}-{时间}.json`。
- 重算 `build_profile.py` 不增加版本，只更新计算值与证据；人工字段以现有 `profile.json` 为准。
- `meta.updated_at` 记录最近一次应用修订，不用重算时间覆盖。

## 10. 扩展维度

新增一个维度时，保持以下约定：

1. 分配稳定的 `key` 与 `slot`（1–8）。
2. 提供 `primary`、`value`、`stability`、`secondary`、`confidence`、`evidence`。
3. 证据至少 3 条，必须通过 `text in raw` 与 `char_offset` 双校验。
4. 人工字段默认 `status=unconfirmed`、`weight=1.0`。
5. 在 `build_profile.py` 的 `merge_existing_profile` 中保留人工字段。
6. 在 `archive.md` 与查看器里给出可读结论，不只给数字。
7. 低样本量时输出 `insufficient: true` 与“再写 N 篇”，不要硬给点估计。

## 11. segments.json（段落来源）

过程卡输入。顶层可以是数组，也可以是包含 `segments` 数组的对象。

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `index` | integer | 是 | 从 1 开始，必须逐段覆盖成稿全部段落 |
| `source` | string | 是 | `original` / `rewritten` / `ai` |
| `ai_draft` | string | 否 | 该段的 AI 起稿原文；`rewritten` 时用于自动核验 |
| `note` | string | 否 | 人工备注，可与自动核验说明合并 |

### 人工标注与自动核验

- `original`：学生本人原创，不核验。
- `ai`：明确为 AI 起稿，直接计为 AI。
- `rewritten`：学生声称在 AI 原稿上改写。脚本用标准库 `difflib.SequenceMatcher` 比较 `ai_draft` 与成稿段落（去掉空白后的字符级相似度）。
  - 差异 `= 1 - similarity`。
  - 差异 **≥ 25%**：保留 `rewritten`，卡片标注“已核验改写（字符差异 x%）”。
  - 差异 **< 25%**：自动降级为 `ai`，卡片写明“改动不足，按 AI 起稿计（字符差异 x%）”。
  - 缺 `ai_draft`：标为 `unverified`（未核验），统计中单独列出，**不计入改写**。
- 自动核验只回答“改了多少”，不判断改得好不好；最终仍由学生确认。

## 12. 过程卡索引

`exports/process-cards.json` 与 `viewer/process-cards.js` 由 `build_process_card.py` 维护。

| 字段 | 类型 | 说明 |
|---|---|---|
| `schema` | string | `yucang.process-cards.v1` / `yucang.process-cards.viewer.v1` |
| `cards` | array | 过程卡条目，按日期与文件名倒序 |
| `cards[].file` | string | HTML 文件名 |
| `cards[].href` | string | 相对查看器目录的链接 |
| `cards[].title` | string | 成稿标题 |
| `cards[].date` | string | 完成日期 `YYYY-MM-DD` |
| `cards[].mode` | string | 档案模式 |
| `cards[].cjk` | integer | 成稿汉字数 |
| `cards[].drift_count` | integer | 轻度 + 明显偏离项数 |
| `cards[].major_count` | integer | 明显偏离项数 |
| `cards[].normal_count` | integer | 正常项数 |
| `cards[].items_total` | integer | 漂移检查总项数（固定 6） |
