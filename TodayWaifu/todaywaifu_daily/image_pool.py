"""从插件数据目录 data/TodayWaifu/images 加载、挑选并读取今日老婆图片。

同时支持三种组织方式：
- 单图：data/TodayWaifu/images/角色名.jpg（以文件名去扩展名作为老婆名）
- 角色子文件夹：data/TodayWaifu/images/角色名/任意文件名.jpg（以顶级子文件夹名作为老婆名）
- 预置游戏/角色子文件夹：data/TodayWaifu/images/鸣潮/角色名/任意文件名.jpg（以角色子文件夹名作为老婆名）
"""

import secrets
from pathlib import Path

from gsuid_core.pool import to_thread

from ..utils.resource.RESOURCE_PATH import IMAGE_PATH, PRESET_GAME_ROLES

IMAGE_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"})


def _iter_folder_images(root: Path, root_resolved: Path, folder: Path) -> list[str]:
    """收集子文件夹内所有可用图片相对于图片根目录的 POSIX 路径。"""
    results: list[str] = []
    for item in folder.rglob("*"):
        if not item.is_file():
            continue
        if any(part.startswith(".") for part in item.relative_to(root).parts):
            continue
        if item.suffix.lower() not in IMAGE_SUFFIXES:
            continue
        if not item.resolve().is_relative_to(root_resolved):
            continue
        results.append(item.relative_to(root).as_posix())
    return sorted(results)


def get_image_display_name(name: str) -> str:
    """提取角色名称：预置游戏目录取二级角色名，普通子文件夹取顶级目录名，根级图片取文件名（去扩展名）。"""
    rel = Path(name)
    if len(rel.parts) == 1:
        return rel.stem
    if rel.parts[0] in PRESET_GAME_ROLES:
        if len(rel.parts) == 2:
            return rel.stem
        return rel.parts[1]
    return rel.parts[0]


@to_thread
def _collect_role_pools(directory: Path) -> dict[str, list[str]]:
    """扫描图片根目录，按角色名归类为 {角色名: [相对路径, ...]}。"""
    if not directory.is_dir():
        return {}
    root_resolved = directory.resolve()
    pools: dict[str, list[str]] = {}
    for entry in sorted(directory.iterdir(), key=lambda p: p.name):
        if entry.name.startswith("."):
            continue
        if entry.is_file() and entry.suffix.lower() in IMAGE_SUFFIXES:
            if not entry.resolve().is_relative_to(root_resolved):
                continue
            rel_paths = [entry.name]
        elif entry.is_dir():
            if not entry.resolve().is_relative_to(root_resolved):
                continue
            rel_paths = _iter_folder_images(directory, root_resolved, entry)
        else:
            continue
        for rel_path in rel_paths:
            role_name = get_image_display_name(rel_path)
            if role_name not in pools:
                pools[role_name] = []
            pools[role_name].append(rel_path)
    return pools


async def list_image_names() -> list[str]:
    """返回图片目录下所有可用图片的相对路径列表。"""
    pools = await _collect_role_pools(IMAGE_PATH)
    names: list[str] = []
    for items in pools.values():
        names.extend(items)
    return sorted(names)


async def pick_random_image_name() -> str | None:
    """两阶段真随机挑选图片：先等概率选角色池，再在池内等概率选一张图片。"""
    pools = await _collect_role_pools(IMAGE_PATH)
    if not pools:
        return None
    role_names = list(pools.keys())
    selected_role = secrets.choice(role_names)
    return secrets.choice(pools[selected_role])


def resolve_image_path(name: str) -> Path | None:
    """把记录里的相对路径还原为图片路径；越界、非法或文件不存在时返回 None。"""
    if not name:
        return None
    rel = Path(name)
    if rel.is_absolute() or ".." in rel.parts:
        return None
    root = IMAGE_PATH.resolve()
    candidate = (IMAGE_PATH / rel).resolve()
    if not candidate.is_relative_to(root):
        return None
    if not candidate.is_file() or candidate.suffix.lower() not in IMAGE_SUFFIXES:
        return None
    return candidate


@to_thread
def _read_bytes(path: Path) -> bytes:
    return path.read_bytes()


async def read_image_bytes(path: Path) -> bytes:
    """在线程池中读取图片字节。"""
    return await _read_bytes(path)
