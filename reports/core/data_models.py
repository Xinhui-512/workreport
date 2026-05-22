#!/usr/bin/env python3
"""
数据结构定义 - 公共模块
定义日报、周报、月报的数据结构
"""
from dataclasses import dataclass, field
from typing import List, Optional, Dict
from datetime import date


@dataclass
class DailyRecord:
    """每日工作记录"""
    record_id: str
    date: date
    work_content: str
    hours: float
    mood: float
    month: str  # 月份标识，如 "2026-04"

    @classmethod
    def from_feishu_record(cls, record: dict) -> 'DailyRecord':
        """从飞书记录创建 DailyRecord"""
        fields = record.get('fields', {})
        date_val = fields.get('日期', 0)

        if date_val:
            from datetime import datetime
            dt = datetime.fromtimestamp(date_val / 1000)
            record_date = dt.date()
        else:
            record_date = date.today()

        return cls(
            record_id=record.get('record_id', ''),
            date=record_date,
            work_content=fields.get('工作内容', ''),
            hours=float(fields.get('工作时长（小时）', 0) or 0),
            mood=float(fields.get('情绪值', 5) or 5),
            month=f"{record_date.year}-{record_date.month:02d}"
        )

    def to_summary_text(self) -> str:
        """转换为摘要文本"""
        day_str = self.date.strftime('%m月%d日')
        return f"{day_str}: {self.work_content} (时长:{self.hours}h, 情绪:{int(self.mood)})"


@dataclass
class WeeklyReport:
    """周报数据"""
    time_range: str  # 时间范围，如 "04月07日-04月13日"
    summary: str  # 本周工作内容汇总
    mood_summary: str  # 情绪起伏汇总，如 "04月07日:6, 04月08日:7"
    hours_summary: str  # 工作时长汇总，如 "04月07日:7h, 04月08日:5h"
    analysis: str  # 潜在卡点/亮点
    record_id: Optional[str] = None  # 飞书记录 ID（如果已存在）

    def to_feishu_fields(self) -> dict:
        """转换为飞书写入的字段格式"""
        return {
            "时间范围": self.time_range,
            "本周工作内容汇总": self.summary,
            "情绪起伏汇总": self.mood_summary,
            "工作时长汇总": self.hours_summary,
            "潜在卡点/亮点": self.analysis
        }


@dataclass
class MonthlyReport:
    """月报数据"""
    time_range: str  # 时间范围，如 "2026年04月01日-04月30日"
    summary: str  # 本月工作内容汇总
    mood_summary: str  # 情绪起伏汇总
    hours_summary: str  # 工作时长汇总
    analysis: str  # 潜在卡点/亮点
    year: int
    month: int
    record_id: Optional[str] = None  # 飞书记录 ID（如果已存在）

    def to_feishu_fields(self) -> dict:
        """转换为飞书写入的字段格式"""
        return {
            "时间范围": self.time_range,
            "本月工作内容汇总": self.summary,
            "情绪起伏汇总": self.mood_summary,
            "工作时长汇总": self.hours_summary,
            "潜在卡点/亮点": self.analysis
        }


@dataclass
class ReportCard:
    """用于前端展示的报告卡片数据"""
    id: str
    type: str  # "weekly" or "monthly"
    title: str
    date_range: str
    hours: float
    theme: str  # CSS 主题类名
    keywords: List[str] = field(default_factory=list)
    summary: List[str] = field(default_factory=list)
    chart_data: List[Dict] = field(default_factory=list)
    blockers: str = ""
    highlights: str = ""

    @classmethod
    def from_weekly(cls, fields: dict, record_id: str) -> 'ReportCard':
        """从飞书周报字段创建 ReportCard"""
        return cls._build(fields, record_id, 'weekly')

    @classmethod
    def from_monthly(cls, fields: dict, record_id: str) -> 'ReportCard':
        """从飞书月报字段创建 ReportCard"""
        time_range = fields.get('时间范围', '')
        # 从时间范围提取 year 和 month
        # 支持 "2026年04月01日-04月30日" 或 "4月01日-4月30日" 格式
        import re
        match = re.match(r'(?:(\d{4})年)?(\d{1,2})月', time_range)
        year = int(match.group(1)) if match and match.group(1) else date.today().year
        month = int(match.group(2)) if match else 1
        return cls._build(fields, record_id, 'monthly', year=year, month=month)

    @classmethod
    def _build(cls, fields: dict, record_id: str, report_type: str, year: int = None, month: int = None) -> 'ReportCard':
        """构建 ReportCard"""
        time_range = fields.get('时间范围', '')
        mood_str = fields.get('情绪起伏汇总', '')
        hours_str = fields.get('工作时长汇总', '')

        if report_type == 'weekly':
            work_content = fields.get('本周工作内容汇总', '')
        else:
            work_content = fields.get('本月工作内容汇总', '')

        analysis = fields.get('潜在卡点/亮点', '')

        # 解析情绪和时长
        moods, hours = parse_mood_hours(mood_str, hours_str)
        total_hours = sum(hours.values())

        # 解析卡点和亮点
        blockers, highlights = parse_analysis(analysis)

        # 生成图表数据
        chart_data = build_chart_data(time_range, moods, hours, year=year, month=month)

        # 提取关键词
        keywords = extract_keywords(work_content)

        # 解析工作内容
        summary = parse_work_content(work_content)

        # 获取标题
        if report_type == 'weekly':
            week_num = extract_week_number(time_range)
            title = f"第{week_num}周工作简报" if week_num else "周报"
        else:
            month_name = extract_month_name(time_range)
            title_year = year or date.today().year
            title = f"{title_year}年{month_name}工作月报"

        return cls(
            id=f"{report_type[0]}_{record_id}",
            type=report_type,
            title=title,
            date_range=time_range,
            hours=total_hours,
            theme=get_theme(time_range),
            keywords=keywords,
            summary=summary,
            chart_data=chart_data,
            blockers=blockers,
            highlights=highlights
        )


# === 辅助函数 ===

def parse_mood_hours(mood_str: str, hours_str: str):
    """解析情绪和时长数据"""
    import re
    moods = {}
    hours = {}

    def normalize_key(key):
        """标准化日期 key 为 'm月d日' 格式"""
        m = re.match(r'(\d{1,2})月(\d{1,2})日', key)
        if m:
            return f"{int(m.group(1))}月{int(m.group(2))}日"
        return key

    if mood_str:
        for item in mood_str.split(', '):
            if ':' in item:
                date_part = item.split(':')[0].strip()
                mood_val = item.split(':')[1].strip()
                moods[normalize_key(date_part)] = float(mood_val) if mood_val else 5

    if hours_str:
        for item in hours_str.split(', '):
            if ':' in item:
                date_part = item.split(':')[0].strip()
                hours_val = item.split(':')[1].strip().replace('h', '')
                hours[normalize_key(date_part)] = float(hours_val) if hours_val else 0

    return moods, hours


def parse_analysis(analysis: str):
    """解析卡点和亮点"""
    blockers = ''
    highlights = ''

    if not analysis:
        return '无明显卡点', '持续推进中'

    # 先清理掉可能有的"卡点："和"亮点："前缀
    analysis = analysis.strip()

    # 如果卡点和亮点都是空的或者placeholder，返回默认值
    placeholder_patterns = ['暂无', '无明显', '无重大', '持续推进', '待分析', '暂无明显']

    # 尝试多种分割方式
    if '卡点：' in analysis and '亮点：' in analysis:
        parts = analysis.split('亮点：')
        if len(parts) > 1:
            highlight_part = parts[1].strip()
            highlights = clean_analysis_text(highlight_part)
        blocker_part = analysis.split('卡点：')[1].split('亮点：')[0].strip()
        blockers = clean_analysis_text(blocker_part)
    elif '卡点:' in analysis and '亮点:' in analysis:
        parts = analysis.split('亮点:')
        if len(parts) > 1:
            highlight_part = parts[1].strip()
            highlights = clean_analysis_text(highlight_part)
        blocker_part = analysis.split('卡点:')[1].split('亮点:')[0].strip()
        blockers = clean_analysis_text(blocker_part)
    elif '卡点：' in analysis:
        blocker_part = analysis.split('卡点：')[1].strip()
        blockers = clean_analysis_text(blocker_part)
    elif '卡点:' in analysis:
        blocker_part = analysis.split('卡点:')[1].strip()
        blockers = clean_analysis_text(blocker_part)
    elif '亮点：' in analysis:
        highlight_part = analysis.split('亮点：')[1].strip()
        highlights = clean_analysis_text(highlight_part)
    elif '亮点:' in analysis:
        highlight_part = analysis.split('亮点:')[1].strip()
        highlights = clean_analysis_text(highlight_part)

    # 检查是否需要默认值
    if not blockers or len(blockers) < 5 or any(p in blockers for p in placeholder_patterns):
        blockers = blockers if blockers and len(blockers) > 4 else '无明显卡点'
    if not highlights or len(highlights) < 5 or any(p in highlights for p in placeholder_patterns):
        highlights = highlights if highlights and len(highlights) > 4 else '持续推进中'

    return blockers, highlights


def clean_analysis_text(text: str) -> str:
    """清理分析文本：去掉开头的冒号和空白"""
    if not text:
        return text
    text = text.strip()
    text = text.lstrip('：:')
    return text


def build_chart_data(time_range: str, moods: dict, hours: dict, year: int = None, month: int = None) -> list:
    """根据时间范围和数据分析构建图表数据"""
    import re
    import calendar

    chart_data = []

    # 检查是否是月报格式
    # 月报格式：时间范围必须是完整月份（如 "4月01日-4月30日" 或 "2026年04月01日-04月30日"）
    # 即结束日期是该月最后一天
    import calendar
    month_pattern = re.match(r'(?:\d{4}年)?(\d{1,2})月(\d{1,2})日-(\d{1,2})月(\d{1,2})日', time_range)
    is_monthly_report = False
    if month_pattern:
        start_month, start_day, end_month, end_day = month_pattern.groups()
        start_month, start_day, end_month, end_day = int(start_month), int(start_day), int(end_month), int(end_day)
        if start_month == end_month:
            _, last_day = calendar.monthrange(year or date.today().year, start_month)
            if end_day == last_day and start_day == 1:
                is_monthly_report = True

    if is_monthly_report and year and month:
        # 月报：生成该月所有日期，确保没有记录的日期也显示为0
        _, last_day = calendar.monthrange(year, month)
        for d in range(1, last_day + 1):
            date_str = f"{month}月{d}日"
            chart_data.append({
                'label': date_str,  # 格式 "4月1日"（日无前导零）
                'hours': hours.get(date_str, 0),
                'mood': moods.get(date_str, 5)
            })
        return chart_data

    # 解析时间范围（非月报格式）
    month_days = re.findall(r'(\d{2})月(\d{1,2})日', time_range)

    if len(month_days) == 2 and month_days[0][0] != month_days[1][0]:
        # 跨月情况（如 03月30日-04月05日）
        start_month, start_day = month_days[0]
        end_month, end_day = month_days[1]

        # 前半个区段（从 start_day 到月末）
        _, last_day_of_month = calendar.monthrange(2000 + int(start_month), int(start_month))
        for d in range(int(start_day), last_day_of_month + 1):
            date_str = f"{int(start_month)}月{d}日"
            chart_data.append({
                'label': f'{d}日',
                'hours': hours.get(date_str, 0),
                'mood': moods.get(date_str, 5),
                '_month': int(start_month)
            })

        # 后半个区段（从1到 end_day）
        for d in range(1, int(end_day) + 1):
            date_str = f"{int(end_month)}月{d}日"
            chart_data.append({
                'label': f'{d}日',
                'hours': hours.get(date_str, 0),
                'mood': moods.get(date_str, 5),
                '_month': int(end_month)
            })
    elif month_days:
        # 单月情况
        month = month_days[0][0]
        start_day = int(month_days[0][1])

        if len(month_days) >= 2:
            end_day = int(month_days[1][1])
        else:
            end_match = re.search(r'-(\d{1,2})日', time_range)
            end_day = int(end_match.group(1)) if end_match else start_day + 6

        for d in range(start_day, end_day + 1):
            date_str = f"{int(month)}月{d}日"  # 不使用前导零，与normalize_key格式一致
            chart_data.append({
                'label': f'{d}日',
                'hours': hours.get(date_str, 0),
                'mood': moods.get(date_str, 5),
                '_month': int(month)  # 存储月份信息用于跨月匹配
            })
    else:
        # 从 moods/hours 中提取所有有数据的日期
        all_dates = set(list(moods.keys()) + list(hours.keys()))
        for date_str in sorted(all_dates):
            day = date_str.replace('月', '').replace('日', '')
            chart_data.append({
                'label': f'{int(day)}日',
                'hours': hours.get(date_str, 0),
                'mood': moods.get(date_str, 5)
            })

    return chart_data


def extract_keywords(content: str) -> list:
    """从工作内容中提取关键词"""
    if not content:
        return ['工作']

    lines = content.strip().split('\n')
    keywords = []

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # 提取 "1. 工作名称：" 冒号前的部分作为关键词
        if line[0].isdigit():
            parts = line.split('. ', 1)
            if len(parts) > 1:
                line = parts[1]

        # 取冒号前的部分作为关键词
        if '：' in line:
            keyword = line.split('：')[0].strip()
        elif ':' in line:
            keyword = line.split(':')[0].strip()
        else:
            keyword = line.strip()

        if keyword and len(keyword) < 20:
            keywords.append(keyword)

    return keywords[:5] if keywords else ['工作']


def parse_work_content(content: str) -> list:
    """解析工作内容为列表"""
    if not content:
        return ['暂无工作记录']

    lines = content.strip().split('\n')
    result = []
    for line in lines:
        line = line.strip()
        if line:
            # 移除数字编号（如 "1. "）
            if line[0].isdigit():
                parts = line.split('. ', 1)
                if len(parts) > 1:
                    line = parts[1]
            result.append(line)
    return result[:6] if result else ['暂无工作记录']


def extract_week_number(time_range: str) -> str:
    """从时间范围提取周数"""
    week_map = {
        '03月16日': '12',
        '03月23日': '13',
        '03月30日': '14',
        '04月06日': '15',
        '04月13日': '16',
        '04月20日': '17',
        '04月27日': '18',
        '05月04日': '19',
    }
    for key, week in week_map.items():
        if key in time_range:
            return week
    return ''


def extract_month_name(time_range: str) -> str:
    """从时间范围提取月份名"""
    import re
    match = re.search(r'(\d{1,2})月', time_range)
    if match:
        month_num = int(match.group(1))
        return f"{month_num}月"
    return '未知'


def get_theme(time_range: str) -> str:
    """根据月份获取主题"""
    if '03月' in time_range:
        return 'theme-mar'
    elif '04月' in time_range:
        return 'theme-apr'
    elif '05月' in time_range:
        return 'theme-may'
    return 'theme-apr'
