#!/usr/bin/env python3
"""
月报生成器 - 处理器
从每日工作记录读取数据，AI 整合后写入飞书月报表
"""
import os
import calendar
from datetime import datetime, date
from core.feishu_client import (
    get_daily_records_for_month,
    get_records,
    is_current_month,
    create_record,
    update_record,
    MONTHLY_TABLE_ID,
)
from core.ai_client import generate_work_summary_and_analysis
from core.data_models import MonthlyReport, DailyRecord


class MonthlyGenerator:
    """月报生成器处理器"""

    def __init__(self):
        self.cache_dir = os.path.dirname(__file__)
        self.last_sync_file = os.path.join(self.cache_dir, '.last_monthly_sync')

    def run(self, year=None, month=None):
        """
        执行月报生成

        Args:
            year: 年份，默认今年
            month: 月份，默认当月

        Returns:
            dict: 执行结果
        """
        if year is None:
            today = date.today()
            year = today.year
            month = today.month

        print("=" * 50)
        print(f"月报生成器开始 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"目标月份: {year}年{month}月")
        print("=" * 50)

        if self._is_already_synced(year, month):
            print(f"{year}年{month}月已同步过，将重新生成并更新现有记录")

        # 获取当月所有每日记录
        records = get_daily_records_for_month(year, month)
        print(f"获取到 {len(records)} 条当月每日记录")

        if not records:
            print("当月没有数据")
            return None

        # 转换为 DailyRecord 对象
        daily_records = [DailyRecord.from_feishu_record(r) for r in records]

        # 汇总数据
        aggregated = self._aggregate_records(daily_records, year, month)
        print(f"汇总结果: {aggregated.time_range}")

        # 写入或更新月报表
        result = self._write_to_feishu(aggregated, year, month)

        # 更新同步标记
        self._update_sync_time(year, month)

        print("月报生成完成!")
        return result

    def _is_already_synced(self, year, month):
        """检查是否已同步过"""
        if os.path.exists(self.last_sync_file):
            with open(self.last_sync_file, 'r') as f:
                content = f.read().strip()
                if content == f"{year}-{month:02d}":
                    return True
        return False

    def _aggregate_records(self, daily_records: list, year: int, month: int) -> MonthlyReport:
        """将每日记录汇总为月报"""
        # 构造每日工作内容文本
        daily_text = "\n".join([r.to_summary_text() for r in daily_records])

        # 时间范围
        _, last_day = calendar.monthrange(year, month)
        time_range = f"{year}年{month}月01日-{month}月{last_day}日"

        # 调用 AI 生成汇总和卡点/亮点
        summary, analysis = generate_work_summary_and_analysis(daily_text, time_range)

        # 汇总情绪和时长
        mood_summary = self._aggregate_moods(daily_records)
        hours_summary = self._aggregate_hours(daily_records)

        return MonthlyReport(
            time_range=time_range,
            summary=summary,
            mood_summary=mood_summary,
            hours_summary=hours_summary,
            analysis=analysis,
            year=year,
            month=month
        )

    def _aggregate_moods(self, daily_records: list) -> str:
        """汇总情绪数据"""
        moods = []
        for r in daily_records:
            day_str = r.date.strftime('%m月%d日')
            moods.append(f"{day_str}:{int(r.mood)}")
        return ", ".join(moods)

    def _aggregate_hours(self, daily_records: list) -> str:
        """汇总工作时长数据"""
        hours_list = []
        for r in daily_records:
            day_str = r.date.strftime('%m月%d日')
            hours_list.append(f"{day_str}:{r.hours}h")
        return ", ".join(hours_list)

    def _write_to_feishu(self, aggregated: MonthlyReport, year: int, month: int):
        """写入飞月报表"""
        # 检查是否已有当月记录
        existing_records = get_records(MONTHLY_TABLE_ID)
        current_month_record = None
        target_month = f"{year}年{month}月"

        for r in existing_records:
            fields = r.get('fields', {})
            if target_month in fields.get('时间范围', ''):
                current_month_record = r
                break

        fields = aggregated.to_feishu_fields()

        if current_month_record:
            # 更新现有记录
            record_id = current_month_record.get('record_id')
            result = update_record(MONTHLY_TABLE_ID, record_id, fields)
            print(f"更新月报记录: {result.get('msg')}")
        else:
            # 创建新记录
            result = create_record(MONTHLY_TABLE_ID, fields)
            print(f"创建月报记录: {result.get('msg')}")

        return result

    def _update_sync_time(self, year: int, month: int):
        """更新同步月份标记"""
        with open(self.last_sync_file, 'w') as f:
            f.write(f"{year}-{month:02d}")
        print(f"同步标记已更新: {year}年{month}月")


def run(year=None, month=None):
    """便捷入口"""
    generator = MonthlyGenerator()
    return generator.run(year, month)


if __name__ == "__main__":
    import sys
    if len(sys.argv) == 3:
        year, month = int(sys.argv[1]), int(sys.argv[2])
        run(year, month)
    else:
        run()
