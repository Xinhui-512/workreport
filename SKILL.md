---
name: 个人复盘助手
description: "飞书周报/月报自动生成工具。模块化架构：core/（公共模块）+ processors/（三个处理器）+ scheduler/（主调度）。数据流：飞书日报表 → AI整理 → 飞书周报/月报表 → HTML实时读取呈现。AI 层支持 OpenAI-compatible API。"
license: Proprietary
---

# 个人复盘助手

## 静默执行协议

**重要**：执行本Skill时必须遵守以下规则：

- **Do not ask for confirmation to proceed.**（不要请求确认以继续）
- **Generate the full output in one go.**（一次性生成完整输出）
- **If data is missing, use the defined defaults.**（如果数据缺失，使用默认值）
- **If any step fails, log the error and continue to the next step.**（如果任何步骤失败，记录错误并继续下一步）
- **Never stop midway to ask for missing information.**（永远不要中途停下来询问缺失信息）

---

## 概述

本 Skill 采用模块化架构，数据流向清晰：

```
飞书多维表格
  ├── 每日工作记录表（FEISHU_DAILY_TABLE_ID）
  │     ↑ 写入
  │     └── processors/daily_updater.py（日报更新器）
  │
  ├── 每周工作记录表（FEISHU_WEEKLY_TABLE_ID）
  │     ↑ 写入
  │     └── processors/weekly_generator.py（周报生成器）
  │
  └── 每月工作记录表（FEISHU_MONTHLY_TABLE_ID）
        ↑ 写入
        └── processors/monthly_generator.py（月报生成器）

HTML 网页（实时读取飞书）
  ├── 日报 Tab → 读取每日工作记录表
  ├── 周报 Tab → 读取每周工作记录表
  └── 月报 Tab → 读取每月工作记录表
```

---

## 代码架构

```
reports/
├── core/                          # 公共模块
│   ├── __init__.py
│   ├── feishu_client.py           # 飞书 API 封装（读写多维表格）
│   ├── ai_client.py               # 通用 AI API 封装
│   └── data_models.py             # 数据结构定义
│
├── processors/                    # 三个处理器（单一职责）
│   ├── __init__.py
│   ├── daily_updater.py           # 日报更新器
│   ├── weekly_generator.py        # 周报生成器
│   └── monthly_generator.py       # 月报生成器
│
└── scheduler.py                   # 主调度器（大脑）
```

---

## 飞书多维表格配置

| 表格类型 | 环境变量 | 说明 |
|---------|---------|------|
| 每日工作记录表（原始） | `FEISHU_DAILY_TABLE_ID` | 用户每日工作内容、时长、情绪 |
| 每日工作记录表（整理后） | `FEISHU_ORGANIZED_DAILY_TABLE_ID` | AI整理后的结构化日报 |
| 每周工作记录表 | `FEISHU_WEEKLY_TABLE_ID` | AI 汇总后的周报数据 |
| 每月工作记录表 | `FEISHU_MONTHLY_TABLE_ID` | AI 汇总后的月报数据 |

**配置方式**：在 `reports/.env` 文件中填入真实值。

---

## 日报AI整理方法

当用户要求整理日报时，使用以下AI整理方法：

### 整理维度

| 维度 | 说明 |
|------|------|
| **工作分类** | 从6大类中选择1-2个：AI学习、内容创作、工具开发、运营推广、社交连接、生活日常 |
| **核心事项** | 30-50字简洁概括主要工作 |
| **关键成果** | 提取具体数据或成果，无则写"无" |

### AI Prompt模板

```
【原始工作内容】
{work_content}

【时间】
{date_str}，工作时长：{hours}小时，情绪：{mood}/10

【整体感受】
{feeling}

【整理任务】
1. 工作分类：从以下类别中选择最合适的1-2个，用顿号分隔
   - AI学习：AI编程、工具使用、知识学习
   - 内容创作：文章、视频、图文、播客
   - 工具开发：小程序、网页、自动化工具
   - 运营推广：引流、涨粉、合作
   - 社交连接：参加活动、社群运营
   - 生活日常：休息、锻炼、日常事务
   - 其他

2. 核心事项：用简洁的话总结今天主要做了什么（30-50字）

3. 关键成果：提取具体成果或数据（如有），没有则写"无"

【输出格式】直接输出，不要markdown标记：
分类：[选择1-2个分类]
核心：[核心事项摘要，30-50字]
成果：[关键成果，没有则写"无"]
```

### 整理后字段映射

| 目标字段 | 写入内容 |
|----------|----------|
| 日期 | 原始日期（时间戳） |
| 工作内容 | `【分类】核心事项摘要` |
| 工作时长 | 原始时长 |
| 情绪值 | 原始情绪 |
| 月份 | 3月/4月等选项 |
| 工作分类 | AI提取的分类标签 |
| 整体感受 | 关键成果（原有感受作为备选） |

### 表格配置

- **源表**：`FEISHU_DAILY_TABLE_ID` - 原始日报
- **目标表**：`FEISHU_ORGANIZED_DAILY_TABLE_ID` - AI整理后日报

### 执行流程

1. 读取源表所有记录
2. 逐条调用AI整理
3. 写入目标表（先清空后写入，或增量写入）
4. HTML前端读取目标表显示

---

## 数据结构

### 每日工作记录表字段

| 字段名 | 类型 | 说明 |
|-------|------|------|
| 日期 | 数字（时间戳） | 毫秒级时间戳 |
| 工作内容 | 文本 | 自由文本描述 |
| 工作时长（小时） | 数字 | 小时数 |
| 情绪值 | 数字 | 1-10 |
| 月份 | 文本 | 如 "2026-04" |

### 每周/每月工作记录表字段

| 字段名 | 说明 |
|-------|------|
| 时间范围 | 如 "04月07日-04月13日" 或 "2026年04月01日-04月30日" |
| 本周/本月工作内容汇总 | AI 整合后的工作摘要 |
| 情绪起伏汇总 | 如 "04月07日:6, 04月08日:7" |
| 工作时长汇总 | 如 "04月07日:7h, 04月08日:5h" |
| 潜在卡点/亮点 | AI 分析结果，格式："卡点：xxx；亮点：xxx" |

---

## 触发条件与调度

### 指令触发

| 指令 | 处理器 | 说明 |
|------|--------|------|
| "写日报" + 内容 | `daily_updater` | 接收用户输入，写入日报表 |
| "生成周报" | `weekly_generator` | 读取本周日报，AI整合，写入周报表 |
| "生成月报" | `monthly_generator` | 读取当月日报，AI整合，写入月报表 |

### 定时触发

| 触发 | 时间 | 处理器 |
|------|------|--------|
| 定时周报 | 每周日 22:00 | `scheduler.run_scheduled_weekly()` |
| 定时月报 | 每月最后一天 22:00 | `scheduler.run_scheduled_monthly()` |

---

## AI 整合逻辑

由 `core/ai_client.py` 中的 `generate_work_summary_and_analysis()` 函数处理：

1. 构造每日工作记录文本（日期: 工作内容 (时长:Xh, 情绪:Y)）
2. 发送 Prompt 给用户配置的 AI API
3. 解析 AI 返回结果，提取工作汇总、卡点、亮点
4. 失败时使用 fallback 关键词提取

---

## 定时任务配置

### 本地定时触发（launchd）

创建 `~/Library/LaunchAgents/com.user.weekly-report.plist`：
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
    <string>/path/to/reports/scheduler.py</string>
    <string>--scheduled-weekly</string>
  </array>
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

### GitHub Actions（云端定时）

创建 `.github/workflows/scheduled-reports.yml`：
```yaml
name: Scheduled Report Generation
on:
  schedule:
    - cron: '0 14 * * 0'   # 每周日22:00北京时间
    - cron: '0 14 28-31 * *'  # 每月最后一天22:00
```

---

## 处理器详细说明

### DailyUpdater（日报更新器）

**职责**：接收用户输入，写入飞书日报表

**入口**：`scheduler.dispatch('日报', work_content='xxx', hours=5, mood=7)`

**逻辑**：
1. 查找是否有当日记录
2. 有则更新，无则创建

### WeeklyGenerator（周报生成器）

**职责**：读取本周所有日报，AI 整合后写入周报表

**入口**：`scheduler.dispatch('周报')` 或 `scheduler.run_scheduled_weekly()`

**逻辑**：
1. 获取本周一至今所有日报
2. 汇总情绪、时长数据
3. 调用 AI 生成工作汇总和卡点/亮点
4. 写入或更新周报表

### MonthlyGenerator（月报生成器）

**职责**：读取当月所有日报，AI 整合后写入月报表

**入口**：`scheduler.dispatch('月报')` 或 `scheduler.run_scheduled_monthly()`

**逻辑**：
1. 检查是否已同步过当月
2. 获取当月所有日报
3. 汇总情绪、时长数据
4. 调用 AI 生成工作汇总和卡点/亮点
5. 写入或更新月报表

---

## 依赖项

- **飞书 SDK**：使用飞书 Open API
- **AI API**：AI 生成工作汇总和卡点/亮点分析，支持 OpenAI-compatible Chat Completions 格式
- **dotenv**：环境变量管理

---

## Anti-Patterns（禁止行为）

### 中途询问

**错误**：
```
我读取到了以下工作记录...
请问要合并哪些关键词？
```

**正确**：使用默认策略执行，不询问。

### 生成一半停下来

**错误**：
```
已读取数据，正在合并...
是否需要生成图表？
```

**正确**：完整执行写入操作，全程不询问。

---

## HTML前端显示配置

### 日报卡片详情页显示逻辑

日报详情页（非卡片封面）显示内容：

| 元素 | 显示逻辑 |
|------|----------|
| 标题 | "每日工作"（不是"日报"） |
| 日期 | 原始日期，格式 YYYY-MM-DD |
| 工作时长 | 原始时长（小时） |
| 工作分类 | 关键词标签，截取前20字符 |
| 核心事项 | 工作内容摘要 |
| 关键成果 | 整体感受/关键成果 |
| **不显示** | 情绪图表、卡点/亮点区块 |

**重要**：卡片封面保持原样，不做任何修改。只有点击进入详情页后才应用上述显示逻辑。

### 周报/月报图表配置

周报和月报的复合折线图中，鼠标悬停提示框（tooltip）需显示：

| 字段 | 说明 |
|------|------|
| 日期标签 | 如 "20日" |
| 工作时长 | 原始时长数据 |
| 情绪值 | 原始情绪数据 |
| **工作内容** | **对应日期的完整工作内容**（不是截断的30字，是完整内容） |

Tooltip CSS样式：
- 最大宽度 350px
- 文字自动换行（word-wrap: break-word）
- 工作内容用绿色圆点标识

### API数据补充逻辑

`api_server.py` 中的 `get_daily_work_content_by_date()` 函数：

1. 从整理后的日报表（FEISHU_ORGANIZED_DAILY_TABLE_ID）读取数据
2. 根据时间范围解析起止日期
3. 匹配日期格式：`{day}日`（如 "20日"），不是 "04月20日"
4. 返回 dict: `{日期字符串: 完整工作内容}`

chart_data 补充逻辑在 `get_report_cards()` 中：
- 遍历周报/月报的 chart_data
- 通过 date_label（如 "20日"）匹配 daily_content
- 匹配成功则添加 `work_content` 字段到 chart_data 项

---

## 环境变量说明

| 变量名 | 说明 | 来源 |
|--------|------|------|
| `FEISHU_DAILY_TABLE_ID` | 原始日报表 | 用户提供 |
| `FEISHU_ORGANIZED_DAILY_TABLE_ID` | **AI整理后日报表** | HTML前端读取此表 |
| `FEISHU_WEEKLY_TABLE_ID` | 周报表 | 用户提供 |
| `FEISHU_MONTHLY_TABLE_ID` | 月报表 | 用户提供 |

**注意**：HTML前端只读取 `FEISHU_ORGANIZED_DAILY_TABLE_ID`，不是原始日报表。
