# 示例工作区

这是对外演示用的虚构样例。7 篇短写作全部为本项目自写，不含真实姓名、校名、学号、单位、手机号或可识别的个人经历。

## 目录

```text
workspace-demo/
├─ samples/                  # 7 篇虚构短写作
└─ profile/                  # profile.json + archive.md
```

## 示例主题

- 快递站排队
- 夜跑占道
- 社团招新
- 共享单车停放
- 教室空调
- 群聊投票
- 自习室插座

## 生成示例档案

在项目根目录执行：

```bash
python tools/build_profile.py \
  --input workspace-demo/samples \
  --out workspace-demo/profile \
  --viewer-data viewer/data-demo.js \
  --mode demo \
  --title "文风档案 · 示例档案"
```

`--mode demo` 会把项目内路径写成相对路径，避免公开示例带出本机用户名或绝对目录。

查看器默认打开示例档案：

```text
viewer/index.html
```

点击右上角「个人档案」才会加载 `viewer/data.js`；如果只是公开演示，不要分享这个个人数据文件。

## 对外分享边界

可以分享：

- `viewer/index.html`
- `viewer/styles.css`
- `viewer/app.js`
- `viewer/data-demo.js`
- `viewer/questions-demo.js`
- `workspace-demo/` 下的虚构样例与示例档案

不要分享：

- `viewer/data.js`
- `viewer/diagnosis.js`（本地训练后会被真实记录覆盖）
- `viewer/process-cards.js`（本地成稿后会被真实记录覆盖）
- `workspace-template/samples/` 与 `workspace-template/profile/`
- 任何真实语料、真实训练记录或 `confirm.json`
