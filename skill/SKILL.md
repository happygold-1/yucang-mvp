---
name: yucang-style-profile
description: Build a local Chinese writing-style profile from user essays with cited evidence, training diagnosis, and process cards. Use for style analysis or writing training, not ghostwriting.
---

# 文风档案

从用户本人原创的中文自然写作里提取稳定文风特征。每条特征挂原文证据句，用户可逐条确认或否决；确认结果可回写 `profile.json`，并保留版本快照。

## 安装后路径约定

- 本文件所在目录记为 `<SKILL_DIR>`。加载技能时会给出它的绝对路径，执行命令前先替换。
- 所有脚本在 `<SKILL_DIR>/scripts/`，题库在 `<SKILL_DIR>/assets/question-bank/questions.json`。
- 不要假设当前项目里一定有 `tools/`；安装后脚本只从技能目录取。
- 用户工作区记为 `<WORKSPACE>`：优先用用户在对话中指定的目录，否则用当前项目根目录。默认把语料放在 `<WORKSPACE>/samples/`，档案放在 `<WORKSPACE>/profile/`。
- 每条命令先 `cd <WORKSPACE>`。脚本也接受环境变量 `YUCANG_WORKSPACE` 作为根目录，未设置时按“当前目录 → 脚本所在仓库根”的顺序解析。

## 何时使用

- 用户要为自己的作文、随笔、评论建一份“文风档案”。
- 用户要重算虚词、句式、节奏三项 P0 特征。
- 用户要查看/导出/应用“像我 / 不像我”的确认修订。
- 用户要按弱项出题、写一篇短评 / 演讲稿 / 课程论文，并要一段可执行的点评。
- 用户要查看训练记录、五项诊断与六问通过趋势。
- 用户要写一篇成稿、检查是否“像自己”，或生成可打印的写作过程卡。
- 用户要做一份不暴露真实文本的对外演示档案。
- 用户要扩展第 4–8 维，先读 `references/asset-schema.md`。

## 前置条件

- Python 3.9+（实测 3.12），只用标准库。
- 不联网、不安装依赖。
- `.docx` 仅在环境已安装 `python-docx` 时可用；否则请用户另存为 `.txt` 或 `.md`，不要自动安装。
- 查看器是可选件：工作区里有 `viewer/index.html` 时才生成查看器数据；没有就加 `--no-viewer`，只产出档案、记录与过程卡。

## 核心流程

### 1. 建工作区

```powershell
cd <WORKSPACE>
mkdir samples
mkdir profile
```

把用户的自然写作放进 `samples\`。只放本人原创自然写作；不要放润色稿、AI 稿、模板、提纲、分析报告。

### 2. 建档或重算

```powershell
python "<SKILL_DIR>\scripts\build_profile.py" `
  --input samples `
  --out profile `
  --no-viewer `
  --mode personal `
  --title "我的文风档案"
```

产物：

- `profile\profile.json`
- `profile\archive.md`
- 若工作区有查看器，去掉 `--no-viewer` 并加 `--viewer-data viewer\data.js`，同步生成页面数据。

`--mode personal` 保留本机绝对路径；`--mode demo` 会把工作区内路径脱敏为相对路径。

### 3. 查看与确认（仅当工作区带 viewer/）

打开工作区的：

```text
viewer/index.html
```

默认是示例档案。右上角切换到“个人档案”后，才会加载个人数据。点击每条证据可展开上下文并高亮原句；“像我 / 不像我”先写入本机 `localStorage`，再点“导出修订”下载 `confirm.json`。

没有 viewer 时跳过这一步，直接读 `profile\archive.md` 或 `profile\profile.json`。

### 4. 应用修订

```powershell
python "<SKILL_DIR>\scripts\apply_confirm.py" `
  --confirm confirm.json `
  --profile profile\profile.json
```

规则：

- `like` → `status=confirmed`，权重 1.0。
- `unlike` → `status=rejected`，权重 0.25。
- 写入 `confirmed_at`、`user_note`、`confirmation_history`。
- `profile_version` 递增（v1 → v2）。
- 旧版快照写入 `<profile 目录>\history\profile-v{旧版本}-{时间}.json`。
- 同时重写 `archive.md`；如指定 `--viewer-data`，同步更新页面数据。

### 5. 重算并保留人工判定

```powershell
python "<SKILL_DIR>\scripts\build_profile.py" `
  --input samples `
  --out profile `
  --no-viewer `
  --mode personal
```

重算只更新计算值、证据和时间；`status`、`confirmed_at`、`user_note`、`weight` 以 `profile.json` 里的人工字段为准，不会被覆盖。

### 6. 示例档案（对外演示）

```powershell
python "<SKILL_DIR>\scripts\build_profile.py" `
  --input workspace-demo\samples `
  --out workspace-demo\profile `
  --viewer-data viewer\data-demo.js `
  --mode demo `
  --title "文风档案 · 示例档案"
```

（没有 viewer 时去掉 `--viewer-data`，改为 `--no-viewer`。）

示例语料必须虚构，不含真实姓名、校名、学号、单位、手机号。对外只分享演示目录与查看器静态文件；不要分享个人 `data.js`、`profile/`、`samples/`。

### 7. 出题与点评

训练闭环：**按弱项出题 → 用户写作 → 三段式点评 → 五项诊断 + 六问 → 落成记录 → 校验 → 页面查看**。

#### 7.1 出题

优先用户自带题目；没有自带题目时，从题库推荐一题。题库优先用 `<SKILL_DIR>/assets/question-bank/questions.json`；工作区自带 `question-bank/questions.json` 时以工作区为准。

先读工作区的 `diagnosis/*.json` 判断弱项：

1. 按 `date` 倒序取最近 5 条记录。
2. 统计 `dimensions[].verdict` 中 `不足` 与 `有反例` 的出现次数。
3. 统计 `six_questions[].status` 中 `不足` 与 `有反例` 的出现次数。
4. 取出现最多的一项作为当前弱项；并列时按 `counterexample > evidence > closure > claim > structure` 排序。

再从题库推荐：

1. 只看 `status=active`。
2. 筛出 `targets` 包含当前弱项的题。
3. 优先用户没练过的 `topic`，再按 `difficulty` 从低到高。
4. 只推荐 1 题，并说明推荐理由，例如：“你最近两次都在‘是否处理反例’上被判不足，Q04 的占座争议天然有两个合理立场，适合练让步与反驳。”

题库维护、每周补题与过期标记见 `assets/question-bank/README.md`（如工作区自带题库，则见其 README）。

#### 7.2 收稿后点评

固定三段式，**段落级为主**；用户要求时可展开到句子级；允许追问，但每次追问必须指回原句或具体段落/句。

1. **这句好在哪**：引原句（必须是原文精确子串），说明它为什么有效。
2. **哪里断了**：指到具体位置（第几段第几句），引原句，说明断在论点、论据、论证、反例还是结构。
3. **怎么补**：给两种改法。
   - 改法 A：补事实、补数据、限定范围。
   - 改法 B：调整结构、先让步再反驳、补边界条件。
   - 两种改法都要落到具体句子，不写“多举例子”这类空话。

#### 7.3 五项诊断与辩证六问

五项诊断固定为：

| key | 名称 | 判定 |
|---|---|---|
| `claim` | 论点是否明确 | `通过` / `不足` / `有反例` |
| `evidence` | 论据是否落到具体事实 | 同上 |
| `closure` | 论证是否闭合 | 同上 |
| `counterexample` | 是否处理反例 | 同上 |
| `structure` | 结构是否成立 | 同上 |

辩证六问固定为：

| key | 问题 |
|---|---|
| `stance` | 立场：能否用一句话说出中心判断？ |
| `scope` | 对象：是否说清对谁、在什么情境下成立？ |
| `proof` | 证据：关键论据是否落到可核验的具体事实？ |
| `opposition` | 反方：是否呈现对立面最强理由并回应？ |
| `boundary` | 边界：是否给出条件、例外或反例？ |
| `conclusion` | 结论：结论是否由论据推出、没有跳跃？ |

状态含义：

- `通过`：该问在文中被明确处理。
- `不足`：提到了，但没有展开、没有证据或没有回应。
- `有反例`：文中出现了与该问冲突的反例或例外，且未被处理。

**不设总分、不排名。** 五项与六问都只描述“哪里成立、哪里还缺”，不做加权总分。

#### 7.4 写诊断记录

每条训练写两个同名文件，放在工作区：

```text
diagnosis/YYYYMMDD-<slug>.json
diagnosis/YYYYMMDD-<slug>.md
```

JSON 至少包含：

```json
{
  "schema": "yucang.diagnosis.v1",
  "date": "2026-12-04",
  "slug": "canteen-price",
  "title": "记录标题",
  "question_id": "Q06",
  "question_title": "食堂涨价与成本透明",
  "mode": "短评",
  "word_count": 317,
  "source": "samples/示例文章.md",
  "dimensions": [
    {
      "key": "claim",
      "name": "论点是否明确",
      "verdict": "通过",
      "location": "末段第 1 句",
      "evidence": "原文中的精确子串",
      "comment": "为什么这样判"
    }
  ],
  "six_questions": [
    {
      "key": "stance",
      "question": "立场：能否用一句话说出中心判断？",
      "status": "通过",
      "evidence": "原文中的精确子串",
      "note": "判断理由"
    }
  ],
  "notes": "下一次优先练什么",
  "next_focus": ["counterexample", "closure"]
}
```

约束：

- `mode` 只用 `短评`、`演讲稿`、`课程论文`。
- `word_count` 按原文汉字数统计。
- `source` 写相对工作区的路径或绝对路径；脚本会按“工作区根 → diagnosis 目录 → 当前目录”依次解析。
- 每条 `dimensions[].evidence` 必须是 `source` 原文的精确连续子串；`six_questions[].evidence` 建议同样给出。
- `.md` 与 JSON 同名，写三段式点评、五项表格和六问表格，便于人读。

写完记录后运行校验（没有 viewer 时加 `--no-viewer`）：

```powershell
python "<SKILL_DIR>\scripts\check_diagnosis.py" `
  --diagnosis diagnosis `
  --no-viewer
```

要求命中率 100%；失败清单会指出文件名、字段和未命中的证据。有 viewer 时去掉 `--no-viewer` 并加 `--viewer-data viewer\diagnosis.js`，然后打开 `viewer/index.html#diagnosis`。

### 8. 成稿与过程卡

成稿必须按五步走，**禁止“一键全文生成”**：不得给一个题目就直接输出整篇，也不得由 AI 代替学生决定论点、分论点和每段核心句。

#### 第 1 步：选题

从题库选一题，或使用用户自带题目。先确认四件事：题目、文体（短评 / 演讲稿 / 课程论文）、目标字数、截止时间。

#### 第 2 步：对练定骨架

先问学生，不给现成答案：

1. 你的中心论点是什么？用一句话说。
2. 你准备用哪三个分论点支撑？
3. 每个分论点有什么材料：亲历、数据、案例，还是只能讲道理？
4. 你承认对方哪一点有道理？

把“谁定的、讨论了几轮、改了什么”记下来，后面写进过程卡的“题目与骨架来源”。

#### 第 3 步：逐段定核心句

每一段先由学生给出“这段要说什么”的一句话。AI 可以追问、指出前后重复或跳跃，但**不能替学生生成核心句**。核心句定不下来，就停在这一步，不进入表达生成。

#### 第 4 步：用档案生成表达

只调用已确认或高稳定度的维度：

- `status=confirmed` 的维度优先。
- `status=unconfirmed` 但 `primary.level=高` 的维度可用。
- `status=rejected` 或稳定度“低”的维度，不主动套用。

AI 只做句子层面的合并、拆分、润色；不得新增论点、事实、数据或案例。学生自己提供的内容才算“原创”；AI 起稿的段落必须由学生改过，才能标为 `rewritten`，否则必须标为 `ai`。

#### 第 5 步：逐段确认、跑漂移检查、导出过程卡

逐段向学生确认：这段是不是你要说的、有没有被 AI 加戏。然后跑：

```powershell
python "<SKILL_DIR>\scripts\check_draft.py" `
  --draft samples\draft.md `
  --profile profile\profile.json `
  --json exports\drift-draft.json
```

先处理“明显偏离”项；修订后复跑。确认段落来源后写 `segments.json`（每段一个对象，`source` 只能是 `original` / `rewritten` / `ai`；标 `rewritten` 时必须提供该段的 `ai_draft` 原文），再生成过程卡：

```powershell
python "<SKILL_DIR>\scripts\build_process_card.py" `
  --draft samples\draft.md `
  --segments samples\draft.segments.json `
  --profile profile\profile.json `
  --question "题目：……；骨架来源：学生本人在 N 轮对练中确定……" `
  --no-viewer
```

有 viewer 时去掉 `--no-viewer` 并加 `--viewer-data viewer\process-cards.js`。

产物：

- `exports\process-card-<日期>.html`：自包含单文件，可直接打开、打印 A4。
- `exports\process-cards.json`：过程卡索引。
- `viewer\process-cards.js`：仅在带 viewer 时生成。

过程卡包含题目与日期、骨架来源、段落来源统计、逐段来源标注、漂移清单（正常项可折叠）、档案版本与三项特征值，以及“本卡由用户本人语言档案生成，证据可回指原文”。

段落来源会自动核验：`rewritten` 与 `ai_draft` 的字符差异必须 ≥25%，否则降级为 `ai` 并注明“改动不足，按 AI 起稿计”；缺 `ai_draft` 的 `rewritten` 标为“未核验”，统计中单独列出，不计入改写。

## 输出位置

- `--out` 决定 `profile.json`、`archive.md`、`history/` 的位置。用户指定哪个目录，产物就落在哪里。
- `--viewer-data` 决定页面读取的数据文件。只有工作区带 `viewer/` 时才需要；否则用 `--no-viewer`。
- 查看器是纯静态的，数据通过 `<script>` 内嵌，不使用 `fetch`，可直接 `file://` 双击打开。

## 依赖与自检

- Python 3.9+，五个脚本只依赖标准库：`build_profile.py`、`apply_confirm.py`、`check_draft.py`、`check_diagnosis.py`、`build_process_card.py`。
- 不联网、不装第三方包；`python-docx` 是可选件，只影响 `.docx` 读取。
- 最小闭环（不需要 viewer）：

```powershell
cd <WORKSPACE>
python "<SKILL_DIR>\scripts\build_profile.py" --input samples --out profile --no-viewer
python "<SKILL_DIR>\scripts\check_diagnosis.py" --diagnosis diagnosis --no-viewer
python "<SKILL_DIR>\scripts\check_draft.py" --draft samples\draft.md --profile profile\profile.json --json exports\drift-draft.json
python "<SKILL_DIR>\scripts\build_process_card.py" --draft samples\draft.md --segments samples\draft.segments.json --profile profile\profile.json --question "题目：……" --no-viewer
```

## 安全与边界

- 原始语料、证据句、绝对路径、确认记录都只在本机。
- `confirm.json` 含用户判定与备注；不要提交到公开仓库。
- `diagnosis/` 含个人原文证据与点评，只在本机保存；对外演示使用虚构语料。
- `exports/process-card-*.html` 含成稿全文与段落来源，只在本机保存与打印；对外分享前先脱敏。
- 应用确认前会检查 `profile_mode` 与目标档案 `mode` 是否一致；demo 确认默认不能写入 personal 档案，需显式 `--force`。
- 证据必须通过 `text in raw` 与 `char_offset` 双校验；校验失败时构建脚本会中止，不输出不可回指档案。
- 不代写整篇、不替用户决定观点、不编造事实或数据；不修改用户原始文章，只读取扫描。

## 字段参考

见 `references/asset-schema.md`。
