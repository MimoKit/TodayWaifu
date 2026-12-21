"""从插件数据目录 data/TodayWaifu/images 加载、挑选并读取今日老婆图片。"""

import random
from pathlib import Path

from gsuid_core.pool import to_thread

from ..utils.resource.RESOURCE_PATH import IMAGE_PATH

IMAGE_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"})


@to_thread
def _list_image_names(directory: Path) -> list[str]:
    if not directory.is_dir():
        return []
    return sorted(item.name for item in directory.iterdir() if item.is_file() and item.suffix.lower() in IMAGE_SUFFIXES)


async def list_image_names() -> list[str]:
    """返回图片目录下所有可用图片文件名。"""
    return await _list_image_names(IMAGE_PATH)


async def pick_random_image_name() -> str | None:
    """随机挑一张图片文件名；目录为空时返回 None。"""
    names = await list_image_names()
    if not names:
        return None
    return random.choice(names)


def resolve_image_path(name: str) -> Path | None:
    """把记录里的文件名还原为图片路径，文件不存在或文件名非法时返回 None。"""
    if not name or Path(name).name != name:
        return None
    path = IMAGE_PATH / name
    if not path.is_file():
        return None
    return path


@to_thread
def _read_bytes(path: Path) -> bytes:
    return path.read_bytes()


async def read_image_bytes(path: Path) -> bytes:
    """在线程池中读取图片字节。"""
    return await _read_bytes(path)
