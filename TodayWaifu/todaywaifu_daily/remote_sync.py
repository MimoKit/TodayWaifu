"""启动时从下载站增量同步游戏目录下所有有图片的角色。

创建完预置目录后，扫描下载站对应游戏目录（如 `鸣潮/`）下的全部角色子目录：
- 远程空目录静默跳过
- 本地已存在的非空文件直接跳过，不重复下载
- 每成功下载一张图片输出一条日志，结束时输出汇总日志
- 先写临时文件（权限 0o644）再原子替换，避免中断留下损坏文件
"""

from __future__ import annotations

import os
import asyncio
import tempfile
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import quote, unquote, urljoin

import httpx

from gsuid_core.pool import to_thread
from gsuid_core.logger import logger
from gsuid_core.server import on_core_start

from .image_pool import IMAGE_SUFFIXES
from ..utils.resource.RESOURCE_PATH import IMAGE_PATH, ensure_preset_role_dirs

REMOTE_BASE_URL = "https://res.xlinxc.cn/files/"
SYNC_GAMES: tuple[str, ...] = ("鸣潮",)
HTTP_TIMEOUT_SECONDS = 30.0
MAX_LISTING_DEPTH = 4
MAX_CONCURRENT_DOWNLOADS = 4


class _AutoIndexLinkParser(HTMLParser):
    """提取 Nginx autoindex 页面中的 <a href="..."> 链接。"""

    def __init__(self) -> None:
        super().__init__()
        self.hrefs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != "a":
            return
        for key, value in attrs:
            if key.lower() == "href" and value is not None:
                self.hrefs.append(value)
                break


def _parse_autoindex_hrefs(html: str) -> list[str]:
    parser = _AutoIndexLinkParser()
    parser.feed(html)
    return parser.hrefs


def _is_valid_relative_segment(name: str) -> bool:
    if not name or name in (".", ".."):
        return False
    if name.startswith(".") or "/" in name or "\\" in name:
        return False
    return True


def _resolve_safe_dest(role_dir: Path, rel_path: str) -> Path | None:
    rel = Path(rel_path)
    if rel.is_absolute() or ".." in rel.parts:
        return None
    if any(part.startswith(".") for part in rel.parts):
        return None
    root_resolved = role_dir.resolve()
    dest = (role_dir / rel).resolve()
    if not dest.is_relative_to(root_resolved):
        return None
    return dest


@to_thread
def _write_file_atomic(dest: Path, data: bytes) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".download_", suffix=".tmp", dir=dest.parent)
    with os.fdopen(fd, "wb") as handle:
        handle.write(data)
    os.chmod(tmp_name, 0o644)
    os.replace(tmp_name, dest)


async def _collect_remote_role_dirs(
    client: httpx.AsyncClient,
    game_url: str,
) -> list[tuple[str, str]]:
    """读取游戏目录下的所有角色子目录，返回 `(角色名, 子目录 URL)` 列表。"""
    response = await client.get(game_url)
    response.raise_for_status()
    role_dirs: list[tuple[str, str]] = []
    for href in _parse_autoindex_hrefs(response.text):
        if href in ("../", "./") or href.startswith(("/", "?", "#")):
            continue
        if "://" in href or not href.endswith("/"):
            continue
        decoded_name = unquote(href[:-1])
        if not _is_valid_relative_segment(decoded_name):
            continue
        role_dirs.append((decoded_name, urljoin(game_url, href)))
    return role_dirs


async def _collect_remote_images(
    client: httpx.AsyncClient,
    dir_url: str,
    prefix: str = "",
    depth: int = 0,
    visited: set[str] | None = None,
) -> list[tuple[str, str]]:
    """递归收集远程目录中的 `(相对路径, 下载 URL)` 列表。"""
    if depth > MAX_LISTING_DEPTH:
        return []
    seen = visited if visited is not None else set()
    if dir_url in seen:
        return []
    seen.add(dir_url)

    response = await client.get(dir_url)
    response.raise_for_status()
    results: list[tuple[str, str]] = []
    for href in _parse_autoindex_hrefs(response.text):
        if href in ("../", "./") or href.startswith(("/", "?", "#")):
            continue
        if "://" in href:
            continue
        is_dir = href.endswith("/")
        raw_name = href[:-1] if is_dir else href
        decoded_name = unquote(raw_name)
        if not _is_valid_relative_segment(decoded_name):
            continue
        rel_path = f"{prefix}{decoded_name}"
        full_url = urljoin(dir_url, href)
        if is_dir:
            nested = await _collect_remote_images(
                client,
                full_url,
                prefix=f"{rel_path}/",
                depth=depth + 1,
                visited=seen,
            )
            results.extend(nested)
        elif Path(decoded_name).suffix.lower() in IMAGE_SUFFIXES:
            results.append((rel_path, full_url))
    return results


async def _download_one_image(
    client: httpx.AsyncClient,
    semaphore: asyncio.Semaphore,
    game: str,
    role: str,
    rel_path: str,
    file_url: str,
    dest: Path,
) -> bool:
    """受信号量限制下载单张图片并原子落盘；成功返回 True。"""
    async with semaphore:
        try:
            file_resp = await client.get(file_url)
            file_resp.raise_for_status()
            content = file_resp.content
            if not content:
                logger.warning(f"[TodayWaifu] 下载内容为空，已跳过: {game}/{role}/{rel_path}")
                return False
            await _write_file_atomic(dest, content)
            logger.info(f"[TodayWaifu] 已下载图片: {game}/{role}/{rel_path} ({len(content) / 1024:.1f} KB)")
            return True
        except httpx.HTTPError as exc:
            logger.warning(f"[TodayWaifu] 下载图片失败: {game}/{role}/{rel_path} ({exc})")
            return False


async def _sync_game(
    client: httpx.AsyncClient,
    semaphore: asyncio.Semaphore,
    image_root: Path,
    base_url: str,
    game: str,
) -> tuple[int, int, int]:
    """扫描并同步某个游戏目录下所有有图片的角色，返回 `(新下载数, 跳过数, 失败数)`。"""
    game_url = f"{base_url.rstrip('/')}/{quote(game)}/"
    try:
        role_dirs = await _collect_remote_role_dirs(client, game_url)
    except httpx.HTTPError as exc:
        logger.warning(f"[TodayWaifu] 读取下载站游戏目录失败 {game}: {exc}")
        return 0, 0, 1

    async def _scan_role(role: str, role_url: str) -> tuple[str, list[tuple[str, str]] | None]:
        async with semaphore:
            try:
                items = await _collect_remote_images(client, role_url)
                return role, items
            except httpx.HTTPError as exc:
                logger.warning(f"[TodayWaifu] 读取下载站角色目录失败 {game}/{role}: {exc}")
                return role, None

    scanned = await asyncio.gather(*(_scan_role(role, role_url) for role, role_url in role_dirs))

    roles_with_images = 0
    skipped = 0
    scan_failed = 0
    pending: list[tuple[str, str, str, Path]] = []

    for role, items in scanned:
        if items is None:
            scan_failed += 1
            continue
        if not items:
            continue
        roles_with_images += 1
        role_dir = image_root / game / role
        role_dir.mkdir(parents=True, exist_ok=True)
        for rel_path, file_url in items:
            dest = _resolve_safe_dest(role_dir, rel_path)
            if dest is None:
                continue
            if dest.is_file() and dest.stat().st_size > 0:
                skipped += 1
                continue
            pending.append((role, rel_path, file_url, dest))

    results = await asyncio.gather(
        *(
            _download_one_image(client, semaphore, game, role, rel_path, file_url, dest)
            for role, rel_path, file_url, dest in pending
        )
    )
    downloaded = sum(1 for ok in results if ok)
    failed = scan_failed + (len(results) - downloaded)

    logger.info(
        f"[TodayWaifu] {game} 图片同步完成：检查 {len(role_dirs)} 个角色（{roles_with_images} 个有图），"
        f"新下载 {downloaded} 张，跳过已存在 {skipped} 张，失败 {failed} 张"
    )
    return downloaded, skipped, failed


async def sync_preset_images(
    image_root: Path = IMAGE_PATH,
    base_url: str = REMOTE_BASE_URL,
    games: tuple[str, ...] = SYNC_GAMES,
) -> tuple[int, int, int]:
    """创建预置目录后，从下载站增量同步指定游戏下所有有图片的角色。"""
    ensure_preset_role_dirs(image_root)
    logger.info(f"[TodayWaifu] 开始扫描下载站图片（游戏：{', '.join(games)}）...")

    semaphore = asyncio.Semaphore(MAX_CONCURRENT_DOWNLOADS)
    total_downloaded = 0
    total_skipped = 0
    total_failed = 0
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS, follow_redirects=True) as client:
        for game in games:
            dl, sk, fa = await _sync_game(client, semaphore, image_root, base_url, game)
            total_downloaded += dl
            total_skipped += sk
            total_failed += fa
    return total_downloaded, total_skipped, total_failed


@on_core_start
async def _sync_preset_images_on_start() -> None:
    await sync_preset_images()
