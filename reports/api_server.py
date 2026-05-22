#!/usr/bin/env python3
"""
Flask API 中转服务
为 HTML 前端提供读取/写入飞书数据的接口
解决浏览器跨域调用飞书 API 的问题
"""
import os
import sys
import json
from datetime import datetime

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv

# 加载 .env
load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

from core.feishu_client import (
    get_access_token,
    get_headers,
    get_records,
    create_record,
    update_record,
    DAILY_TABLE_ID,
    WEEKLY_TABLE_ID,
    MONTHLY_TABLE_ID,
)
from core.data_models import ReportCard, DailyRecord

app = Flask(__name__, static_folder='../', static_url_path='')
CORS(app)  # 允许跨域访问

# 获取整理后日报表 ID
ORGANIZED_DAILY_TABLE_ID = os.getenv('FEISHU_ORGANIZED_DAILY_TABLE_ID', '')


def get_daily_work_content_by_date(records, time_range):
    """
    从日报记录中提取指定时间范围内每日的工作内容
    返回 dict: {日期字符串: 工作内容}
    例如: {"4月20日": "工作内容...", "4月21日": "工作内容..."}
    """
    import re
    daily_content = {}

    # 解析时间范围得到起止日期
    month_days = re.findall(r'(\d{1,2})月(\d{1,2})日', time_range)
    if len(month_days) >= 2:
        start_month_num = int(month_days[0][0])  # 4
        start_day = int(month_days[0][1])  # 1
        end_month_num = int(month_days[1][0])  # 4
        end_day = int(month_days[1][1])  # 30

        for record in records:
            fields = record.get('fields', {})
            date_val = fields.get('日期', 0)
            if not date_val:
                continue

            dt = datetime.fromtimestamp(date_val / 1000)
            month_num = dt.month  # 4 (int)
            day = dt.day  # 1 (int)

            # 检查是否在范围内
            in_range = False
            if start_month_num == end_month_num:
                # 同一个月
                in_range = (month_num == start_month_num and start_day <= day <= end_day)
            elif month_num == start_month_num:
                in_range = day >= start_day
            elif month_num == end_month_num:
                in_range = day <= end_day

            if in_range:
                date_key = f"{month_num}月{day}日"  # 格式 "4月1日"
                work_content = fields.get('工作内容', '')
                # 提取核心内容（去掉【分类】前缀）
                if work_content:
                    if '】' in work_content:
                        work_content = work_content.split('】', 1)[-1].strip()
                    daily_content[date_key] = work_content  # 保留完整内容

    return daily_content


# ============================================================
# API Routes - 读取数据
# ============================================================

@app.route('/api/daily-records')
def get_daily_records():
    """获取所有整理后的日报记录"""
    try:
        if ORGANIZED_DAILY_TABLE_ID:
            records = get_records(ORGANIZED_DAILY_TABLE_ID)
        else:
            records = get_records(DAILY_TABLE_ID)
        return jsonify({'success': True, 'data': records})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/weekly-records')
def get_weekly_records():
    """获取所有周报记录"""
    try:
        records = get_records(WEEKLY_TABLE_ID)
        return jsonify({'success': True, 'data': records})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/monthly-records')
def get_monthly_records():
    """获取所有月报记录"""
    try:
        records = get_records(MONTHLY_TABLE_ID)
        return jsonify({'success': True, 'data': records})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/report-cards')
def get_report_cards():
    """
    获取所有报告卡片数据（用于前端展示）
    整合日报、周报、月报为一个列表
    """
    try:
        cards = []

        # 获取整理后的日报
        if ORGANIZED_DAILY_TABLE_ID:
            daily_records = get_records(ORGANIZED_DAILY_TABLE_ID)
            for r in daily_records:
                fields = r.get('fields', {})
                # 处理日期字段，确保是字符串格式
                date_val = fields.get('日期', '')
                if isinstance(date_val, (int, float)):
                    from datetime import datetime
                    date_str = datetime.fromtimestamp(date_val / 1000).strftime('%Y-%m-%d')
                else:
                    date_str = str(date_val) if date_val else ''
                card = ReportCard(
                    id=f"d_{r.get('record_id', '')}",
                    type='daily',
                    title='日报',
                    date_range=date_str,
                    hours=float(fields.get('工作时长', 0) or 0),
                    theme='theme-apr',
                    keywords=[fields.get('工作分类', '')[:20]] if fields.get('工作分类') else ['日报'],
                    summary=[fields.get('工作内容', '暂无内容')] if fields.get('工作内容') else ['暂无内容'],
                    blockers=fields.get('工作分类', '无'),
                    highlights='无'
                )
                cards.append(card)

        # 获取周报
        weekly_records = get_records(WEEKLY_TABLE_ID)
        daily_records_for_content = get_records(ORGANIZED_DAILY_TABLE_ID) if ORGANIZED_DAILY_TABLE_ID else []
        for r in weekly_records:
            fields = r.get('fields', {})
            card = ReportCard.from_weekly(fields, r.get('record_id', ''))
            # 补充每日工作内容到图表数据
            if daily_records_for_content:
                time_range = fields.get('时间范围', '')
                daily_content = get_daily_work_content_by_date(daily_records_for_content, time_range)
                # 兼容月报（label如"4月1日"）和周报（label如"20日"）的匹配
                for cd in card.chart_data:
                    date_label = cd.get('label', '')
                    # 先尝试直接匹配（用于月报："4月1日"）
                    if date_label in daily_content:
                        cd['work_content'] = daily_content[date_label]
                    else:
                        # 尝试从 chart_data 获取月份（单月情况）
                        chart_month = cd.get('_month')
                        if chart_month:
                            full_label = f"{chart_month}月{date_label}"
                            if full_label in daily_content:
                                cd['work_content'] = daily_content[full_label]
                        else:
                            # 尝试从 time_range 提取月份后拼接（用于周报："20日" -> "4月20日"）
                            import re
                            month_match = re.search(r'(\d{1,2})月', time_range)
                            if month_match:
                                month_num = int(month_match.group(1))  # 去掉前导零
                                full_label = f"{month_num}月{date_label}"
                                if full_label in daily_content:
                                    cd['work_content'] = daily_content[full_label]
            cards.append(card)

        # 获取月报
        monthly_records = get_records(MONTHLY_TABLE_ID)
        for r in monthly_records:
            fields = r.get('fields', {})
            card = ReportCard.from_monthly(fields, r.get('record_id', ''))
            # 补充每日工作内容到图表数据
            if daily_records_for_content:
                time_range = fields.get('时间范围', '')
                daily_content = get_daily_work_content_by_date(daily_records_for_content, time_range)
                # 兼容月报（label如"4月1日"）和周报（label如"20日"）的匹配
                for cd in card.chart_data:
                    date_label = cd.get('label', '')
                    # 先尝试直接匹配（用于月报："4月1日"）
                    if date_label in daily_content:
                        cd['work_content'] = daily_content[date_label]
                    else:
                        # 尝试从 chart_data 获取月份（单月情况）
                        chart_month = cd.get('_month')
                        if chart_month:
                            full_label = f"{chart_month}月{date_label}"
                            if full_label in daily_content:
                                cd['work_content'] = daily_content[full_label]
                        else:
                            # 尝试从 time_range 提取月份后拼接（用于周报："20日" -> "4月20日"）
                            import re
                            month_match = re.search(r'(\d{1,2})月', time_range)
                            if month_match:
                                month_num = int(month_match.group(1))  # 去掉前导零
                                full_label = f"{month_num}月{date_label}"
                                if full_label in daily_content:
                                    cd['work_content'] = daily_content[full_label]
            cards.append(card)

        # 按日期排序（最新的在前）
        cards.sort(key=lambda x: x.date_range, reverse=True)

        return jsonify({'success': True, 'data': [c.__dict__ for c in cards]})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ============================================================
# API Routes - 写入数据
# ============================================================

@app.route('/api/update-record', methods=['POST'])
def update_record_api():
    """
    更新飞书记录（用户编辑后回写）

    请求体：
    {
        "table_type": "daily|weekly|monthly",  // 表格类型
        "record_id": "xxx",                      // 记录ID
        "fields": {                              // 要更新的字段
            "工作内容汇总": "xxx",
            "潜在卡点/亮点": "xxx"
        }
    }
    """
    try:
        data = request.get_json()
        table_type = data.get('table_type')
        record_id = data.get('record_id')
        fields = data.get('fields')

        if not all([table_type, record_id, fields]):
            return jsonify({'success': False, 'error': '缺少必要参数'}), 400

        # 根据表格类型选择 table_id
        table_id_map = {
            'daily': ORGANIZED_DAILY_TABLE_ID or DAILY_TABLE_ID,
            'weekly': WEEKLY_TABLE_ID,
            'monthly': MONTHLY_TABLE_ID,
        }

        table_id = table_id_map.get(table_type)
        if not table_id:
            return jsonify({'success': False, 'error': f'未知表格类型: {table_type}'}), 400

        # 更新记录
        result = update_record(table_id, record_id, fields)

        if result.get('code') == 0:
            return jsonify({'success': True, 'data': result})
        else:
            return jsonify({'success': False, 'error': result.get('msg')}), 500

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/create-record', methods=['POST'])
def create_record_api():
    """
    创建新记录

    请求体：
    {
        "table_type": "daily|weekly|monthly",
        "fields": {...}
    }
    """
    try:
        data = request.get_json()
        table_type = data.get('table_type')
        fields = data.get('fields')

        if not all([table_type, fields]):
            return jsonify({'success': False, 'error': '缺少必要参数'}), 400

        table_id_map = {
            'daily': ORGANIZED_DAILY_TABLE_ID or DAILY_TABLE_ID,
            'weekly': WEEKLY_TABLE_ID,
            'monthly': MONTHLY_TABLE_ID,
        }

        table_id = table_id_map.get(table_type)
        if not table_id:
            return jsonify({'success': False, 'error': f'未知表格类型: {table_type}'}), 400

        result = create_record(table_id, fields)

        if result.get('code') == 0:
            return jsonify({'success': True, 'data': result})
        else:
            return jsonify({'success': False, 'error': result.get('msg')}), 500

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# ============================================================
# 前端页面
# ============================================================

@app.route('/')
def index():
    """返回 HTML 前端页面"""
    # HTML 文件在上级目录
    html_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return send_from_directory(html_dir, '工作汇报中心.html')


# ============================================================
# 启动
# ============================================================

if __name__ == '__main__':
    print("=" * 50)
    print("飞书数据 API 服务启动")
    print(f"访问地址: http://localhost:5001")
    print("=" * 50)
    app.run(host='0.0.0.0', port=5001, debug=True)