from src.config import Parameter, Settings
from src.custom import DOCUMENTATION_URL, LICENCE, PROJECT_NAME, REPOSITORY, VOLUME
from src.manager import Database, DownloadRecorder
from src.record import BaseLogger, LoggerManager
from src.tools import ColorfulConsole

from .main_terminal import TikTok

__all__ = ["TikTokDownloader"]


class TikTokDownloader:
    """精简版应用入口：抖音主页作品采集器。"""

    def __init__(self):
        self.console = ColorfulConsole()
        self.settings = Settings(VOLUME, self.console)
        self.database = Database()
        self.parameter = None
        self.recorder = None
        self.logger = BaseLogger
        self.config = {}

    async def __aenter__(self):
        await self.database.__aenter__()
        self.config = {row["NAME"]: row["VALUE"] for row in await self.database.read_config_data()}
        await self.check_settings()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.parameter:
            await self.parameter.close_client()
        await self.database.__aexit__(exc_type, exc_val, exc_tb)

    async def check_settings(self):
        data = self.settings.read()
        self.recorder = DownloadRecorder(
            self.database,
            bool(self.config.get("Record", 1)),
            self.console,
        )
        self.logger = LoggerManager if self.config.get("Logger", 0) else BaseLogger
        if self.parameter:
            await self.parameter.close_client()
        self.parameter = Parameter(
            self.settings,
            logger=self.logger,
            console=self.console,
            recorder=self.recorder,
            **data,
        )

    async def run(self, urls: list[str] | None = None) -> bool:
        self.console.print(
            f"{PROJECT_NAME}\n项目地址: {REPOSITORY}\n项目文档: {DOCUMENTATION_URL}\n开源许可: {LICENCE}\n"
        )
        return await TikTok(self.parameter, self.database).run(urls)
