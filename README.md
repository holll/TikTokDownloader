# DouK-Downloader

抖音用户主页作品采集与归档工具。当前版本只负责从抖音用户主页获取公开作品，并下载视频、图集以及可选的静态/动态封面；同时在用户目录保存精简的 `profile.json`，供后续归档展示程序读取。

## 当前范围

- 抖音用户主页分页采集（`/aweme/v1/web/aweme/post/`）
- 抖音用户资料采集（`/aweme/v1/web/user/profile/other/`）
- 视频和图集下载
- 可选静态封面、动态封面下载
- 日期筛选、代理、断点续传、跳过已下载文件
- SQLite 下载记录
- 固定目录格式：`UID{uid}_{nickname}_发布作品/`
- 用户资料文件：`profile.json`

以下功能已从精简版移除：TikTok、直播下载、ffmpeg、收藏、喜欢、合集、搜索、热榜、评论采集、音乐单独下载、Excel/CSV 导出、剪贴板读取或监听、GUI、Web API/WebUI，以及浏览器 Cookie 自动读取。

## 环境

从源码运行需要 **Python 3.11 或更新版本**。Debian 12 自带的 Python 3.11 可以直接使用；无需升级或替换系统解释器。若尚未安装虚拟环境组件，先运行 `sudo apt install python3-venv`（以 root 登录时省略 `sudo`）。在项目目录执行：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

请将依赖装在虚拟环境中，避免 Debian 12 的系统 Python 因 PEP 668 拒绝安装。

## 运行

Linux/macOS 可运行 `./start.sh`，脚本优先使用 `.venv`，也兼容已有的 `venv`。也可以不经脚本直接运行：

```bash
.venv/bin/python main.py
```

把 UTF-8 编码的 `url.txt` 放在 `start.sh` 同一目录，每行一个抖音用户主页链接。脚本会跳过空行，按顺序逐个处理；单个主页处理失败会记录并继续。使用文件时，以该列表为准，不再跑 `accounts_urls`。没有 `url.txt` 时按下方配置或交互方式运行；有文件但没有链接时会报错。不再写入 `urlsave.csv`。

不用脚本也可显式指定列表：`.venv/bin/python main.py --url-file url.txt`。

首次运行会在 `Volume/settings.json` 生成配置文件，媒体默认保存在 `Volume/Download/`。请在配置文件中手动填写 Cookie，并在 `accounts_urls` 中填写用户主页链接。旧配置中的非发布作品条目会跳过；如需下载该账号的发布作品，请移除旧 `tab` 字段。

```json
{
    "accounts_urls": [
        {
            "mark": "",
            "url": "https://www.douyin.com/user/sec_user_id",
            "earliest": "",
            "latest": "",
            "enable": true
        }
    ],
    "cookie": "sessionid=...; ..."
}
```

也可以不配置账号，直接在终端输入用户主页链接；输入 `Q` 退出。

## 归档格式

每个用户目录会写入：

```text
UID123_昵称_发布作品/
├── profile.json
├── YYYY-MM-DD HH.MM.SS-视频-昵称-描述.mp4
├── YYYY-MM-DD HH.MM.SS-图集-昵称-描述_1.jpg
├── YYYY-MM-DD HH.MM.SS-视频-昵称-描述.cover.jpeg  # 可选静态封面
├── YYYY-MM-DD HH.MM.SS-视频-昵称-描述.motion.webp  # 可选动态封面
└── ...
```

`profile.json` 只暴露展示所需字段，包括 `uid`、`sec_uid`、`nickname`、`signature`、`avatar_url`、粉丝/关注/获赞数、作品数、主页 URL 和抓取时间。写入采用临时文件加原子替换，避免展示端读到半截文件。

## 设计边界

抖音请求、Cookie、签名和媒体下载仍由 Python 端负责；归档展示程序可以只扫描媒体目录和 `profile.json`，不需要直接访问抖音接口，也不应与本项目共享 SQLite 数据库。

HTML 端把 `--volume-dir` 指向本项目的 `root`（默认 `Volume/Download/`），也就是 `UID…_发布作品/` 的上一级。联用时请保留默认的 `date_format`、`name_format`、`split` 和 `folder_mode: false`。两个项目使用各自的 SQLite 文件。

本项目使用 `curl-cffi` 保持浏览器 TLS/HTTP 行为兼容。不要将网络客户端直接替换为标准库 HTTP 客户端，否则可能导致接口返回空数据或触发风控。

## 许可证

GPL-3.0。使用者应自行确认数据采集、下载、保存和再分发行为符合适用法律法规及平台规则。
