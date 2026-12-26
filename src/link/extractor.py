from re import compile
from typing import TYPE_CHECKING

from .requester import Requester

if TYPE_CHECKING:
    from src.config import Parameter

__all__ = ["Extractor"]


class Extractor:
    """从抖音用户主页或分享文本中提取 sec_user_id。"""

    account_link = compile(
        r"\S*?https://www\.douyin\.com/user/([A-Za-z0-9_-]+)(?:\S*?\bmodal_id=(\d{19}))?"
    )
    account_share = compile(
        r"\S*?https://www\.iesdouyin\.com/share/user/(\S*?)\?\S*?"
    )

    def __init__(self, params: "Parameter"):
        self.requester = Requester(params, params.client, params.headers)

    async def run(
        self,
        text: str,
        type_: str = "user",
        proxy: str | None = None,
    ) -> list[str] | str:
        text = await self.requester.run(text, proxy)
        if type_ == "user":
            return self.user(text)
        if type_ == "":
            return text
        raise ValueError(f"精简版仅支持用户主页链接，收到: {type_}")

    def user(self, urls: str) -> list[str]:
        return self.extract_info(self.account_link, urls, 1) + self.extract_info(
            self.account_share, urls, 1
        )

    @staticmethod
    def extract_info(pattern, urls: str, index: int = 1) -> list[str]:
        return [match.group(index) for match in pattern.finditer(urls) if match.group(index)]
