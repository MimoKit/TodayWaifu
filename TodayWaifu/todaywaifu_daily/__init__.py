"""今日老婆触发器：每人每个周期抽一次，重复触发返回之前的结果。"""

import asyncio

from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.models import Event
from gsuid_core.segment import MessageSegment

from . import remote_sync as remote_sync
from .period import current_period
from .image_pool import (
    read_image_bytes,
    resolve_image_path,
    get_image_display_name,
    pick_random_image_name,
)
from ..todaywaifu_config import (
    DAILY_WIFE_TEXT_TEMPLATE_KEY,
    DEFAULT_DAILY_WIFE_TEXT_TEMPLATE,
    todaywaifu_config,
)
from ..utils.database.models import DailyWaifuRecord

waifu_sv = SV("今日老婆抽取", pm=6)

_draw_lock = asyncio.Lock()
_EMPTY_LIBRARY_TIP = "今日老婆图片库为空，请先往插件 data/TodayWaifu/images 目录中放入图片。"


def _render_waifu_caption(image_name: str) -> str:
    """按配置模板渲染今日老婆文案，替换 {name} 变量为图片文件名（不含扩展名）。"""
    template_item = todaywaifu_config.get_config(DAILY_WIFE_TEXT_TEMPLATE_KEY)
    raw_template = template_item.data
    template = raw_template if isinstance(raw_template, str) else DEFAULT_DAILY_WIFE_TEXT_TEMPLATE
    waifu_name = get_image_display_name(image_name)
    return template.replace("{name}", waifu_name).strip()


async def _get_or_draw(
    user_id: str,
    bot_id: str,
    group_id: str | None,
    day: str,
) -> DailyWaifuRecord | None:
    """获取当前会话当天记录；没有记录时随机抽一张并写入。"""
    existing = await DailyWaifuRecord.get_record(user_id, bot_id, group_id, day)
    if existing is not None:
        return existing
    image_name = await pick_random_image_name()
    if image_name is None:
        return None
    return await DailyWaifuRecord.create_record(user_id, bot_id, group_id, day, image_name)


async def _load_record_image(record: DailyWaifuRecord) -> tuple[str, bytes] | None:
    """读取记录对应图片及实际文件名；图片已被删除时重抽一张并更新记录。"""
    path = resolve_image_path(record.image_name)
    if path is not None:
        return record.image_name, await read_image_bytes(path)

    image_name = await pick_random_image_name()
    if image_name is None:
        return None
    new_path = resolve_image_path(image_name)
    if new_path is None:
        return None
    await DailyWaifuRecord.update_image(
        record.user_id,
        record.bot_id,
        record.group_id,
        record.day,
        image_name,
    )
    return image_name, await read_image_bytes(new_path)


@waifu_sv.on_fullmatch("今日老婆", block=True)
async def on_today_waifu(bot: Bot, ev: Event) -> None:
    day = current_period()
    async with _draw_lock:
        record = await _get_or_draw(ev.user_id, ev.bot_id, ev.group_id, day)
        if record is None:
            await bot.send(_EMPTY_LIBRARY_TIP)
            return
        loaded = await _load_record_image(record)
        if loaded is None:
            await bot.send(_EMPTY_LIBRARY_TIP)
            return
        image_name, image = loaded
    caption = _render_waifu_caption(image_name)
    is_group = bool(ev.group_id and ev.group_id.strip())
    segments = []
    if is_group:
        segments.append(MessageSegment.at(ev.user_id))
    if caption:
        text_prefix = "\n" if is_group else ""
        segments.append(MessageSegment.text(f"{text_prefix}{caption}\n"))
    segments.append(MessageSegment.image(image))
    await bot.send(segments)
