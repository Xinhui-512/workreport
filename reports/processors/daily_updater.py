#!/usr/bin/env python3
"""
日报更新器 - 处理器
接收用户输入，更新当日工作记录到飞书日报表
"""
import os
from datetime import datetime, date
from core.feishu_client import (
    get_records,
    create_record,
    update_record,
    DAILY_TABLE_ID,
)
from core.data_models import DailyRecord


class DailyUpdater:
    """日报更新器处理器"""

    def __init__(self):
        self.cache_dir = os.path.dirname(__file__)

    def run(self, work_content: str, hours: float = None, mood: float = None, date_str: str = None):
        """
        更新当日工作记录

        Args:
            work_content: 工作内容（必填）
            hours: 工作时长（可选，默认从已有记录获取或使用 0）
            mood: 情绪值 1-10（可选，默认 5）
            date_str: 日期字符串，格式 YYYY-MM-DD（可选，默认今天）

        Returns:
            dict: 执行结果
        """
        print("=" * 50)
        print(f"日报更新器开始 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"工作内容: {work_content[:50]}...")
        print("=" * 50)

        # 解析日期
        if date_str:
            record_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        else:
            record_date = date.today()

        # 处理默认值
        if mood is None:
            mood = 5.0
        if hours is None:
            hours = 0.0

        # 查找是否已有当日记录
        existing_record = self._find_existing_record(record_date)

        if existing_record:
            # 更新现有记录
            result = self._update_existing(existing_record, work_content, hours, mood)
            print(f"更新当日记录: {result.get('msg')}")
        else:
            # 创建新记录
            result = self._create_new(record_date, work_content, hours, mood)
            print(f"创建当日记录: {result.get('msg')}")

        print("日报更新完成!")
        return result

    def _find_existing_record(self, record_date: date):
        """查找是否已有当日记录"""
        records = get_records(DAILY_TABLE_ID)
        target_ts = int(datetime.combine(record_date, datetime.min.time()).timestamp() * 1000)

        for r in records:
            date_val = r.get('fields', {}).get('日期', 0)
            if date_val == target_ts:
                return r
        return None

    def _update_existing(self, existing_record, work_content: str, hours: float, mood: float):
        """更新现有记录"""
        record_id = existing_record.get('record_id')
        fields = {
            "工作内容": work_content,
            "工作时长（小时）": hours,
            "情绪值": mood,
        }
        return update_record(DAILY_TABLE_ID, record_id, fields)

    def _create_new(self, record_date: date, work_content: str, hours: float, mood: float):
        """创建新记录"""
        fields = {
            "日期": int(datetime.combine(record_date, datetime.min.time()).timestamp() * 1000),
            "工作内容": work_content,
            "工作时长（小时）": hours,
            "情绪值": mood,
            "月份": f"{record_date.year}-{record_date.month:02d}",
        }
        return create_record(DAILY_TABLE_ID, fields)

    def get_today_record(self):
        """获取今日记录"""
        return self._find_existing_record(date.today())

    def get_records_for_date_range(self, start_date: date, end_date: date):
        """获取指定日期范围内的所有记录"""
        records = get_records(DAILY_TABLE_ID)
        start_ts = int(datetime.combine(start_date, datetime.min.time()).timestamp() * 1000)
        end_ts = int(datetime.combine(end_date, datetime.max.time()).timestamp() * 1000)

        filtered = []
        for r in records:
            date_val = r.get('fields', {}).get('日期', 0)
            if start_ts <= date_val <= end_ts:
                filtered.append(r)
        return filtered


def run(work_content: str, hours: float = None, mood: float = None, date_str: str = None):
    """便捷入口"""
    updater = DailyUpdater()
    return updater.run(work_content, hours, mood, date_str)


if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 2:
        work_content = sys.argv[1]
        hours = float(sys.argv[2]) if len(sys.argv) > 2 else None
        mood = float(sys.argv[3]) if len(sys.argv) > 3 else None
        date_str = sys.argv[4] if len(sys.argv) > 4 else None
        run(work_content, hours, mood, date_str)
    else:
        print("用法: python daily_updater.py <工作内容> [工作时长] [情绪值] [日期 YYYY-MM-DD]")
