#!/usr/bin/env python3
"""
周报生成器 - 处理器
从每日工作记录读取数据，AI 整合后写入飞书周报表
"""
import os
from datetime import datetime, date, timedelta
from core.feishu_client import (
    get_daily_records_for_week,
    get_records,
    get_current_week_start,
    get_this_week_range,
    is_current_week,
    create_record,
    update_record,
    WEEKLY_TABLE_ID,
)
from core.ai_client import generate_work_summary_and_analysis
from core.data_models import WeeklyReport, DailyRecord


class WeeklyGenerator:
    """周报生成器处理器"""

    def __init__(self):
        self.cache_dir = os.path.dirname(__file__)
        self.last_sync_file = os.path.join(self.cache_dir, '.last_daily_sync')

    def run(self, week_start_date=None):
        """
        执行周报生成

        Args:
            week_start_date: 可选，指定周的开始日期（周一），默认本周

        Returns:
            dict: 执行结果
        """
        print("=" * 50)
        print(f"周报生成器开始 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 50)

        # 确定周开始日期
        if week_start_date is None:
            week_start_date = get_current_week_start()

        # 获取本周所有每日记录
        records = get_daily_records_for_week(week_start_date)
        print(f"本周共 {len(records)} 条每日记录")

        if not records:
            print("没有数据，跳过")
            return None

        # 转换为 DailyRecord 对象
        daily_records = [DailyRecord.from_feishu_record(r) for r in records]

        # 汇总数据
        aggregated = self._aggregate_records(daily_records)
        print(f"汇总结果: {aggregated.time_range}")

        # 写入或更新周报表
        result = self._write_to_feishu(aggregated)

        # 更新同步时间
        self._update_sync_time(records)

        print("周报生成完成!")
        return result

    def _aggregate_records(self, daily_records: list) -> WeeklyReport:
        """将每日记录汇总为周报"""
        # 构造每日工作内容文本
        daily_text = "\n".join([r.to_summary_text() for r in daily_records])

        # 时间范围
        time_range = get_this_week_range()

        # 调用 AI 生成汇总和卡点/亮点
        summary, analysis = generate_work_summary_and_analysis(daily_text, time_range)

        # 汇总情绪和时长
        mood_summary = self._aggregate_moods(daily_records)
        hours_summary = self._aggregate_hours(daily_records)

        return WeeklyReport(
            time_range=time_range,
            summary=summary,
            mood_summary=mood_summary,
            hours_summary=hours_summary,
            analysis=analysis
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

    def _write_to_feishu(self, aggregated: WeeklyReport):
        """写入飞书周报表"""
        # 检查是否已有本周记录
        existing_records = get_records(WEEKLY_TABLE_ID)
        current_week_record = None

        for r in existing_records:
            fields = r.get('fields', {})
            if is_current_week(fields.get('时间范围', '')):
                current_week_record = r
                break

        fields = aggregated.to_feishu_fields()

        if current_week_record:
            # 更新现有记录
            record_id = current_week_record.get('record_id')
            result = update_record(WEEKLY_TABLE_ID, record_id, fields)
            print(f"更新周报记录: {result.get('msg')}")
        else:
            # 创建新记录
            result = create_record(WEEKLY_TABLE_ID, fields)
            print(f"创建周报记录: {result.get('msg')}")

        return result

    def _update_sync_time(self, records: list):
        """更新同步时间戳"""
        latest_date = max(r.get('fields', {}).get('日期', 0) for r in records)
        if latest_date:
            with open(self.last_sync_file, 'w') as f:
                f.write(str(latest_date))
            print(f"同步时间已更新: {datetime.fromtimestamp(latest_date/1000).strftime('%Y-%m-%d %H:%M:%S')}")


def run():
    """便捷入口"""
    generator = WeeklyGenerator()
    return generator.run()


if __name__ == "__main__":
    run()
