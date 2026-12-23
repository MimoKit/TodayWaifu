"""TodayWaifu 插件配置实例。"""

from gsuid_core.utils.plugins_config.gs_config import StringConfig

from .config_default import CONFIG_DEFAULT
from ..utils.resource.RESOURCE_PATH import MAIN_PATH

CONFIG_PATH = MAIN_PATH / "config.json"

todaywaifu_config = StringConfig("TodayWaifu", CONFIG_PATH, CONFIG_DEFAULT)
