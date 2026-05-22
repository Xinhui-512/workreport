#!/usr/bin/env python3
"""
飞书多维表格客户端 - 公共模块
封装所有飞书 API 调用操作
"""
import requests
import os
from datetime import datetime, date, timedelta
from dotenv import load_dotenv

# 加载 .env 环境变量
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

# 飞书配置
APP_ID = os.getenv('FEISHU_APP_ID')
APP_SECRET = os.getenv('FEISHU_APP_SECRET')
APP_TOKEN = os.getenv('FEISHU_APP_TOKEN')
DAILY_TABLE_ID = os.getenv('FEISHU_DAILY_TABLE_ID')
WEEKLY_TABLE_ID = os.getenv('FEISHU_WEEKLY_TABLE_ID')
MONTHLY_TABLE_ID = os.getenv('FEISHU_MONTHLY_TABLE_ID')


def get_access_token():
    """获取飞书 Access Token"""
    url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
    payload = {"app_id": APP_ID, "app_secret": APP_SECRET}
    response = requests.post(url, json=payload)
    data = response.json()
    if data.get('code') == 0:
        return data.get('tenant_access_token')
    else:
        raise Exception(f"获取 Access Token 失败: {data.get('msg')}")


def get_headers():
    """获取带有有效 Token 的 headers"""
    return {"Authorization": f"Bearer {get_access_token()}"}


def get_records(table_id, page_size=100):
    """
    获取指定表格的所有记录

    Args:
        table_id: 表格 ID
        page_size: 每页大小，默认100

    Returns:
        list: 记录列表
    """
    headers = get_headers()
    url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{APP_TOKEN}/tables/{table_id}/records?page_size={page_size}"
    response = requests.get(url, headers=headers)
    return response.json().get('data', {}).get('items', [])


def get_record_by_id(table_id, record_id):
    """获取单条记录"""
    headers = get_headers()
    url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{APP_TOKEN}/tables/{table_id}/records/{record_id}"
    response = requests.get(url, headers=headers)
    return response.json().get('data', {}).get('record')


def create_record(table_id, fields):
    """创建新记录"""
    headers = get_headers()
    url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{APP_TOKEN}/tables/{table_id}/records"
    response = requests.post(url, headers=headers, json={"fields": fields})
    return response.json()


def update_record(table_id, record_id, fields):
    """更新记录"""
    headers = get_headers()
    url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{APP_TOKEN}/tables/{table_id}/records/{record_id}"
    response = requests.put(url, headers=headers, json={"fields": fields})
    return response.json()


def delete_record(table_id, record_id):
    """删除记录"""
    headers = get_headers()
    url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{APP_TOKEN}/tables/{table_id}/records/{record_id}"
    response = requests.delete(url, headers=headers)
    return response.json()


def find_records_by_field(table_id, field_name, field_value):
    """
    根据字段值查找记录

    Args:
        table_id: 表格 ID
        field_name: 字段名
        field_value: 字段值

    Returns:
        list: 匹配的记录列表
    """
    records = get_records(table_id)
    return [r for r in records if r.get('fields', {}).get(field_name) == field_value]


def get_daily_records_since(timestamp=None):
    """
    获取每日工作记录，可选只获取指定时间之后的

    Args:
        timestamp: 毫秒时间戳，只返回此时间之后的记录

    Returns:
        list: 每日记录列表
    """
    headers = get_headers()
    url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{APP_TOKEN}/tables/{DAILY_TABLE_ID}/records?page_size=100"
    response = requests.get(url, headers=headers)
    all_items = response.json().get('data', {}).get('items', [])

    if timestamp:
        filtered = [item for item in all_items if item.get('fields', {}).get('日期', 0) >= timestamp]
        return filtered
    return all_items


def get_daily_records_for_week(week_start_date):
    """
    获取指定周（从周一开始）的所有每日记录

    Args:
        week_start_date: 周开始的 date 对象

    Returns:
        list: 该周的每日记录列表
    """
    headers = get_headers()
    url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{APP_TOKEN}/tables/{DAILY_TABLE_ID}/records?page_size=100"
    response = requests.get(url, headers=headers)
    all_items = response.json().get('data', {}).get('items', [])

    monday_ts = int(datetime.combine(week_start_date, datetime.min.time()).timestamp() * 1000)

    filtered = []
    for item in all_items:
        date_val = item.get('fields', {}).get('日期', 0)
        if date_val >= monday_ts:
            filtered.append(item)

    return filtered


def get_daily_records_for_month(year, month):
    """
    获取指定月份的每日工作记录

    Args:
        year: 年份
        month: 月份

    Returns:
        list: 当月的每日记录列表
    """
    import calendar

    headers = get_headers()
    url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{APP_TOKEN}/tables/{DAILY_TABLE_ID}/records?page_size=100"
    response = requests.get(url, headers=headers)
    all_items = response.json().get('data', {}).get('items', [])

    # 计算本月的开始和结束时间戳
    month_start = datetime(year, month, 1)
    _, last_day = calendar.monthrange(year, month)
    month_end = datetime(year, month, last_day, 23, 59, 59)

    start_ts = int(month_start.timestamp() * 1000)
    end_ts = int(month_end.timestamp() * 1000)

    # 筛选当月记录
    filtered = []
    for item in all_items:
        date_val = item.get('fields', {}).get('日期', 0)
        if start_ts <= date_val <= end_ts:
            filtered.append(item)

    return filtered


def get_current_week_start():
    """获取当前周的开始日期（周一）"""
    today = date.today()
    monday = today - timedelta(days=today.weekday())
    return monday


def get_this_week_range():
    """获取本周时间范围字符串，如 '04月07日-04月13日'"""
    today = date.today()
    monday = today - timedelta(days=today.weekday())
    sunday = monday + timedelta(days=6)
    return f"{monday.strftime('%m月%d日')}-{sunday.strftime('%m月%d日')}"


def is_current_week(time_range):
    """判断时间范围是否是本周"""
    if not time_range:
        return False
    try:
        parts = time_range.split('-')
        if len(parts) == 2:
            start = parts[0]  # "04月07日"
            today = date.today()
            monday = today - timedelta(days=today.weekday())
            week_start = monday.strftime('%m月%d日')
            week_end = (monday + timedelta(days=6)).strftime('%m月%d日')
            expected = f"{week_start}-{week_end}"
            return time_range == expected
    except:
        pass
    return False


def is_current_month(time_range):
    """判断时间范围是否是本月"""
    if not time_range:
        return False
    today = date.today()
    current = f"{today.year}年{today.month}月"
    return current in time_range