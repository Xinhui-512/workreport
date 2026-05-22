#!/usr/bin/env python3
"""
主调度器 - 大脑
根据用户指令或定时事件调用对应的处理器
"""
import sys
import os
from datetime import datetime, date

# 添加父目录到路径，以便导入 processors
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from processors.daily_updater import DailyUpdater
from processors.weekly_generator import WeeklyGenerator
from processors.monthly_generator import MonthlyGenerator


class Scheduler:
    """
    主调度器

    根据触发条件分发任务到对应的处理器：
    - "写日报" / "更新日报" → DailyUpdater
    - "生成周报" → WeeklyGenerator
    - "生成月报" → MonthlyGenerator
    - 定时触发（每周日22:00）→ 相应处理器
    """

    def dispatch(self, command: str, **kwargs):
        """
        根据指令分发任务

        Args:
            command: 用户指令或触发类型
            **kwargs: 额外参数

        Returns:
            执行结果
        """
        command = command.lower().strip()

        if self._is_daily_command(command):
            return self._handle_daily(**kwargs)
        elif self._is_weekly_command(command):
            return self._handle_weekly()
        elif self._is_monthly_command(command):
            return self._handle_monthly()
        else:
            print(f"未知指令: {command}")
            return None

    def _is_daily_command(self, command: str) -> bool:
        """判断是否为日报相关指令"""
        keywords = ['写日报', '更新日报', '日报', 'daily']
        return any(kw in command for kw in keywords)

    def _is_weekly_command(self, command: str) -> bool:
        """判断是否为周报相关指令"""
        keywords = ['周报', '生成周报', 'weekly']
        return any(kw in command for kw in keywords)

    def _is_monthly_command(self, command: str) -> bool:
        """判断是否为月报相关指令"""
        keywords = ['月报', '生成月报', 'monthly']
        return any(kw in command for kw in keywords)

    def _handle_daily(self, **kwargs) -> dict:
        """处理日报更新"""
        updater = DailyUpdater()
        return updater.run(
            work_content=kwargs.get('work_content', ''),
            hours=kwargs.get('hours'),
            mood=kwargs.get('mood'),
            date_str=kwargs.get('date_str')
        )

    def _handle_weekly(self) -> dict:
        """处理周报生成"""
        generator = WeeklyGenerator()
        return generator.run()

    def _handle_monthly(self, year=None, month=None) -> dict:
        """处理月报生成"""
        generator = MonthlyGenerator()
        return generator.run(year, month)

    def run_scheduled_weekly(self):
        """定时任务：每周日22:00生成周报"""
        print("定时任务触发：生成周报")
        return self._handle_weekly()

    def run_scheduled_monthly(self):
        """定时任务：每月最后一天22:00生成月报"""
        print("定时任务触发：生成月报")
        today = date.today()
        # 检查是否是当月最后一天
        import calendar
        _, last_day = calendar.monthrange(today.year, today.month)
        if today.day == last_day:
            return self._handle_monthly(today.year, today.month)
        else:
            print(f"今日不是月末（{today.day}/{last_day}），跳过")
            return None


def main():
    """命令行入口"""
    if len(sys.argv) < 2:
        print("用法: python scheduler.py <指令> [参数...]")
        print("示例:")
        print("  python scheduler.py '生成周报'")
        print("  python scheduler.py '生成月报'")
        print("  python scheduler.py '写日报' 'AI编程学习3节课' 5 7")
        print("")
        print("定时任务:")
        print("  python scheduler.py --scheduled-weekly")
        print("  python scheduler.py --scheduled-monthly")
        return

    scheduler = Scheduler()
    command = sys.argv[1]

    if command == '--scheduled-weekly':
        scheduler.run_scheduled_weekly()
    elif command == '--scheduled-monthly':
        scheduler.run_scheduled_monthly()
    elif command == '写日报' or command == '更新日报':
        # 格式: python scheduler.py '写日报' '工作内容' [时长] [情绪] [日期]
        work_content = sys.argv[2] if len(sys.argv) > 2 else ''
        hours = float(sys.argv[3]) if len(sys.argv) > 3 else None
        mood = float(sys.argv[4]) if len(sys.argv) > 4 else None
        date_str = sys.argv[5] if len(sys.argv) > 5 else None
        scheduler.dispatch(command, work_content=work_content, hours=hours, mood=mood, date_str=date_str)
    else:
        scheduler.dispatch(command)


if __name__ == "__main__":
    main()