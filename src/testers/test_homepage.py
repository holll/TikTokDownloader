from asyncio import run
from datetime import datetime
from json import loads
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from pytest import mark

from src.application.main_terminal import TikTok
from src.config import Parameter
from src.downloader import Downloader
from src.interface import Account, User
from src.tools import Cleaner


@mark.parametrize(("max_pages", "expected_ids"), [(0, ["1", "2"]), (1, ["1"])])
def test_homepage_paginates_published_posts(monkeypatch, max_pages, expected_ids):
    account = Account(
        SimpleNamespace(
            headers={}, logger=Mock(), douyin_params=None, console=None,
            max_retry=1, timeout=1, client=None, impersonate=None, user_agent="",
            max_pages=max_pages,
        ),
        sec_user_id="test-user",
    )
    cursor = int(datetime(2024, 1, 1).timestamp() * 1000)
    request = AsyncMock(side_effect=[
        {"aweme_list": [{"aweme_id": "1"}], "max_cursor": cursor, "has_more": 1},
        {"aweme_list": [{"aweme_id": "2"}], "max_cursor": cursor - 1, "has_more": 0},
    ])
    monkeypatch.setattr(account, "request_data", request)

    posts, _, _ = run(account.run())

    assert [post["aweme_id"] for post in posts] == expected_ids
    assert [call.args[0] for call in request.await_args_list] == [
        "https://www.douyin.com/aweme/v1/web/aweme/post/"
    ] * len(expected_ids)
    assert account.headers["Referer"] == "https://www.douyin.com/user/test-user"
    if len(expected_ids) == 2:
        assert request.await_args_list[1].kwargs["params"]["max_cursor"] == cursor


def test_old_liked_posts_config_is_not_repurposed():
    params = Parameter.__new__(Parameter)
    params.logger = Mock()

    assert not params._namespace_url({"tab": "favorite", "url": "example"}).enable
    assert params._namespace_url({"tab": "post", "url": "example"}).enable
    params.logger.warning.assert_called_once()


def test_profile_and_media_use_the_same_marked_directory(tmp_path, monkeypatch):
    profile = {"uid": "123", "sec_uid": "test-user", "nickname": "作者"}
    monkeypatch.setattr(User, "__init__", lambda *args, **kwargs: None)
    monkeypatch.setattr(User, "run", AsyncMock(return_value=profile))
    monkeypatch.setattr(Account, "__init__", lambda *args, **kwargs: None)
    monkeypatch.setattr(Account, "run", AsyncMock(return_value=([{}], None, None)))

    downloader = Downloader.__new__(Downloader)
    downloader.root = tmp_path
    downloader.cleaner = Cleaner()
    downloader.download = True
    downloader.log = Mock()
    downloader.batch_processing = AsyncMock()
    terminal = TikTok.__new__(TikTok)
    terminal.parameter = None
    terminal.logger = Mock()
    terminal.extractor = SimpleNamespace(run=AsyncMock(return_value=[{"id": "1"}]))
    terminal.downloader = downloader

    assert run(terminal._process_sec_uid("test-user", "自/定义", "", "", None))

    folder = tmp_path / "UID123_自定义_发布作品"
    assert loads((folder / "profile.json").read_text(encoding="utf-8"))["uid"] == "123"
    assert downloader.batch_processing.await_args.args[1] == folder
    assert list(tmp_path.iterdir()) == [folder]
