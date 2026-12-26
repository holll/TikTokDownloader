from datetime import date, datetime
from json import dumps
from time import localtime, strftime
from types import SimpleNamespace
from typing import TYPE_CHECKING

from curl_cffi.requests.exceptions import HTTPError, RequestException

from ..custom import (
    DYNAMIC_COVER_INDEX,
    IMAGE_INDEX,
    STATIC_COVER_INDEX,
    VIDEO_INDEX,
    condition_filter,
)
from ..tools import DownloaderError, Retry
from ..translation import _

if TYPE_CHECKING:
    from ..config import Parameter
    from ..record import BaseLogger

__all__ = ["Extractor"]


class Extractor:
    """提取抖音用户主页作品的最小数据集。"""

    necessary_key = "id"

    def __init__(self, params: "Parameter"):
        self.log: "BaseLogger" = params.logger
        self.date_format = params.date_format
        self.cleaner = params.CLEANER
        self.download = params.download
        self.original_quality = params.original_quality
        self.client = params.client

    @staticmethod
    def generate_data_object(data: dict | list):
        def convert(value):
            if isinstance(value, dict):
                return SimpleNamespace(**{key: convert(item) for key, item in value.items()})
            if isinstance(value, list):
                return [convert(item) for item in value]
            return value

        return convert(data)

    @staticmethod
    def safe_extract(data, attribute_chain: str, default=""):
        for attribute in attribute_chain.split("."):
            if "[" in attribute:
                name, index_text = attribute.split("[", 1)
                try:
                    index = int(index_text.split("]", 1)[0])
                    data = getattr(data, name, None)[index]
                except (AttributeError, IndexError, TypeError, ValueError):
                    return default
            else:
                data = getattr(data, attribute, None)
                if data is None or data == "":
                    return default
        return data

    async def run(
        self,
        data: list[dict],
        recorder,
        type_: str = "batch",
        **kwargs,
    ) -> list[dict]:
        if type_ != "batch":
            raise DownloaderError("精简版仅支持抖音主页作品批量提取")
        return await self._batch(data, recorder, **kwargs)

    async def _batch(
        self,
        data: list[dict],
        recorder,
        name: str,
        mark: str,
        earliest: date,
        latest: date,
        same: bool = True,
    ) -> list[dict]:
        result = []
        collection_time = datetime.now().strftime(self.date_format)
        for raw in data:
            item = await self._extract_item(
                self.generate_data_object(raw),
                name=name,
                mark=mark,
                same=same,
                collection_time=collection_time,
            )
            if item and item.get(self.necessary_key):
                result.append(item)

        unique = []
        seen = set()
        for item in result:
            if item["id"] in seen:
                continue
            seen.add(item["id"])
            unique.append(item)
        result = [
            item
            for item in unique
            if earliest <= datetime.fromtimestamp(item["create_timestamp"]).date() <= latest
            and condition_filter(item)
        ]
        await self._record(recorder, result)
        self.log.info(_("筛选处理后作品数量: {count}").format(count=len(result)))
        return result

    async def _extract_item(
        self,
        data: SimpleNamespace,
        *,
        name: str,
        mark: str,
        same: bool,
        collection_time: str,
    ) -> dict:
        item = {
            "collection_time": collection_time,
            "id": self.safe_extract(data, "aweme_id"),
            "create_timestamp": self.safe_extract(data, "create_time", 0),
        }
        description = self.cleaner.clear_spaces(
            self.cleaner.filter(self.safe_extract(data, "desc"))
        )
        item["desc"] = description or item["id"]
        item["create_time"] = strftime(
            self.date_format,
            localtime(item["create_timestamp"] or None),
        )
        author = self.safe_extract(data, "author", SimpleNamespace())
        item["uid"] = self.safe_extract(author, "uid")
        item["sec_uid"] = self.safe_extract(author, "sec_uid")
        item["unique_id"] = self.safe_extract(author, "unique_id")
        item["signature"] = self.safe_extract(author, "signature")
        item["nickname"] = name if same else self.cleaner.filter_name(
            self.safe_extract(author, "nickname", _("已注销账号")),
            default=_("无效账号昵称"),
        )
        item["mark"] = mark or item["nickname"]
        item["extra"] = dumps(
            self.safe_extract(data, "anchor_info"),
            ensure_ascii=False,
            indent=2,
            default=lambda value: vars(value),
        ) if self.safe_extract(data, "anchor_info") else ""
        item["text_extra"] = [
            self.safe_extract(tag, "hashtag_name")
            for tag in self.safe_extract(data, "text_extra", [])
            if self.safe_extract(tag, "hashtag_name")
        ]
        statistics = self.safe_extract(data, "statistics", SimpleNamespace())
        for key in ("digg_count", "comment_count", "collect_count", "share_count", "play_count"):
            item[key] = self.safe_extract(statistics, key, -1)
        item["tag"] = [
            self.safe_extract(tag, "tag_name")
            for tag in self.safe_extract(data, "video_tag", [])
            if self.safe_extract(tag, "tag_name")
        ]

        images = self.safe_extract(data, "images", [])
        if images:
            item.update(
                type="图集",
                duration="00:00:00",
                uri="",
                height=-1,
                width=-1,
                downloads=[
                    self.safe_extract(image, f"url_list[{IMAGE_INDEX}]")
                    for image in images
                ],
                dynamic_cover="",
                static_cover="",
            )
        else:
            item.update(type="视频", uri=self.safe_extract(data, "video.play_addr.uri"))
            item["height"], item["width"], item["downloads"] = await self._video_download(data)
            item["duration"] = self.time_conversion(
                self.safe_extract(data, "video.duration", 0)
            )
            item["dynamic_cover"] = self.safe_extract(
                data, f"video.dynamic_cover.url_list[{DYNAMIC_COVER_INDEX}]"
            )
            item["static_cover"] = self.safe_extract(
                data, f"video.cover.url_list[{STATIC_COVER_INDEX}]"
            )
        item["share_url"] = (
            f"https://www.douyin.com/video/{item['id']}"
            if item["type"] == "视频"
            else f"https://www.douyin.com/note/{item['id']}"
        )
        return item

    async def _video_download(self, data: SimpleNamespace) -> tuple[int, int, str]:
        bit_rates = self.safe_extract(data, "video.bit_rate", [])
        candidates = []
        for bit_rate in bit_rates:
            try:
                candidates.append(
                    (
                        bit_rate.FPS,
                        bit_rate.bit_rate,
                        bit_rate.play_addr.data_size,
                        bit_rate.play_addr.height,
                        bit_rate.play_addr.width,
                        bit_rate.play_addr.url_list,
                    )
                )
            except AttributeError:
                continue
        candidates.sort(key=lambda value: (max(value[3], value[4]), value[0], value[1], value[2]))
        if candidates:
            _, _, size, height, width, urls = candidates[-1]
            url = urls[VIDEO_INDEX]
        else:
            height = self.safe_extract(bit_rates[0], "play_addr.height", -1) if bit_rates else -1
            width = self.safe_extract(bit_rates[0], "play_addr.width", -1) if bit_rates else -1
            url = self.safe_extract(bit_rates[0], f"play_addr.url_list[{VIDEO_INDEX}]") if bit_rates else ""
            size = 0
        if self.download and self.original_quality:
            uri = self.safe_extract(data, "video.play_addr.uri")
            if uri and (result := await self._request_video_size(self.generate_original_quality_url(uri))):
                original_size, original_url = result
                if original_size >= size:
                    url = original_url
        return height, width, url

    @Retry.retry
    async def _request_video_size(self, url: str) -> tuple[int, str] | None:
        try:
            response = await self.client.get(url, headers={"Range": "bytes=0-0"})
            response.raise_for_status()
            content_range = response.headers.get("Content-Range", "")
            size = int(content_range.rsplit("/", 1)[1])
            return size, str(response.url)
        except HTTPError:
            return -1, ""
        except (RequestException, ValueError, IndexError):
            self.log.warning("获取最高质量下载链接失败！")
            return None

    async def _record(self, recorder, data: list[dict]) -> None:
        for item in data:
            values = [item[key] for key in getattr(recorder, "field_keys", ())]
            await recorder.save(values)
            self.log.info(f"{item['type']} {item['id']} 数据提取成功", False)

    @staticmethod
    def time_conversion(milliseconds: int) -> str:
        seconds = int(milliseconds or 0) // 1000
        return f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"

    @staticmethod
    def generate_original_quality_url(uri: str) -> str:
        return f"https://www.douyin.com/aweme/v1/play/?video_id={uri}&ratio=default"
