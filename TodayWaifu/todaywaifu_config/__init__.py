"""TodayWaifu 插件配置导出。"""

from .config_default import (
    CONFIG_DEFAULT,
    DAILY_WIFE_TEXT_TEMPLATE_KEY,
    DEFAULT_DAILY_WIFE_TEXT_TEMPLATE,
)
from .todaywaifu_config import CONFIG_PATH, todaywaifu_config

__all__ = [
    "CONFIG_DEFAULT",
    "CONFIG_PATH",
    "DAILY_WIFE_TEXT_TEMPLATE_KEY",
    "DEFAULT_DAILY_WIFE_TEXT_TEMPLATE",
    "todaywaifu_config",
]
