"""今日老婆每日抽取记录表。"""

from __future__ import annotations

import time

from sqlmodel import Field, col, select
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from gsuid_core.utils.database.startup import exec_list
from gsuid_core.utils.database.base_models import (
    BaseModel,
    with_session,
    with_read_session,
)


def _normalize_group_id(group_id: str | None) -> str:
    """统一会话标识：群聊保留群号，私聊归一化为空字符串。"""
    return group_id.strip() if group_id else ""


class DailyWaifuRecord(BaseModel, table=True):
    """每个平台用户在每个会话（私聊 / 各群）每个周期只保留一条抽取记录。"""

    __table_args__ = {"extend_existing": True}

    group_id: str = Field(default="", title="会话 ID（群号，私聊为空）", index=True)
    day: str = Field(title="抽取周期（北京时间0点刷新）", index=True)
    image_name: str = Field(title="图片文件名")
    created_at: int = Field(default=0, title="抽取时间戳")

    @classmethod
    @with_read_session
    async def get_record(
        cls,
        session: AsyncSession,
        user_id: str,
        bot_id: str,
        group_id: str | None,
        day: str,
    ) -> DailyWaifuRecord | None:
        """查询某用户某平台某会话（私聊 / 群）某周期的抽取记录。"""
        scoped_group_id = _normalize_group_id(group_id)
        stmt = (
            select(cls)
            .where(col(cls.user_id) == user_id)
            .where(col(cls.bot_id) == bot_id)
            .where(col(cls.group_id) == scoped_group_id)
            .where(col(cls.day) == day)
        )
        result = await session.execute(stmt)
        return result.scalars().first()

    @classmethod
    @with_session
    async def create_record(
        cls,
        session: AsyncSession,
        user_id: str,
        bot_id: str,
        group_id: str | None,
        day: str,
        image_name: str,
    ) -> DailyWaifuRecord:
        """写入一条会话级抽取记录。"""
        record = cls(
            user_id=user_id,
            bot_id=bot_id,
            group_id=_normalize_group_id(group_id),
            day=day,
            image_name=image_name,
            created_at=int(time.time()),
        )
        session.add(record)
        return record

    @classmethod
    @with_session
    async def update_image(
        cls,
        session: AsyncSession,
        user_id: str,
        bot_id: str,
        group_id: str | None,
        day: str,
        image_name: str,
    ) -> None:
        """图片被删除后替换当前会话当天记录中的图片。"""
        scoped_group_id = _normalize_group_id(group_id)
        stmt = (
            update(cls)
            .where(col(cls.user_id) == user_id)
            .where(col(cls.bot_id) == bot_id)
            .where(col(cls.group_id) == scoped_group_id)
            .where(col(cls.day) == day)
            .values(image_name=image_name)
        )
        await session.execute(stmt)


# 为已部署的旧表自动补齐 group_id 列（私聊及旧记录默认为空字符串）。
exec_list.extend(
    [
        "ALTER TABLE dailywaifurecord ADD COLUMN group_id TEXT DEFAULT ''",
    ]
)
