"""今日老婆触发器：每人每个周期抽一次，重复触发返回之前的结果。"""

import asyncio

from gsuid_core.sv import SV
from gsuid_core.bot import Bot
from gsuid_core.models import Event
from gsuid_core.segment import MessageSegment

from .period import current_period
from .image_pool import (
    read_image_bytes,
    resolve_image_path,
    pick_random_image_name,
)
from ..utils.database.models import DailyWaifuRecord

waifu_sv = SV("今日老婆抽取", pm=6)

_draw_lock = asyncio.Lock()
_EMPTY_LIBRARY_TIP = "今日老婆图片库为空，请先往插件 data/TodayWaifu/images 目录中放入图片。"


async def _get_or_draw(
    user_id: str,
    bot_id: str,
    day: str,
) -> DailyWaifuRecord | None:
    """获取当天记录；没有记录时随机抽一张并写入。"""
    existing = await DailyWaifuRecord.get_record(user_id, bot_id, day)
    if existing is not None:
        return existing
    image_name = await pick_random_image_name()
    if image_name is None:
        return None
    return await DailyWaifuRecord.create_record(user_id, bot_id, day, image_name)


async def _load_record_image(record: DailyWaifuRecord) -> bytes | None:
    """读取记录对应图片；图片已被删除时重抽一张并更新记录。"""
    path = resolve_image_path(record.image_name)
    if path is not None:
        return await read_image_bytes(path)

    image_name = await pick_random_image_name()
    if image_name is None:
        return None
    new_path = resolve_image_path(image_name)
    if new_path is None:
        return None
    await DailyWaifuRecord.update_image(
        record.user_id,
        record.bot_id,
        record.day,
        image_name,
    )
    return await read_image_bytes(new_path)


@waifu_sv.on_fullmatch("今日老婆", block=True)
async def on_today_waifu(bot: Bot, ev: Event) -> None:
    day = current_period()
    async with _draw_lock:
        record = await _get_or_draw(ev.user_id, ev.bot_id, day)
        if record is None:
            await bot.send(_EMPTY_LIBRARY_TIP)
            return
        image = await _load_record_image(record)
        if image is None:
            await bot.send(_EMPTY_LIBRARY_TIP)
            return
    await bot.send([MessageSegment.at(ev.user_id), MessageSegment.image(image)])
