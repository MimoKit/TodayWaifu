"""今日老婆每日抽取记录表。"""

from __future__ import annotations

import time

from sqlmodel import Field, col, select
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from gsuid_core.utils.database.base_models import (
    BaseModel,
    with_session,
    with_read_session,
)


class DailyWaifuRecord(BaseModel, table=True):
    """每个平台用户每个周期只保留一条抽取记录。"""

    __table_args__ = {"extend_existing": True}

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
        day: str,
    ) -> DailyWaifuRecord | None:
        """查询某用户某平台某周期的抽取记录。"""
        stmt = (
            select(cls).where(col(cls.user_id) == user_id).where(col(cls.bot_id) == bot_id).where(col(cls.day) == day)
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
        day: str,
        image_name: str,
    ) -> DailyWaifuRecord:
        """写入一条抽取记录。"""
        record = cls(
            user_id=user_id,
            bot_id=bot_id,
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
        day: str,
        image_name: str,
    ) -> None:
        """图片被删除后替换当天记录中的图片。"""
        stmt = (
            update(cls)
            .where(col(cls.user_id) == user_id)
            .where(col(cls.bot_id) == bot_id)
            .where(col(cls.day) == day)
            .values(image_name=image_name)
        )
        await session.execute(stmt)
