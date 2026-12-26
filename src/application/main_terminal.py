from datetime import date
from json import dump
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import time
from types import SimpleNamespace

from ..custom import suspend
from ..downloader import Downloader
from ..extract import Extractor
from ..interface import API, Account, User
from ..link import Extractor as LinkExtractor
from ..tools import DownloaderError, choose
from ..translation import _

__all__ = ["TikTok"]


class _NoopRecord:
    field_keys = ()

    async def save(self, values):
        return None


class TikTok:
    """精简终端：仅采集抖音用户主页作品并下载媒体。"""

    def __init__(self, parameter, database=None, server_mode: bool = False):
        self.parameter = parameter
        self.database = database
        self.console = parameter.console
        self.logger = parameter.logger
        API.init_progress_object(server_mode)
        self.links = LinkExtractor(parameter)
        self.downloader = Downloader(parameter, server_mode)
        self.extractor = Extractor(parameter)
        self.accounts = parameter.accounts_urls
        self.running = True

    async def run(self, urls: list[str] | None = None) -> bool:
        if urls is not None:
            accounts = [SimpleNamespace(url=url) for url in urls]
        else:
            accounts = [
                item for item in self.accounts
                if getattr(item, "enable", True) and getattr(item, "url", "")
            ]
        if accounts:
            return await self._process_configured(accounts)
        if urls is None:
            await self._interactive()
            return True
        return False

    async def _interactive(self):
        while self.running:
            url = self.console.input("请输入抖音用户主页链接（输入 Q 退出）：").strip()
            if not url or url.upper() == "Q":
                self.running = False
                return
            await self._process_url(url)

    async def _process_configured(self, accounts) -> bool:
        ok = True
        for index, item in enumerate(accounts, start=1):
            if not await self._process_url(
                item.url,
                mark=getattr(item, "mark", ""),
                earliest=getattr(item, "earliest", ""),
                latest=getattr(item, "latest", ""),
                pages=None,
            ):
                ok = False
                self.logger.warning(f"账号处理失败：{item.url}")
            if index != len(accounts):
                await suspend(index, self.console)
        return ok

    async def _process_url(self, url: str, mark: str = "", earliest: str = "", latest: str = "", pages=None):
        links = await self.links.run(url, type_="user")
        if not links:
            self.logger.warning(f"无法从链接提取 sec_user_id：{url}")
            return False
        return await self._process_sec_uid(links[0], mark, earliest, latest, pages)

    async def _process_sec_uid(self, sec_user_id: str, mark: str, earliest, latest, pages):
        self.logger.info(f"开始处理抖音用户：{sec_user_id}")
        profile = await User(self.parameter, sec_user_id=sec_user_id).run()
        if not profile:
            self.logger.error(f"获取用户资料失败：{sec_user_id}")
            return False
        nickname = str(profile.get("nickname") or sec_user_id)
        user_id = str(profile.get("uid") or "")
        if not user_id.isascii() or not user_id.isdigit():
            self.logger.error(f"无法归档：抖音资料缺少数字 UID（{sec_user_id}）")
            return False
        profile = profile | {"uid": user_id, "sec_uid": profile.get("sec_uid") or sec_user_id}
        account_data, earliest_date, latest_date = await Account(
            self.parameter,
            sec_user_id=sec_user_id,
            earliest=earliest,
            latest=latest,
            pages=pages,
        ).run()
        folder = self.downloader.storage_folder(user_id, mark or nickname)
        self._write_profile(folder, profile)
        if not account_data:
            self.logger.warning(f"用户没有可下载的主页作品：{nickname}")
            return True
        extracted = await self.extractor.run(
            account_data,
            _NoopRecord(),
            type_="batch",
            name=nickname,
            mark=mark or nickname,
            earliest=earliest_date or date(2016, 9, 20),
            latest=latest_date or date.today(),
            same=True,
        )
        await self.downloader.run(extracted, folder)
        self.logger.info(f"用户 {nickname} 处理完成，共 {len(extracted)} 个作品")
        return True

    def _write_profile(self, folder: Path, profile: dict) -> None:
        short_id = str(profile.get("short_id") or "")
        fields = {
            "schema_version": 1,
            "platform": "douyin",
            "uid": str(profile.get("uid") or ""),
            "sec_uid": str(profile.get("sec_uid") or ""),
            "nickname": profile.get("nickname") or "",
            "short_id": short_id if short_id not in ("", "0") else str(profile.get("unique_id") or ""),
            "signature": profile.get("signature") or "",
            "avatar_url": next((url for key in ("avatar_larger", "avatar_medium", "avatar_thumb", "avatar")
                                if (url := self._first_url(profile.get(key)))), ""),
            **{key: profile[key] for key in ("follower_count", "following_count", "aweme_count", "total_favorited")
               if type(profile.get(key)) is int and profile[key] >= 0},
            "profile_url": f"https://www.douyin.com/user/{profile.get('sec_uid', '')}",
            "fetched_at": int(time()),
        }
        folder.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile("w", encoding="utf-8", dir=folder, prefix=".profile.", suffix=".tmp", delete=False) as stream:
            dump(fields, stream, ensure_ascii=False, indent=2)
            temp = Path(stream.name)
        temp.replace(folder / "profile.json")

    @staticmethod
    def _first_url(value):
        if isinstance(value, str):
            return value
        if isinstance(value, dict):
            urls = value.get("url_list")
            if isinstance(urls, list) and urls:
                return urls[0]
        return ""
