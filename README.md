# 个人复盘助手

这是一个基于飞书多维表格和可替换 AI API 的工作汇报工具。它可以记录日报、整理日报，并自动生成周报/月报，再通过本地网页查看和编辑。

## 功能

- 写入每日工作记录到飞书多维表格
- 将原始日报整理成更适合展示的结构化日报
- 根据日报自动生成周报和月报
- 在网页中查看日报、周报、月报卡片和趋势图
- 在网页中编辑摘要、卡点、亮点，并回写飞书

## 项目结构

```text
.
├── SKILL.md                  # 给 Codex/Agent 使用的 skill 说明
├── 工作汇报中心.html          # 本地网页前端
└── reports/
    ├── api_server.py          # Flask API 服务，连接前端和飞书
    ├── scheduler.py           # 命令行调度入口
    ├── organize_daily_reports.py
    ├── requirements.txt
    ├── core/
    │   ├── feishu_client.py   # 飞书 API 封装
    │   ├── ai_client.py       # 通用 AI API 封装
    │   └── data_models.py
    └── processors/
        ├── daily_updater.py
        ├── weekly_generator.py
        └── monthly_generator.py
```

## 运行环境

- Python 3.9+
- 一个飞书开放平台应用
- 一个飞书多维表格
- 任意 OpenAI-compatible Chat Completions 服务的 API Key

支持 macOS、Windows、Linux、本地服务器和云服务器。网页端需要先启动 Flask API 服务。

## 1. 安装依赖

```bash
cd reports
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows PowerShell:

```powershell
cd reports
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 2. 创建飞书多维表格

新建一个飞书多维表格，并在同一个多维表格 App 中创建 4 张表。

### 表 1：原始日报表

建议表名：`每日工作记录`

字段：

| 字段名 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| 日期 | 日期或数字 | 是 | 推荐使用日期字段；如果 API 返回时间戳也可兼容 |
| 工作内容 | 文本 | 是 | 每日原始工作内容 |
| 工作时长（小时） | 数字 | 否 | 例如 `6.5` |
| 情绪值 | 数字 | 否 | 1-10 |
| 月份 | 文本或单选 | 否 | 例如 `2026-05` |
| 整体感受 | 文本 | 否 | 可选 |

### 表 2：整理后日报表

建议表名：`整理后日报`

字段：

| 字段名 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| 日期 | 日期或数字 | 是 | 与原始日报一致 |
| 工作内容 | 文本 | 是 | AI 整理后的摘要 |
| 工作时长 | 数字 | 否 | 注意这里没有“（小时）” |
| 情绪值 | 数字 | 否 | 1-10 |
| 月份 | 文本或单选 | 否 | 例如 `2026-05` |
| 工作分类 | 文本 | 否 | AI 提取 |
| 整体感受 | 文本 | 否 | AI 提取的成果或原始感受 |

### 表 3：周报表

建议表名：`每周工作记录`

字段：

| 字段名 | 类型 | 必填 |
| --- | --- | --- |
| 时间范围 | 文本 | 是 |
| 本周工作内容汇总 | 多行文本 | 是 |
| 情绪起伏汇总 | 文本 | 否 |
| 工作时长汇总 | 文本 | 否 |
| 潜在卡点/亮点 | 多行文本 | 否 |

### 表 4：月报表

建议表名：`每月工作记录`

字段：

| 字段名 | 类型 | 必填 |
| --- | --- | --- |
| 时间范围 | 文本 | 是 |
| 本月工作内容汇总 | 多行文本 | 是 |
| 情绪起伏汇总 | 文本 | 否 |
| 工作时长汇总 | 文本 | 否 |
| 潜在卡点/亮点 | 多行文本 | 否 |

## 3. 配置飞书开放平台

1. 打开 [飞书开放平台](https://open.feishu.cn/)。
2. 创建企业自建应用。
3. 获取 `App ID` 和 `App Secret`。
4. 在应用权限中添加多维表格相关权限，至少需要读取和写入记录的权限。
5. 发布或启用应用，并确保该应用有权限访问你的多维表格。
6. 打开多维表格，把应用添加为协作者，或确保应用所在身份有访问权限。

## 4. 获取 App Token 和 Table ID

打开你的飞书多维表格，URL 通常类似：

```text
https://xxx.feishu.cn/base/YOUR_APP_TOKEN?table=YOUR_TABLE_ID&view=...
```

你需要记录：

- `FEISHU_APP_TOKEN`：`base/` 后面的那段
- `FEISHU_DAILY_TABLE_ID`：原始日报表的 `table=...`
- `FEISHU_ORGANIZED_DAILY_TABLE_ID`：整理后日报表的 `table=...`
- `FEISHU_WEEKLY_TABLE_ID`：周报表的 `table=...`
- `FEISHU_MONTHLY_TABLE_ID`：月报表的 `table=...`

## 5. 配置环境变量

复制模板：

```bash
cd reports
cp .env.example .env
```

填写 `reports/.env`：

```env
FEISHU_APP_ID=你的飞书应用 App ID
FEISHU_APP_SECRET=你的飞书应用 App Secret
FEISHU_APP_TOKEN=你的多维表格 App Token
FEISHU_DAILY_TABLE_ID=原始日报表 Table ID
FEISHU_ORGANIZED_DAILY_TABLE_ID=整理后日报表 Table ID
FEISHU_WEEKLY_TABLE_ID=周报表 Table ID
FEISHU_MONTHLY_TABLE_ID=月报表 Table ID

AI_API_URL=你的 AI 服务 Chat Completions 接口地址
AI_API_KEY=你的 AI API Key
AI_MODEL=你要使用的模型名
AI_TEMPERATURE=0.7
AI_TIMEOUT=30
# 默认会自动使用 Authorization: Bearer ${AI_API_KEY}
# 少数服务商需要自定义鉴权头时，再配置：
# AI_AUTH_HEADER_NAME=Authorization
# AI_AUTH_HEADER_VALUE=Bearer 你的 AI API Key
```

不要把 `.env` 上传到 GitHub。项目已经在 `.gitignore` 中忽略它。

### AI 服务配置示例

本项目默认使用 OpenAI-compatible Chat Completions 请求格式。只要服务支持类似 `/v1/chat/completions` 的接口，通常都可以接入。

OpenAI:

```env
AI_API_URL=https://api.openai.com/v1/chat/completions
AI_API_KEY=你的 OpenAI API Key
AI_MODEL=你在 OpenAI 控制台选择的模型名
```

DeepSeek:

```env
AI_API_URL=https://api.deepseek.com/v1/chat/completions
AI_API_KEY=你的 DeepSeek API Key
AI_MODEL=你在 DeepSeek 控制台选择的模型名
```

Moonshot:

```env
AI_API_URL=https://api.moonshot.cn/v1/chat/completions
AI_API_KEY=你的 Moonshot API Key
AI_MODEL=你在 Moonshot 控制台选择的模型名
```

智谱 GLM:

```env
AI_API_URL=https://open.bigmodel.cn/api/paas/v4/chat/completions
AI_API_KEY=你的智谱 API Key
AI_MODEL=你在智谱控制台选择的模型名
```

MiniMax:

```env
AI_API_URL=https://api.minimaxi.com/v1/text/chatcompletion_v2
AI_API_KEY=你的 MiniMax API Key
AI_MODEL=你在 MiniMax 控制台选择的模型名
```

## 6. 启动网页服务

```bash
cd reports
python3 api_server.py
```

浏览器打开：

```text
http://localhost:5001
```

如果页面能打开但没有数据，优先检查：

- `reports/.env` 是否填完整
- 飞书应用是否有多维表格权限
- 飞书应用是否能访问该多维表格
- 表字段名是否和上面的字段名一致

## 7. 常用命令

写入日报：

```bash
cd reports
python3 scheduler.py "写日报" "今天完成了项目整理和接口调试" 6 7
```

指定日期写入日报：

```bash
python3 scheduler.py "写日报" "补录工作内容" 4 6 2026-05-22
```

整理原始日报到“整理后日报”表：

```bash
python3 organize_daily_reports.py
```

生成本周周报：

```bash
python3 scheduler.py "生成周报"
```

生成当月月报：

```bash
python3 scheduler.py "生成月报"
```

定时周报入口：

```bash
python3 scheduler.py --scheduled-weekly
```

定时月报入口：

```bash
python3 scheduler.py --scheduled-monthly
```

## 8. 设置定时任务

### macOS launchd

创建 `~/Library/LaunchAgents/com.user.weekly-report.plist`，把路径改成你自己的项目路径：

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>com.user.weekly-report</string>
  <key>ProgramArguments</key>
  <array>
    <string>/usr/bin/python3</string>
    <string>/path/to/project/reports/scheduler.py</string>
    <string>--scheduled-weekly</string>
  </array>
  <key>WorkingDirectory</key>
  <string>/path/to/project/reports</string>
  <key>StartCalendarInterval</key>
  <dict>
    <key>Weekday</key>
    <integer>0</integer>
    <key>Hour</key>
    <integer>22</integer>
    <key>Minute</key>
    <integer>0</integer>
  </dict>
</dict>
</plist>
```

加载任务：

```bash
launchctl load ~/Library/LaunchAgents/com.user.weekly-report.plist
```

### Linux cron

每周日 22:00 生成周报：

```cron
0 22 * * 0 cd /path/to/project/reports && /usr/bin/python3 scheduler.py --scheduled-weekly
```

每天 22:10 尝试月报，脚本只会在月末真正执行：

```cron
10 22 * * * cd /path/to/project/reports && /usr/bin/python3 scheduler.py --scheduled-monthly
```

## 9. 隐私和公开仓库注意事项

这个仓库可以公开，但请确认不要提交这些内容：

- `reports/.env`
- 任何真实飞书 App Secret 或 API Key
- 生成出来的个人日报、周报、月报 HTML、图片、PDF
- 浏览器缓存或运行时缓存

项目已通过 `.gitignore` 忽略常见敏感文件和生成报告文件。上传 GitHub 前建议运行：

```bash
rg -n "app_secret|FEISHU_APP_SECRET|AI_API_KEY|tbl[a-zA-Z0-9]|你的真实姓名|你的公司名" .
```

如果输出里出现真实凭证或私人内容，先处理后再提交。

## 10. 故障排查

### `获取 Access Token 失败`

检查 `FEISHU_APP_ID`、`FEISHU_APP_SECRET` 是否正确，应用是否已启用。

### API 返回空数据

检查 `FEISHU_APP_TOKEN` 和各个 `TABLE_ID` 是否来自同一个多维表格。

### 写入失败

检查字段名和字段类型是否一致。字段名需要完全匹配，包括中文括号。

### AI 没有生成内容

检查 `AI_API_URL`、`AI_API_KEY`、`AI_MODEL` 是否有效。没有配置时，脚本会使用 fallback 逻辑生成较简单的摘要。

### 网页无法连接服务

确认 Flask 服务正在运行，并访问 `http://localhost:5001`，不要直接双击打开 HTML 文件。
