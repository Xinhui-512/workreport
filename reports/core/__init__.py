#!/usr/bin/env python3
"""
core 模块 - 公共组件
"""
from .feishu_client import (
    get_access_token,
    get_headers,
    get_records,
    get_record_by_id,
    create_record,
    update_record,
    delete_record,
    find_records_by_field,
    get_daily_records_since,
    get_daily_records_for_week,
    get_daily_records_for_month,
    get_current_week_start,
    get_this_week_range,
    is_current_week,
    is_current_month,
    DAILY_TABLE_ID,
    WEEKLY_TABLE_ID,
    MONTHLY_TABLE_ID,
)
from .ai_client import (
    call_ai,
    generate_work_summary_and_analysis,
    parse_ai_result,
)
from .data_models import (
    DailyRecord,
    WeeklyReport,
    MonthlyReport,
    ReportCard,
)

__all__ = [
    # feishu_client
    'get_access_token', 'get_headers', 'get_records', 'get_record_by_id',
    'create_record', 'update_record', 'delete_record', 'find_records_by_field',
    'get_daily_records_since', 'get_daily_records_for_week', 'get_daily_records_for_month',
    'get_current_week_start', 'get_this_week_range', 'is_current_week', 'is_current_month',
    'DAILY_TABLE_ID', 'WEEKLY_TABLE_ID', 'MONTHLY_TABLE_ID',
    # ai_client
    'call_ai', 'generate_work_summary_and_analysis', 'parse_ai_result',
    # data_models
    'DailyRecord', 'WeeklyReport', 'MonthlyReport', 'ReportCard',
]