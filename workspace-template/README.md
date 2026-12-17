# 工作区模板

这是一个本机工作区。所有文本、档案和确认状态都只在本机处理，不上传、不联网。

## 目录说明

| 目录 | 放什么 | 是否手改 |
|---|---|---|
| `samples/` | 原始文本：`.md`、`.txt`；环境已安装 `python-docx` 时可用 `.docx` | 可以放语料，不要改写原文 |
| `profile/` | `profile.json`、`archive.md`、`history/` 版本快照 | 构建 / 应用脚本生成，不要手改 |

`samples/` 与 `profile/` 都在 `.gitignore` 里，只留在本机，不会被提交。

## 放什么语料

只放**本人原创的自然写作**：

- 平时写的作文、随笔、评论、日记式长文。
- 同一作者、相近语体，建议每篇 800–1,000 字。
- 不要放润色稿、AI 生成稿、模板、提纲、题目、分析报告、他人文章。

构建脚本会按文件名自动排除已知的非自然写作，例如文件名含「模板 / 提纲 / 草稿 / 写作风格 / 写作技巧 / 技巧分析 / 深度分析 / README」的文件。

## 怎么跑

在项目根目录执行：

```bash
python tools/build_profile.py
```

默认读取本目录的 `samples/`，写入：

- `profile/profile.json`
- `profile/archive.md`
- `../viewer/data.js`

然后双击 `../viewer/index.html`，点右上角「个人档案」加载本工作区的数据。

如果语料在别的目录：

```bash
python tools/build_profile.py --input "<你的写作目录>" --out workspace-template/profile
```

先检查纳入 / 排除结果：

```bash
python tools/build_profile.py --input "<你的写作目录>" --dry-run
```

确认回写：

```bash
python tools/apply_confirm.py \
  --confirm confirm.json \
  --profile workspace-template/profile/profile.json \
  --viewer-data viewer/data.js
```

应用后版本会递增，旧版快照落在 `profile/history/`。再跑一次 `build_profile.py` 重算，人工判定不会被覆盖。

## 数据边界

- 不联网、不上传。
- 查看器的「像我 / 不像我」先写入当前模式的 `localStorage`，是待导出草稿。
- `profile.json` 里保留了原文证据句，请只在本机保存和分享。
- 对外演示请使用 `workspace-demo/` 与 `viewer/data-demo.js`，不要分享本目录的语料、档案或 `viewer/data.js`。
