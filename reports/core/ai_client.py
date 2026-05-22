#!/usr/bin/env python3
"""
AI 客户端 - 公共模块
默认使用 OpenAI-compatible Chat Completions 请求格式。
多数模型平台只要提供 API URL、API Key 和模型名即可接入。
"""
import requests
import os
from dotenv import load_dotenv

# 加载 .env 环境变量
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

# AI API配置
AI_API_URL = os.environ.get("AI_API_URL", "")
AI_API_KEY = os.environ.get("AI_API_KEY", "")
AI_MODEL = os.environ.get("AI_MODEL", "")
AI_TEMPERATURE = float(os.environ.get("AI_TEMPERATURE", "0.7"))
AI_TIMEOUT = int(os.environ.get("AI_TIMEOUT", "30"))
AI_AUTH_HEADER_NAME = os.environ.get("AI_AUTH_HEADER_NAME", "Authorization")
AI_AUTH_HEADER_VALUE = os.environ.get("AI_AUTH_HEADER_VALUE", f"Bearer {AI_API_KEY}" if AI_API_KEY else "")


def call_ai(prompt, system_prompt="你是一个工作分析助手"):
    """
    调用 AI 生成内容

    Args:
        prompt: 用户 prompt
        system_prompt: 系统 prompt

    Returns:
        str: AI 返回的内容，失败返回 None
    """
    if not AI_API_KEY or not AI_API_URL or not AI_MODEL:
        print("警告: 未完整配置 AI_API_URL、AI_API_KEY、AI_MODEL，跳过AI生成")
        return None

    headers = {"Content-Type": "application/json"}
    if AI_AUTH_HEADER_NAME and AI_AUTH_HEADER_VALUE:
        headers[AI_AUTH_HEADER_NAME] = AI_AUTH_HEADER_VALUE

    payload = {
        "model": AI_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ],
        "temperature": AI_TEMPERATURE
    }

    try:
        response = requests.post(AI_API_URL, headers=headers, json=payload, timeout=AI_TIMEOUT)
        if response.status_code == 200:
            result = response.json()
            return result.get("choices", [{}])[0].get("message", {}).get("content", "")
        else:
            print(f"AI API调用失败: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"AI API调用异常: {e}")
        return None


def generate_work_summary_and_analysis(daily_records_text, time_range, max_retries=2):
    """
    调用 AI 分析生成工作汇总和卡点/亮点

    Args:
        daily_records_text: 每日工作记录文本（格式：日期: 工作内容 (时长:Xh, 情绪:Y)）
        time_range: 时间范围字符串
        max_retries: 最大重试次数

    Returns:
        tuple: (summary, analysis) 工作汇总字符串 和 "卡点：xxx；亮点：xxx" 字符串
    """
    prompt = f"""你是一个专业的工作总结助手。请严格基于以下工作记录进行分析，不要遗漏任何一天的工作内容。

【工作记录】
{daily_records_text}

【时间范围】{time_range}

【分析任务】

1. **工作内容汇总**：
   - 必须包含当月/当周每一天的工作记录，没有记录的日期标注"无"
   - **相同关键词的项目必须合并**：将每天记录中相同主题的内容合并为一条，用逗号分隔各项进度/成果
   - 例如：如果3天都有"项目A"相关工作，合并为 "1. 项目A：完成功能更新、提交审核、修复问题"
   - 每条格式："序号. [关键词]：[合并后的进度/成果，用逗号分隔]"
   - 关键词必须是工作内容中最核心的主题词（如"产品开发"、"内容创作"、"AI学习"等）

2. **潜在卡点**：从工作内容中找出所有困难、阻碍、问题，用"；"分隔。如果某天工作内容中提到问题，必须提取出来。不要只写"行动力"三个字，必须完整描述卡点内容。

3. **工作亮点**：从工作内容中找出所有成果、进步、正面进展，用"；"分隔。

【禁止行为】
- 不要把原文中的不同项目强行合并为一个关键词
- 不要创造新的类别词，只能使用原文中明确存在的关键词
- 不能只写"无明显卡点"或"待分析"——必须从工作内容中实际提取
- 卡点不能只有三个字，必须是完整的句子或短语
- 同一关键词的多天工作不要拆成多条——必须合并

【输出格式】
工作汇总：
1. [工作名称]：[进度1、进度2、进度3...]
2. [工作名称]：[进度1、进度2...]
...

卡点：[完整描述卡点内容]
亮点：[完整描述亮点内容]
"""

    system_prompt = "你是一个严谨的工作分析助手。只基于提供的数据进行分析，不捏造内容。"

    for attempt in range(max_retries):
        result = call_ai(prompt, system_prompt)

        if result:
            summary, blockers, highlights = parse_ai_result(result)

            # 验证返回质量：如果卡点/亮点为空、太短、或明显是placeholder，重试
            placeholder_patterns = ['暂无', '无明显', '无重大', '持续推进', '待分析']
            blockers_is_placeholder = blockers and (len(blockers) < 10 or any(p in blockers for p in placeholder_patterns))
            highlights_is_placeholder = highlights and (len(highlights) < 10 or any(p in highlights for p in placeholder_patterns))

            if blockers_is_placeholder and highlights_is_placeholder:
                print(f"AI返回内容为placeholder（尝试 {attempt+1}/{max_retries}），重试...")
                if attempt < max_retries - 1:
                    continue

            # 如果卡点为空但情绪数据有提示，从数据中推断
            if not blockers or len(blockers) < 5:
                # 检查是否有低情绪日（情绪<=5）
                from datetime import datetime
                low_mood_days = []
                for record in daily_records_text.split('\n'):
                    if '情绪:' in record:
                        try:
                            mood_part = record.split('情绪:')[1].split(')')[0].strip()
                            mood = float(mood_part)
                            if mood <= 5:
                                day_part = record.split(':')[0]
                                low_mood_days.append(f"{day_part}情绪{int(mood)}")
                        except:
                            pass
                if low_mood_days:
                    blockers = f"部分天数情绪偏低（{'；'.join(low_mood_days)}），需关注工作状态"

            if not blockers:
                blockers = "无明显卡点"
            if not highlights:
                highlights = "持续推进中"

            if summary:
                return summary, f"卡点：{blockers}；亮点：{highlights}"

        print(f"AI调用失败（尝试 {attempt+1}/{max_retries}），重试...")

    # 所有重试都失败，使用fallback
    return fallback_summary(daily_records_text)


def parse_ai_result(result):
    """
    解析 AI 返回结果，提取工作汇总、卡点、亮点

    Args:
        result: AI 返回的原始文本

    Returns:
        tuple: (summary, blockers, highlights)
    """
    summary = ""
    blockers = ""
    highlights = ""
    summary_lines = []
    in_summary = False

    lines = result.split("\n")
    for i, line in enumerate(lines):
        line = line.strip()
        if not line:
            continue

        # 去除所有markdown标记
        line_clean = line.replace('*', '').strip()

        # 检测各区域开始
        if '卡点' in line_clean and '：' in line_clean:
            in_summary = False
            blockers = line_clean.split('：', 1)[-1].strip()
            continue
        elif '亮点' in line_clean and '：' in line_clean:
            in_summary = False
            highlights = line_clean.split('：', 1)[-1].strip()
            continue
        elif '工作汇总' in line_clean or (len(lines) > i and '工作' in line_clean and '汇总' in line_clean):
            in_summary = True
            continue

        # 收集工作汇总的行（数字编号的条目）
        if in_summary or (line_clean and line_clean[0].isdigit() and '.' in line_clean[:4]):
            content = line_clean.lstrip('0123456789.）').strip()
            if content and len(content) > 2:
                summary_lines.append(line_clean)

    if summary_lines:
        summary = "\n".join(summary_lines)

    return summary, blockers, highlights


def fallback_summary(daily_records_text):
    """
    AI 调用失败时的 fallback 生成

    Args:
        daily_records_text: 每日工作记录文本

    Returns:
        tuple: (summary, analysis)
    """
    keywords = []
    kw_list = ['AI', '编程', '产品', '项目', '运营', '内容', '写作', '学习', '复盘',
               '自动化', '数据', '课程', '客户', '社群', '会议', '阅读', '发布', '测试']

    all_text = daily_records_text
    for kw in kw_list:
        if kw in all_text:
            keywords.append(kw)

    # 计算大致记录数
    record_count = daily_records_text.count('\n')

    summary = f"工作内容：{' | '.join(keywords) if keywords else '常规工作'}"
    analysis = f"共{record_count}条工作记录"

    return summary, analysis
