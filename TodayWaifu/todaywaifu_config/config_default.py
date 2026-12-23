"""TodayWaifu 默认配置定义。"""

from gsuid_core.utils.plugins_config.models import GSC, GsStrConfig

DAILY_WIFE_TEXT_TEMPLATE_KEY = "DailyWifeTextTemplate"
DEFAULT_DAILY_WIFE_TEXT_TEMPLATE = "你今天老婆是{name}"

CONFIG_DEFAULT: dict[str, GSC] = {
    DAILY_WIFE_TEXT_TEMPLATE_KEY: GsStrConfig(
        title="今日老婆文案模板",
        desc="发送今日老婆图片时附带的文案模板，可用变量：{name}（单图取文件名去扩展名，普通子文件夹取文件夹名，预置游戏目录取角色子文件夹名）。留空则不发送文案。",
        data=DEFAULT_DAILY_WIFE_TEXT_TEMPLATE,
    ),
}
