import sys
from pathlib import Path

ROOT = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parent.parent.parent
)
VOLUME = ROOT.joinpath("Volume")
VOLUME.mkdir(exist_ok=True)
VERSION_MAJOR = 5
VERSION_MINOR = 8
VERSION_BETA = False
__VERSION__ = f"{VERSION_MAJOR}.{VERSION_MINOR}.{'beta' if VERSION_BETA else 'stable'}"
PROJECT_NAME = (
    f"DouK-Downloader V{VERSION_MAJOR}.{VERSION_MINOR} "
    f"{'Beta' if VERSION_BETA else 'Stable'}"
)

REPOSITORY = "https://github.com/holll/TikTokDownloader"
LICENCE = "GNU General Public License v3.0"
DOCUMENTATION_URL = f"{REPOSITORY}/blob/master/README.md"
RELEASES = "https://github.com/holll/TikTokDownloader/releases/latest"

DISCLAIMER_TEXT = (
    "关于 DouK-Downloader 的免责声明：\n"
    "本工具仅供个人学习和合法归档使用。使用者应自行确认数据采集、下载、保存和再分发行为符合适用法律法规及平台规则，"
    "并自行承担使用本工具产生的风险和责任。\n"
)

RETRY = 5
TIMEOUT = 10
USERAGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36"
)
IMPERSONATE = "chrome146"
REFERER = "https://www.douyin.com/?recommend=1"
PARAMS_HEADERS = {
    "Accept": "*/*",
    "Accept-Encoding": "*/*",
    "Content-Type": "text/plain;charset=UTF-8",
    "Referer": REFERER,
}
DATA_HEADERS = {
    "Accept": "*/*",
    "Accept-Encoding": "*/*",
    "Referer": REFERER,
}
DOWNLOAD_HEADERS = {
    "Accept": "*/*",
    "Range": "bytes=0-",
    "Referer": REFERER,
}
QRCODE_HEADERS = {
    "Accept": "*/*",
    "Accept-Encoding": "*/*",
    "Referer": REFERER,
}

VIDEO_INDEX = -1
IMAGE_INDEX = -1
DYNAMIC_COVER_INDEX = -1
STATIC_COVER_INDEX = -1
BLANK_PREVIEW = "static/images/blank.png"
