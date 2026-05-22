#!/usr/bin/env python3
"""
日报智能整理脚本v2
使用现有字段，对工作内容进行AI整理
"""
import os
import sys
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

from core.feishu_client import get_headers, create_record, get_records, delete_record
from core.ai_client import call_ai
import requests
from datetime import datetime
import time

APP_TOKEN = os.getenv('FEISHU_APP_TOKEN')
SOURCE_TABLE_ID = os.getenv('FEISHU_DAILY_TABLE_ID')
TARGET_TABLE_ID = os.getenv('FEISHU_ORGANIZED_DAILY_TABLE_ID')


def organize_work_content(date_str, work_content, hours, mood, feeling):
    """
    调用AI整理工作内容

    Returns:
        dict: {
            'category': str,   # 工作分类
            'summary': str,    # 核心事项
            'result': str      # 关键成果
        }
    """
    prompt = f"""你是一个工作内容整理助手。请将以下工作记录整理成简洁易读的格式。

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
成果：[关键成果，没有则写"无"]"""

    system_prompt = "你是一个专业的工作内容整理助手，擅长将杂乱的工作记录整理成结构化、易读的格式。"

    result = call_ai(prompt, system_prompt)

    if result:
        lines = result.split('\n')
        category = ''
        summary = ''
        result_str = ''

        for line in lines:
            line = line.strip()
            line = line.replace('*', '')  # 去除markdown标记
            if line.startswith('分类：') or line.startswith('分类:'):
                category = line.split('：')[-1].strip() if '：' in line else line.split(':')[-1].strip()
            elif line.startswith('核心：') or line.startswith('核心:'):
                summary = line.split('：')[-1].strip() if '：' in line else line.split(':')[-1].strip()
            elif line.startswith('成果：') or line.startswith('成果:'):
                result_str = line.split('：')[-1].strip() if '：' in line else line.split(':')[-1].strip()

        if category and summary:
            return {
                'category': category,
                'summary': summary,
                'result': result_str or '无'
            }

    # AI失败时的fallback
    return {
        'category': '其他',
        'summary': work_content[:50] + '...' if len(work_content) > 50 else work_content,
        'result': '无'
    }


def main():
    print("=" * 60)
    print("日报智能整理脚本 v2")
    print("=" * 60)
    print()

    if not SOURCE_TABLE_ID or not TARGET_TABLE_ID:
        raise RuntimeError("请先在 reports/.env 中配置 FEISHU_DAILY_TABLE_ID 和 FEISHU_ORGANIZED_DAILY_TABLE_ID")

    # 1. 删除目标表格现有记录（清空之前写入的未整理数据）
    print(">>> 步骤1: 清空目标表格")
    headers = get_headers()

    url = f'https://open.feishu.cn/open-apis/bitable/v1/apps/{APP_TOKEN}/tables/{TARGET_TABLE_ID}/records?page_size=100'
    response = requests.get(url, headers=headers)
    items = response.json().get('data', {}).get('items', [])
    print(f"找到 {len(items)} 条记录需要清空...")

    for item in items:
        record_id = item.get('record_id')
        if record_id:
            del_url = f'https://open.feishu.cn/open-apis/bitable/v1/apps/{APP_TOKEN}/tables/{TARGET_TABLE_ID}/records/{record_id}'
            requests.delete(del_url, headers=headers)
    print("清空完成")
    print()

    # 2. 读取源数据
    print(">>> 步骤2: 读取源数据")
    url = f'https://open.feishu.cn/open-apis/bitable/v1/apps/{APP_TOKEN}/tables/{SOURCE_TABLE_ID}/records?page_size=100'
    response = requests.get(url, headers=headers)
    source_items = response.json().get('data', {}).get('items', [])

    sorted_items = sorted(source_items, key=lambda x: x.get('fields', {}).get('日期', 0))
    print(f"共读取 {len(sorted_items)} 条记录")
    print()

    # 3. 逐条AI整理并写入
    print(">>> 步骤3: AI智能整理并写入")
    success_count = 0
    error_count = 0

    for i, item in enumerate(sorted_items):
        fields = item.get('fields', {})

        date_val = fields.get('日期', 0)
        work_content = fields.get('工作内容', '')
        hours = float(fields.get('工作时长（小时）', 0) or 0)
        mood = float(fields.get('情绪值', 0) or 5)
        feeling = fields.get('整体感受', '')
        month = fields.get('月份', '')

        dt = datetime.fromtimestamp(date_val / 1000) if date_val else None
        date_str = dt.strftime('%Y-%m-%d') if dt else 'N/A'

        print(f"[{i+1}/{len(sorted_items)}] {date_str}...", end=" ")

        # 调用AI整理
        organized = organize_work_content(date_str, work_content, hours, mood, feeling)

        # 构建目标字段
        target_fields = {
            '日期': date_val,
            '工作内容': f"【{organized['category']}】{organized['summary']}",
            '工作时长': hours,
            '情绪值': mood,
            '整体感受': f"成果：{organized['result']}" if organized['result'] != '无' else feeling,
            '工作分类': organized['category'],
        }

        if month:
            target_fields['月份'] = month

        # 写入
        result = create_record(TARGET_TABLE_ID, target_fields)

        if result.get('code') == 0:
            success_count += 1
            print(f"✓ {organized['category']} | {organized['summary'][:35]}...")
        else:
            error_count += 1
            print(f"✗ 失败: {result.get('msg')}")

        time.sleep(0.3)  # 控制请求频率

    print()
    print("=" * 60)
    print("整理完成!")
    print(f"成功: {success_count} 条")
    print(f"失败: {error_count} 条")
    print("=" * 60)


if __name__ == '__main__':
    main()
