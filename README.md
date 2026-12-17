# 语仓 · 文风档案 MVP

从本人原创的中文自然写作里提取**可回指**的文风档案：

**扫描语料 → 计算三项 P0 → 生成档案 → 离线查看 → 逐条确认 → 回写版本**

纯 Python 标准库 + 静态页面，不联网、不安装依赖。

> 本仓库只包含**代码、流程与虚构示例数据**。真实语料、真实档案、训练记录和确认记录全部在你的本机生成，不随仓库分发。

---

## 目录

```text
.
├─ tools/                        # 六个命令行脚本（Python 标准库）
│  ├─ build_profile.py           # 扫描、计算、证据抽取与校验、生成档案
│  ├─ apply_confirm.py           # 合并 confirm.json、降权、版本递增、历史快照
│  ├─ check_diagnosis.py         # 校验诊断证据，生成查看器诊断数据
│  ├─ check_draft.py             # 成稿漂移检查，输出 JSON 与文本
│  ├─ build_process_card.py      # 生成 A4 过程卡、索引与查看器数据
│  └─ build_repo.py              # 打包仓库浏览页数据（--demo 用虚构示例）
├─ skill/                        # Trae Skill 本体
│  ├─ SKILL.md                   # 触发条件与完整流程
│  ├─ INSTALL.md                 # 安装与卸载
│  ├─ scripts/                   # 与 tools/ 同一套脚本，供技能直接调用
│  ├─ assets/question-bank/      # 内置题库
│  └─ references/                # 字段与页面说明
├─ question-bank/                # 12 道校园训练题
├─ workspace-template/           # 个人工作区模板（语料与档案都在本机生成）
├─ workspace-demo/               # 虚构示例工作区（可公开）
│  ├─ samples/                   # 7 篇虚构短文
│  └─ profile/                   # 由示例语料生成的示例档案
├─ viewer/                       # 离线单页查看器
│  ├─ index.html  styles.css  app.js        # 档案首页（思想画像 + 肖像 + 三项特征）
│  ├─ repo.html  repo.css  repo.js          # 文字仓库浏览页
│  ├─ repo-data.js               # 仓库页数据（虚构示例，build_repo.py --demo 生成）
│  ├─ portrait-candidates.html   # 肖像候选页（虚构肖像）
│  ├─ assets/portrait-a/b/c.jpg  # 虚构肖像，非真实人物
│  ├─ data-demo.js               # 虚构示例数据（入库）
│  ├─ questions-demo.js          # 12 道示例题库
│  ├─ diagnosis.js               # 空数据占位，本地运行脚本后覆盖
│  └─ process-cards.js           # 空数据占位，本地运行脚本后覆盖
├─ .gitignore
├─ ROUNDS.md                     # 演示版迭代记录
└─ README.md
```

`workspace-template/`、`diagnosis/`、`exports/`、`viewer/data.js` 都是本地生成物，已在 `.gitignore` 中排除。

---

## 快速开始

### 1. 放语料

把你**本人原创**的自然写作放进：

```text
workspace-template/samples/
```

支持 `.md`、`.txt`；环境已安装 `python-docx` 时也支持 `.docx`（未安装会提示另存为 txt，不会自动安装）。

只放原创自然写作：不要放润色稿、AI 生成稿、模板、提纲、题目、分析报告或他人文章。

### 2. 建档或重算

```bash
python tools/build_profile.py
```

默认行为：

- 输入：`workspace-template/samples/`
- 输出：`workspace-template/profile/profile.json`、`workspace-template/profile/archive.md`
- 查看器数据：`viewer/data.js`

也可以直接扫描任意语料目录（`--input` 可重复）：

```bash
python tools/build_profile.py --input "<你的语料目录>" --mode personal
```

先看会纳入 / 排除哪些文件，不写产物：

```bash
python tools/build_profile.py --input "<你的语料目录>" --dry-run
```

### 3. 打开查看器

直接双击 `viewer/index.html`，或在本机起一个静态服务器。

- 仓库不带 `viewer/data.js`：页面加载不到它时会自动回退到虚构示例 `viewer/data-demo.js`，公开环境下也能正常渲染。
- 在本机运行 `build_profile.py` 生成 `viewer/data.js` 后，点右上角「个人档案」即可查看自己的档案。
- 无需服务器，支持 `file://` 离线打开；数据由构建脚本内嵌到 `data*.js`，页面不发起 `fetch`，不会遇到本地跨域问题。

---

## 展示页

仓库里的静态页面都在 `viewer/`，只依赖虚构示例数据：

| 页面 | 内容 | 数据来源 |
|---|---|---|
| `viewer/index.html` | 档案首页：思想画像、虚构肖像、三项 P0 特征、同题两稿、训练诊断、题库、网页内临时建档 | `data-demo.js`（缺失 `data.js` 时自动回退） |
| `viewer/repo.html` | 文字仓库浏览页：文件树与只读预览 | `repo-data.js`（`build_repo.py --demo` 生成） |
| `viewer/portrait-candidates.html` | 三张虚构肖像候选与说明 | `assets/portrait-a/b/c.jpg` |

- 三张肖像均为虚构插画，不对应真实人物；页面文案保留「虚构肖像」说明。
- 首页默认展示示例档案；个人档案需要你在本地用 `tools/build_profile.py` 生成 `viewer/data.js` 后才会出现，该文件不入库。
- 重新生成仓库页的虚构数据：

```bash
python tools/build_repo.py --demo
```

不带 `--demo` 时会扫描本机真实工作区（`workspace-template/`、`diagnosis/`、`exports/`），产物只在本机使用，不要提交。

### 4. 确认回写

在查看器里点「像我 / 不像我」，可补充备注；点「导出修订」下载 `confirm.json`。然后：

```bash
python tools/apply_confirm.py \
  --confirm confirm.json \
  --profile workspace-template/profile/profile.json \
  --viewer-data viewer/data.js
```

再重算一次，确认人工判定不被覆盖：

```bash
python tools/build_profile.py --input workspace-template/samples --mode personal
```

---

## 示例档案与公开演示

`workspace-demo/samples/` 的 7 篇短文全部为虚构示例，主题是校园里常见的小事：快递站排队、夜跑占道、社团招新、共享单车停放、教室空调、群聊投票、自习室插座。不含真实姓名、校名、学号、单位或手机号。

重新生成示例档案：

```bash
python tools/build_profile.py \
  --input workspace-demo/samples \
  --out workspace-demo/profile \
  --viewer-data viewer/data-demo.js \
  --mode demo \
  --title "文风档案 · 示例档案"
```

`--mode demo` 会把项目内路径写成相对路径，避免示例产物带出本机用户名或绝对目录。

查看器里「训练诊断」「最近成稿」两项默认是空状态：它们是本地训练的产物，仓库不附带任何真实记录。用 `check_diagnosis.py`、`build_process_card.py` 在本地生成后，数据会写入 `viewer/diagnosis.js` 与 `viewer/process-cards.js`，并覆盖仓库里的空占位文件——**提交前请确认这些文件里没有你的真实内容**。

---

## 训练闭环

### 题库

`question-bank/questions.json` 收录 12 道原创校园题，覆盖 AI 代写、短视频、考研就业、图书馆占座、人脸识别、食堂涨价、宿舍边界、水课、社交媒体人设、志愿时长、分期消费、网络站队。

每题包含 `id`、`topic`、`background`、三个 `angles`、`pitfalls`、`genres`、`difficulty`、`source`、`date`、`status` 与 `targets`。补题、过期与按弱项推荐的规则见 `question-bank/README.md`。

### 点评与记录

点评固定三段式：这句好在哪（引原句）、哪里断了（指到具体位置）、怎么补（给两种改法）。段落级为主，句子级可展开，追问必须回指原文。

诊断五项：论点是否明确、论据是否落到具体事实、论证是否闭合、是否处理反例、结构是否成立。另加辩证六问：立场、对象、证据、反方、边界、结论。**不设总分、不排名。**

每条训练写入 `diagnosis/YYYYMMDD-<slug>.json` 与同名 `.md`，`evidence` 必须是原文精确子串。

校验并生成查看器数据：

```bash
python tools/check_diagnosis.py --diagnosis diagnosis --viewer-data viewer/diagnosis.js
```

---

## 成稿与过程卡

成稿按五步走：选题 → 对练定骨架 → 逐段定核心句 → 用档案生成表达 → 逐段确认、跑漂移检查、导出过程卡。**禁止一键全文生成**；AI 起稿的段落必须由本人改过才算改写，过程卡会用 `ai_draft` 做字符级核验。

漂移检查对照档案六项：平均句长、20 字以下短句占比、逗号密度、口语连接词、书面虚词、长定语比例。相对偏差 ≤15% 为正常，15–30% 为轻度偏离，>30% 为明显偏离。

```bash
python tools/check_draft.py \
  --draft "<你的成稿>.md" \
  --profile workspace-template/profile/profile.json \
  --json exports/drift-<slug>.json
```

```bash
python tools/build_process_card.py \
  --draft "<你的成稿>.md" \
  --segments "<你的成稿>.segments.json" \
  --profile workspace-template/profile/profile.json \
  --question "题目……；骨架来源……"
```

产物：`exports/process-card-<日期>.html`（自包含、可直接打印 A4）、`exports/process-cards.json`、`viewer/process-cards.js`。

段落来源核验：`rewritten` 必须提供 `ai_draft`，脚本用 `difflib` 计算字符级差异；差异 ≥ 25% 才保留「改写」，不足则自动降级为「AI 起稿」，缺 `ai_draft` 标为「未核验」。

---

## 作为 Trae 技能安装

技能本体在 `skill/`：`SKILL.md` 定义触发与流程，`scripts/` 打包五个 Python 工具，`assets/question-bank/` 内置题库，`references/` 存字段说明。

- 安装、触发与数据落点：[skill/INSTALL.md](skill/INSTALL.md)
- 技能定义与完整流程：[skill/SKILL.md](skill/SKILL.md)

用户级安装目录（以 Trae CN 为例）：`~/.trae-cn/skills/yucang-style-profile/`。安装后重启 Trae 即可用自然语言触发。

---

## 算法口径

### 共同约定

- 只统计汉字（U+4E00–U+9FFF）；频次分母统一为汉字数。
- 按 `。！？` 与换行分句；分号不单独切句。
- 每条证据必须是原文连续子串；程序重新读取原文，校验 `text in raw` 与 `raw[offset:offset+len(text)] == text`，任一失败即中止。
- `char_offset` 是 Python 字符串下标，指向读取后的原始文本。

### D1 虚词与功能词偏好

- 口语连接词簇：`但是、就是、这样、还是、也是、那么、只是、反而`
- 书面虚词簇：`其实、然而、因此、当然、毕竟、倒也、或许、大概`
- 最长匹配、不重叠计数；输出每千字频次、两个簇的占比、跨篇 CV。

### D2 句式结构偏好

- **长定语**：句中某个「的」之前、同一小句内有 ≥6 个汉字修饰语，且「的」后接名词性汉字。按句计比例。
- **把字句**：「把 + 名词性成分」计句。
- **被字句**：「被 + 动词性成分」计句。
- **「是……的」**：正则 `是[^。！？；\n]{1,18}的(?=[。！？；，\n]|$)`。
- **短句叠加**：相邻两句汉字数均 ≤10，计为一对。

### D3 句子节奏

- 句长按汉字数计，不含标点；句长均值、标准差、20 字以下短句占比。
- 逗号密度：逗号数 / 汉字数 ×100；问号、破折号按次/千汉字。

### 稳定度与置信

- CV < 0.30：高；0.30–0.60：中；> 0.60：低。
- 置信「高」需同时满足：CV < 0.30、≥8 篇、≥6,000 字。
- 置信「中」需：CV ≤ 0.60、≥4 篇。
- 少于 3 篇或少于 1,000 字时，维度标 `insufficient`，查看器不硬给点估计。

---

## 隐私与边界

- 不联网、不上传、不安装依赖；没有后端、没有账号、没有云同步。
- 仓库自带的查看器数据是虚构示例；你的语料、证据句、绝对路径、确认记录都只在本机。
- `viewer/data.js`、`workspace-template/profile/`、`diagnosis/`、`exports/`、`confirm.json` 已被 `.gitignore` 排除。
- 技能只读取原文，不修改用户文章；不把真实语料混进示例档案。
- 网页内的「临时档案」只在当前浏览器内存中，刷新即丢失；待导出的确认状态存在 `localStorage`。

### 已知限制

- **规则启发式，不是句法分析**：长定语、把/被、「是……的」都可能误判，标签不是语言学定论。
- **样本量要求**：低于 8 篇 / 6,000 字只能给方向性结论。
- **低频项无区分度**：把字句、短句叠加、破折号等 0 次只表示样本中未观测到。
- **权重是固定值**：rejected 统一降为 0.25，不按统计显著性动态计算；原始测量值保留以便追溯。
- **排除规则基于文件名**：文件名不含关键词的润色稿需要手动移出。

---

## License

代码与流程可自由参考；仓库内示例文本为虚构内容，不涉及任何真实个人。
