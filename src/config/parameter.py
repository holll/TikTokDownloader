from pathlib import Path
from typing import TYPE_CHECKING, Type

from curl_cffi.requests import AsyncSession

from ..custom import DATA_HEADERS, DOWNLOAD_HEADERS, IMPERSONATE, PARAMS_HEADERS, VOLUME
from ..encrypt import DouYinParams
from ..record import BaseLogger, LoggerManager
from ..tools import Cleaner, create_client, cookie_dict_to_str, cookie_str_to_dict, get_ua_sync

if TYPE_CHECKING:
    from ..manager import DownloadRecorder
    from ..tools import ColorfulConsole
    from .settings import Settings

__all__ = ["Parameter"]


class Parameter:
    """精简版运行参数：只负责抖音主页采集、签名和媒体下载。"""

    CLEANER = Cleaner()

    def __init__(
        self,
        settings: "Settings",
        logger: Type[BaseLogger | LoggerManager] = BaseLogger,
        console: "ColorfulConsole" = None,
        cookie: dict | str = "",
        root: str = "",
        accounts_urls: list[dict] | None = None,
        name_format: str = "create_time type nickname desc",
        desc_length: int = 64,
        name_length: int = 128,
        date_format: str = "%Y-%m-%d %H.%M.%S",
        split: str = "-",
        folder_mode: bool = False,
        dynamic_cover: bool = False,
        static_cover: bool = False,
        proxy: str | None = None,
        download: bool = True,
        max_size: int = 0,
        chunk: int = 1024 * 1024 * 2,
        max_retry: int = 5,
        max_pages: int = 0,
        original_quality: bool = False,
        browser_info: dict | None = None,
        timeout: int | float = 10,
        recorder: "DownloadRecorder" = None,
        **kwargs,
    ):
        self.settings = settings
        self.console = console
        self.logger = logger(VOLUME, console)
        self.logger.run()
        self.recorder = recorder
        self.douyin_params = DouYinParams()
        self.ms_token = ""
        self.preview = ""
        self.headers = DATA_HEADERS | {"x-tt-argus": "1"}
        self.headers_download = DOWNLOAD_HEADERS.copy()
        self.headers_params = PARAMS_HEADERS.copy()
        self.accounts_urls = [self._namespace_url(item) for item in (accounts_urls or [])]
        self.cookie_dict, self.cookie_str = self._check_cookie(cookie)
        self.cookie_state = bool(self.cookie_dict or self.cookie_str)
        self.root = self._check_root(root)
        self.name_format = self._check_name_format(name_format)
        self.desc_length = max(int(desc_length or 64), 1)
        self.name_length = max(int(name_length or 128), 1)
        self.truncate = max(int(kwargs.pop("truncate", 50) or 50), 1)
        self.date_format = date_format or "%Y-%m-%d %H.%M.%S"
        self.split = split or "-"
        self.folder_mode = bool(folder_mode)
        self.dynamic_cover = bool(dynamic_cover)
        self.static_cover = bool(static_cover)
        self.proxy = proxy or None
        self.download = bool(download)
        self.max_size = max(int(max_size or 0), 0)
        self.chunk = max(int(chunk or 1), 1)
        self.timeout = timeout or 10
        self.max_retry = max(int(max_retry or 1), 1)
        self.max_pages = int(max_pages or 0)
        self.original_quality = bool(original_quality)
        self.impersonate = (browser_info or {}).get("impersonate", IMPERSONATE)
        self.user_agent = get_ua_sync(self.impersonate)
        self.browser_info = browser_info or {}
        self.cache = VOLUME.joinpath("Cache")
        self.cache.mkdir(parents=True, exist_ok=True)
        self.client: AsyncSession = create_client(
            timeout=self.timeout,
            proxy=self.proxy,
            impersonate=self.impersonate,
        )
        self.set_headers_cookie()
        self._ensure_folders()

    def _namespace_url(self, item: dict):
        from types import SimpleNamespace

        if isinstance(item, dict):
            enabled = item.get("enable", True)
            if enabled and item.get("tab", "post") not in ("", "post"):
                self.logger.warning("已跳过旧配置中的非发布作品账号；精简版只下载主页发布作品。")
                enabled = False
            return SimpleNamespace(
                mark=item.get("mark", ""),
                url=item.get("url", ""),
                earliest=item.get("earliest", ""),
                latest=item.get("latest", ""),
                enable=enabled,
            )
        return item

    @staticmethod
    def _check_cookie(cookie: dict | str) -> tuple[dict, str]:
        if isinstance(cookie, dict):
            return cookie, cookie_dict_to_str(cookie)
        if isinstance(cookie, str):
            return cookie_str_to_dict(cookie), cookie
        return {}, ""

    @staticmethod
    def _check_root(root: str) -> Path:
        path = Path(root) if root else VOLUME.joinpath("Download")
        path.mkdir(parents=True, exist_ok=True)
        return path

    @staticmethod
    def _check_name_format(value: str) -> list[str]:
        allowed = {"id", "desc", "create_time", "nickname", "uid", "mark", "type"}
        values = [item for item in (value or "").split() if item in allowed]
        return values or ["create_time", "type", "nickname", "desc"]

    def set_headers_cookie(self) -> None:
        if self.cookie_str:
            self.headers["Cookie"] = self.cookie_str
            self.headers_download["Cookie"] = self.cookie_str
            self.headers_params["Cookie"] = self.cookie_str
        if (uifid := self.cookie_dict.get("uifid")):
            self.headers["uifid"] = uifid
            self.headers_params["uifid"] = uifid

    def _ensure_folders(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        self.cache.mkdir(parents=True, exist_ok=True)

    async def update_params(self) -> None:
        return None

    async def close_client(self) -> None:
        await self.client.close()

    def close(self) -> None:
        return None
