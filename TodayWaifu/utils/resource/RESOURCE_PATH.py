"""TodayWaifu 资源路径。

运行时数据目录位于 gsuid_core/data/TodayWaifu/，
图片放在其中的 images/ 子目录。
"""

from pathlib import Path

from gsuid_core.data_store import get_res_path

MAIN_PATH: Path = get_res_path("TodayWaifu")
IMAGE_PATH: Path = MAIN_PATH / "images"

for _path in (IMAGE_PATH, MAIN_PATH):
    _path.mkdir(parents=True, exist_ok=True)
