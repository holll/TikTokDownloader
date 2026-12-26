from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING, Callable, Coroutine, Type

from src.interface.template import API
from src.translation import _

if TYPE_CHECKING:
    from src.config import Parameter


class Account(API):
    """抖音用户主页作品接口。"""

    post_api = f"{API.domain}aweme/v1/web/aweme/post/"

    def __init__(
        self,
        params: "Parameter",
        cookie: str = "",
        proxy: str | None = None,
        sec_user_id: str = ...,
        earliest: str | float | int = "",
        latest: str | float | int = "",
        pages: int | None = None,
        cursor=0,
        count=18,
        *args,
        **kwargs,
    ):
        super().__init__(params, cookie, proxy, *args, **kwargs)
        self.sec_user_id = sec_user_id
        self.api = self.post_api
        pages = params.max_pages if pages is None else pages
        if pages > 0:
            self.pages = pages
        self.latest: date = self.check_latest(latest)
        self.earliest: date = self.check_earliest(earliest)
        self.cursor = cursor
        self.count = count
        self.text = _("账号发布作品")

    async def run(
        self,
        referer: str = None,
        single_page: bool = False,
        data_key: str = "aweme_list",
        error_text="",
        cursor="max_cursor",
        has_more="has_more",
        params: Callable = lambda: {},
        data: Callable = lambda: {},
        method="GET",
        headers: dict = None,
        *args,
        **kwargs,
    ):
        self.set_referer(f"{self.domain}user/{self.sec_user_id}")
        error_text = error_text or _(
            "该账号为私密账号，需要使用登录后的 Cookie，且登录的账号需要关注该私密账号"
        )
        if single_page:
            await self.run_single(
                data_key,
                error_text,
                cursor,
                has_more,
                params,
                data,
                method,
                headers,
                *args,
                **kwargs,
            )
            return self.response
        await self.run_batch(
            data_key,
            error_text,
            cursor,
            has_more,
            params,
            data,
            method,
            headers,
            *args,
            **kwargs,
        )
        return self.response, self.earliest, self.latest

    async def run_single(
        self,
        data_key: str = "aweme_list",
        error_text="",
        cursor="max_cursor",
        has_more="has_more",
        params: Callable = lambda: {},
        data: Callable = lambda: {},
        method="GET",
        headers: dict = None,
        *args,
        **kwargs,
    ):
        await super().run_single(
            data_key,
            error_text,
            cursor,
            has_more,
            params,
            data,
            method,
            headers,
            *args,
            **kwargs,
        )

    async def run_batch(
        self,
        data_key: str = "aweme_list",
        error_text="",
        cursor="max_cursor",
        has_more="has_more",
        params: Callable = lambda: {},
        data: Callable = lambda: {},
        method="GET",
        headers: dict = None,
        callback: Type[Coroutine] = None,
        *args,
        **kwargs,
    ):
        await super().run_batch(
            data_key,
            error_text,
            cursor,
            has_more,
            params,
            data,
            method,
            headers,
            callback=callback or self.early_stop,
            *args,
            **kwargs,
        )
        self.summary_works()

    async def early_stop(self):
        """作品日期早于限制日期时停止继续分页。"""
        if self.earliest > datetime.fromtimestamp(max(int(self.cursor) / 1000, 0)).date():
            self.finished = True

    def generate_params(self) -> dict:
        return self.generate_post_params()

    def generate_post_params(self) -> dict:
        return self.params | {
            "sec_user_id": self.sec_user_id,
            "max_cursor": self.cursor,
            "locate_query": "false",
            "need_time_list": "1",
            "time_list_query": "0",
            "whale_cut_token": "",
            "cut_version": "1",
            "count": self.count,
            "publish_video_strategy_type": "2",
            "from_user_page": "1",
        }

    def check_earliest(self, date_: str | float | int) -> date:
        return self.check_date(date(2016, 9, 20), self.latest, _("最早"), date_)

    def check_latest(self, date_: str | float | int) -> date:
        return self.check_date(date.today(), date.today(), _("最晚"), date_)

    def check_date(
        self, default: date, start: date, tip: str, value: str | float | int
    ) -> date:
        if not value:
            return default
        if isinstance(value, (int, float)):
            date_ = start - timedelta(days=value)
        elif isinstance(value, str):
            try:
                date_ = datetime.strptime(value, "%Y/%m/%d").date()
            except ValueError:
                self.log.warning(
                    _("作品{tip}发布日期无效 {date}").format(tip=tip, date=value)
                )
                return default
        else:
            raise ValueError(
                _("作品{tip}发布日期参数 {date} 类型错误").format(tip=tip, date=value)
            )
        self.log.info(
            _("作品{tip}发布日期: {latest_date}").format(tip=tip, latest_date=date_)
        )
        return date_

    def check_response(
        self,
        data_dict: dict,
        data_key: str,
        error_text="",
        cursor="cursor",
        has_more="has_more",
        *args,
        **kwargs,
    ):
        try:
            if not (items := data_dict[data_key]):
                self.log.warning(error_text)
                self.finished = True
            else:
                self.cursor = data_dict[cursor]
                self.append_response(items)
                self.finished = not data_dict[has_more]
        except KeyError:
            if data_dict.get("status_code") == 0:
                self.log.warning(_("配置文件 cookie 参数未登录，数据获取已提前结束"))
            else:
                self.log.error(
                    _("数据解析失败，请告知作者处理: {data}").format(data=data_dict)
                )
            self.finished = True
