"""今日老婆抽取周期：以北京时间每天 00:00（凌晨 12 点）为界刷新。

服务器时区可能是 UTC 或其他时区，这里统一换算到 UTC+8 计算，
不依赖服务器本地时间。
"""

from datetime import datetime, timezone, timedelta

BEIJING_TZ = timezone(timedelta(hours=8), name="Asia/Shanghai")


def beijing_now() -> datetime:
    """当前北京时间（带时区）。"""
    return datetime.now(BEIJING_TZ)


def current_period(now: datetime | None = None) -> str:
    """返回当前抽取周期日期（YYYY-MM-DD），按北京时间凌晨 00:00 切换。"""
    moment = beijing_now() if now is None else now
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=BEIJING_TZ)
    else:
        moment = moment.astimezone(BEIJING_TZ)
    return moment.date().isoformat()
