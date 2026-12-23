"""TodayWaifu 内层入口。

`Plugins` 定义整个插件的元信息；各子模块用自己的 `SV` 声明功能区，
由 `__full__.py` 标记的嵌套加载自动导入并完成注册。
"""

from gsuid_core.sv import Plugins

Plugins(
    name="TodayWaifu",
    force_prefix=[],
    allow_empty_prefix=True,
    alias=["今日老婆抽取"],
)
