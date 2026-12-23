"""TodayWaifu 资源路径与预置角色目录。

运行时数据目录位于 gsuid_core/data/TodayWaifu/，
图片放在其中的 images/ 子目录，启动时自动创建预置的游戏/角色空目录。
"""

from pathlib import Path

from gsuid_core.data_store import get_res_path

MAIN_PATH: Path = get_res_path("TodayWaifu")
IMAGE_PATH: Path = MAIN_PATH / "images"

PRESET_GAME_ROLES: dict[str, tuple[str, ...]] = {
    "鸣潮": (
        "散华",
        "白芷",
        "折枝",
        "釉瑚",
        "珂莱塔",
        "绯雪",
        "洛瑟菈",
        "穗穗",
        "炽霞",
        "安可",
        "长离",
        "露帕",
        "嘉贝莉娜",
        "莫宁",
        "爱弥斯",
        "达妮娅",
        "吟霖",
        "今汐",
        "奥古斯塔",
        "卜灵",
        "丽贝卡",
        "心",
        "锁暝",
        "秧秧",
        "鉴心",
        "夏空",
        "卡提希娅",
        "尤诺",
        "西格莉卡",
        "清宵",
        "维里奈",
        "灯灯",
        "守岸人",
        "菲比",
        "赞妮",
        "千咲",
        "琳奈",
        "露西",
        "莉莉",
        "桃祈",
        "丹瑾",
        "椿",
        "洛可可",
        "坎特蕾拉",
        "弗洛洛",
        "秧秧·玄翎",
        "安娜",
    ),
}


def ensure_preset_role_dirs(image_root: Path = IMAGE_PATH) -> None:
    """确保图片根目录与预置的游戏/角色子目录存在。"""
    image_root.mkdir(parents=True, exist_ok=True)
    for game, roles in PRESET_GAME_ROLES.items():
        game_dir = image_root / game
        game_dir.mkdir(parents=True, exist_ok=True)
        for role in roles:
            (game_dir / role).mkdir(parents=True, exist_ok=True)


ensure_preset_role_dirs()
