from __future__ import annotations

import json
from pathlib import Path

from gsuid_core.data_store import get_res_path
from gsuid_core.utils.plugins_config.gs_config import StringConfig

from .config_default import CONFIG_DEFAULT, QQ_BOT_CONFIG_DEFAULT, APPEARANCE_CONFIG_DEFAULT
from .official_gallery import (
    LEGACY_GALLERY_HOSTS,
    OFFICIAL_GALLERY_HOST,
    DEFAULT_GALLERY_BASE_URL,
)

# 配置须落在 GsCore data 目录而非插件目录：插件目录在升级、重装时会被整体覆盖，
# 配置若随代码存放将随升级丢失，故以 data 目录为唯一持久化位置。
CONFIG_PATH = get_res_path('TodayWaifu') / 'config.json'

# 旧版本曾将 config.json 写在插件目录内，此处做一次性搬运以承接老用户的既有配置。
# 仅当旧文件存在且新位置尚无配置时复制：新位置已有文件说明用户在当前版本下改过配置，
# 覆盖会造成新配置丢失。迁移失败（如 data 目录不可写）不得阻断插件加载，故吞掉
# OSError，代价是旧配置不再迁移。
_LEGACY_CONFIG_PATH = Path(__file__).parent / 'config.json'
if _LEGACY_CONFIG_PATH.is_file() and not CONFIG_PATH.is_file():
    try:
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        CONFIG_PATH.write_bytes(_LEGACY_CONFIG_PATH.read_bytes())
    except OSError:
        pass

# 历史遗留的配置键：图库地址已收敛到统一的 DailyWifeApiUrl，插件自建的各类白名单也已退役
# （权限统一交由对应 SV 服务配置管理）。保留它们只会让控制台暴露失效选项，故集中列出以便统一清除。
_LEGACY_KEYS_TO_REMOVE = [
    'DailyWifeGalleryApiUrl',
    'DailyWifeNormalGalleryApiUrl',
    'DailyWifeNormalEnabled',
    'DailyWifeNormalTextTemplate',
    'DailyWifeLoliApiUrl',
    'DailyShotaGalleryApiUrl',
    'DailyWifePgrGalleryApiUrl',
    'DailyWifeRandomGalleryApiUrl',
    '_DividerAssignWife',
    'DailyWifeImageUploadWhitelist',
    'DailyWifeAssignWhitelist',
    'DailyWifeSpecifyWhitelist',
]

# 清理必须在配置实例化之前针对底层 JSON 文件执行：StringConfig 以文件内容初始化各配置
# 项，文件里若仍有这些键，旧值会被载入并在后续回写时继续保留，删除对控制面板与运行时
# 都会失效。异常时不中断加载，代价是本次清理未生效（下次启动会重试）。
if CONFIG_PATH.is_file():
    try:
        _raw_data = json.loads(CONFIG_PATH.read_text(encoding='utf-8'))
        _raw_changed = False
        # 开启过普通老婆的部署可能把专用端点直接填进了通用地址。
        # 还原为同一图库的根地址，交由各玩法拼接自己的路径。
        _enabled = _raw_data.get('DailyWifeNormalEnabled')
        if isinstance(_enabled, dict):
            _enabled = _enabled.get('data')
        if str(_enabled).lower() in ('true', '1'):
            _entry = _raw_data.get('DailyWifeApiUrl')
            _url = _entry.get('data') if isinstance(_entry, dict) else _entry
            if isinstance(_url, str) and _url.strip().rstrip('/').endswith('/api/ceshi/roles'):
                _base = _url.strip().rstrip('/').removesuffix('/api/ceshi/roles')
                if isinstance(_entry, dict):
                    _entry['data'] = _base
                else:
                    _raw_data['DailyWifeApiUrl'] = _base
                _raw_changed = True
        for _k in _LEGACY_KEYS_TO_REMOVE:
            if _k in _raw_data:
                del _raw_data[_k]
                _raw_changed = True
        if _raw_changed:
            CONFIG_PATH.write_text(json.dumps(_raw_data, ensure_ascii=False, indent=4), encoding='utf-8')
    except Exception:
        pass

DailyWifeConfig = StringConfig(
    'TodayWaifu',
    CONFIG_PATH,
    CONFIG_DEFAULT,
)

_FORCED_URL_MIGRATION_MARKER = CONFIG_PATH.parent / '.remote_urls_v4_migrated'
_FORCED_REMOTE_URLS = {
    'DailyWifeApiUrl': DEFAULT_GALLERY_BASE_URL,
}
# v4 起图库 API 并入主域名的 /v1 前缀。旧官方域名指向的接口已停用，必须强制改写，
# 否则升级用户会一直请求失效接口。旧域名通过 official_gallery.LEGACY_GALLERY_HOSTS
# 配置，域名变更时用环境变量追加，不在代码里散落硬编码；第三方自建图库保持原样。
_LEGACY_OFFICIAL_HOSTS = set(LEGACY_GALLERY_HOSTS) | {OFFICIAL_GALLERY_HOST}
if not _FORCED_URL_MIGRATION_MARKER.is_file():
    # 旧键需在实例化之后再清一次：StringConfig 会把文件中的键载入 config 映射，并可能
    # 按默认值补全条目，只清理文件覆盖不到该路径。
    for _k in _LEGACY_KEYS_TO_REMOVE:
        if _k in DailyWifeConfig.config:
            del DailyWifeConfig.config[_k]
    for _key, _url in _FORCED_REMOTE_URLS.items():
        if _key in DailyWifeConfig.config:
            _config_item = DailyWifeConfig.config[_key]
            _current = str(_config_item.data or '').strip()
            _rewrite = not _current
            if _current:
                try:
                    from urllib.parse import urlparse as _urlparse
                    _host = (
                        _urlparse(_current if '://' in _current else 'https://' + _current).hostname or ''
                    ).lower()
                except Exception:
                    _host = ''
                _rewrite = _host in _LEGACY_OFFICIAL_HOSTS
            if _rewrite:
                _config_item.data = _url
    DailyWifeConfig.write_config()
    try:
        # 标记文件记录本次强制迁移已执行，使迁移严格幂等：后续启动不再重复清除旧键，
        # 也不会再次改写用户此后填入的地址。
        for _old_marker_name in ('.remote_urls_v2_migrated', '.remote_urls_v3_migrated'):
            _old_marker = CONFIG_PATH.parent / _old_marker_name
            if _old_marker.is_file():
                _old_marker.unlink()
        _FORCED_URL_MIGRATION_MARKER.touch()
    except OSError:
        pass

# 外观项（图片上传、帮助行数）单独建实例并写入独立文件：它们在 WebConsole 上作为
# 「今日老婆外观配置」独立页面展示，与 'TodayWaifu' 页面的文本配置分开维护，避免
# 图片组件与文本项挤在同一页面并共用同一份 json 文件。
DailyWifeShowConfig = StringConfig(
    '今日老婆外观配置',
    get_res_path('TodayWaifu') / 'show_config.json',
    APPEARANCE_CONFIG_DEFAULT,
)

# QQ 官方机器人配置同样独立成页（控制台第 3 页「QQ机器人配置」）：它只服务官方机器人
# 这一条发送链路，与普通功能配置的关注点不同，混在同一页会让总开关与图床密钥淹没在
# 大量业务开关中。独立文件也避免密钥随业务配置一起被导出或备份。
QQ_BOT_CONFIG_PATH = get_res_path('TodayWaifu') / 'qq_bot_config.json'

# 已废弃的腾讯云 COS 图床键：结果图改由 QQ 开放平台的「素材管理」托管，不再需要自建
# 图床。这些键已从 QQ_BOT_CONFIG_DEFAULT 移除，但老用户的 qq_bot_config.json 里仍会
# 留着它们（含明文密钥），故在实例化之前直接从文件里清掉。
#
# 分组标题（_DividerQqBotCos）也要一并删除：它已不在默认表里，但 StringConfig 会把
# 文件里的遗留键原样载入并回写，控制台上会留下一个空标题，而其下的配置项早已消失。
_LEGACY_QQ_BOT_KEYS = [
    '_DividerQqBotCos',
    'DailyWifeQqBotCosRegion',
    'DailyWifeQqBotCosBucket',
    'DailyWifeQqBotCosSecretId',
    'DailyWifeQqBotCosSecretKey',
    'DailyWifeQqBotCosPathPrefix',
    'DailyWifeQqBotCosSignExpired',
]


def _purge_legacy_qq_bot_keys(path: Path) -> None:
    """删除配置文件里的废弃键。

    配置项自带「启用素材图床」开关，旧部署可能只开了它而 COS 密钥留着不用；留着不仅
    污染控制台，还把已泄露的密钥继续留在磁盘上。清理失败不阻断加载（下次启动重试）。
    """
    if not path.is_file():
        return
    try:
        raw = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return
    if not isinstance(raw, dict):
        return
    changed = False
    for key in _LEGACY_QQ_BOT_KEYS:
        if key in raw:
            del raw[key]
            changed = True
    if not changed:
        return
    try:
        path.write_text(json.dumps(raw, ensure_ascii=False, indent=4), encoding='utf-8')
    except OSError:
        pass


_purge_legacy_qq_bot_keys(QQ_BOT_CONFIG_PATH)

DailyWifeQqBotConfig = StringConfig(
    'QQ机器人配置',
    QQ_BOT_CONFIG_PATH,
    QQ_BOT_CONFIG_DEFAULT,
)

# 以目录链接（Windows Junction 等）方式加载插件时，Path.resolve() 会跟踪到真实路径，
# 使 plugin_name 的自动推导失败；此处显式回填，确保 WebConsole 能把配置页归属到本插件。
DailyWifeConfig.plugin_name = 'TodayWaifu'
DailyWifeShowConfig.plugin_name = 'TodayWaifu'
DailyWifeQqBotConfig.plugin_name = 'TodayWaifu'
