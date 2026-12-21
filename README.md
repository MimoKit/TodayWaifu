# TodayWaifu

<p align="center">
  <a href="https://github.com/MimoKit/TodayWaifu"><img src="./ICON.png" width="160" alt="TodayWaifu ICON"></a>
</p>

<h1 align="center">TodayWaifu</h1>
<h4 align="center">✨ 基于 GsCore 框架的多游戏「今日老婆」娱乐插件 ✨</h4>

<p align="center">当前版本：<code>v0.0.1</code></p>

<div align="center">
  <a href="https://github.com/Genshin-bots/gsuid_core">早柚核心</a> &nbsp;·&nbsp;
  <a href="https://blog.xlinxc.cn/posts/botplugin/todaywaifu-plugin-intro">详细文档</a> &nbsp;·&nbsp;
  <a href="https://qm.qq.com/q/FZilW5Ehmm">交流Q群</a> &nbsp;·&nbsp;
  <a href="https://github.com/MimoKit/TodayWaifu/issues">问题反馈</a>
</div>


<br/>

> 详细配置与使用指南请查阅：[TodayWaifu 完整使用指南与配置手册](https://blog.xlinxc.cn/posts/botplugin/todaywaifu-plugin-intro)

<br/>

## 丨安装提醒

> 本插件是 [早柚核心 (gsuid_core)](https://github.com/Genshin-bots/gsuid_core) 的扩展插件，须先完成 GsCore 框架部署方可使用。首次安装后需重启 GsCore 才能完全生效

> [!TIP]
> 插件正在快速迭代新功能，使用中如遇问题或有改进建议，欢迎反馈。 [Issue](https://github.com/MimoKit/TodayWaifu/issues)，或加入[交流群](https://qm.qq.com/q/FZilW5Ehmm)讨论。

<br/>

## 丨安装步骤

- 前提：已部署 [gsuid_core](https://github.com/Genshin-bots/gsuid_core)。
- 将本仓库克隆至 GsCore 插件目录，随后重启：

```bash
cd gsuid_core/gsuid_core/plugins
git clone https://github.com/MimoKit/TodayWaifu
```

也可以向机器人发送：

```text
core安装插件TodayWaifu
```

重启 GsCore 后，框架会按 `pyproject.toml` 安装插件依赖，包括 Markdown 与素材上传所用的 [qqbot-md-sdk](https://github.com/MimoKit/qgbot)。

## 丨快速上手

安装完成后，在聊天窗口发送以下指令即可获取完整的可视化帮助图：

```text
今日老婆帮助
```

本仓库不包含角色图片。首次安装使用 `local` 时，请将角色图片放入插件的 data 目录
（可在 `DailyWifeCustomRolePilePath` 配置自己的角色图片目录）；没有本地图片时，可将对应来源改为
`gallery`，并填写下方的图库访问令牌。

### 图库访问令牌

图库的**列表接口与图片本身均要求鉴权**，必须在控制台填写
`DailyWifeGalleryToken`，否则拉取列表和下载图片都会返回 403。

令牌请进 QQ 交流群 [1041664919](https://qm.qq.com/q/FZilW5Ehmm) 获取，
或前往 [今日老婆令牌控制台](https://twf.xlinxc.cn) 自助申请；留空则不携带令牌。无论通过哪种方式申请，
均需加入该交流群，未加群者不予审核。

> [!WARNING]
> 远程图库模式会从线上接口拉取并发送图片。部分图片可能存在风控风险，请自行评估是否启用；因使用远程图库产生的任何风险由部署者自行承担。

<br/>
