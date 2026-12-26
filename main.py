from __future__ import annotations

import sys
from argparse import ArgumentParser
from asyncio import CancelledError, run
from pathlib import Path


def read_urls(path: Path) -> list[str]:
    """Read one homepage per line; tolerate a BOM and empty lines."""
    with path.open(encoding="utf-8-sig") as stream:
        return [url for line in stream if (url := line.strip())]


async def main(urls: list[str] | None = None) -> int:
    from src.application import TikTokDownloader

    try:
        async with TikTokDownloader() as downloader:
            ok = await downloader.run(urls)
    except (KeyboardInterrupt, CancelledError):
        return 130
    return int(not ok) if urls is not None else 0


def cli() -> int:
    parser = ArgumentParser(description="抖音用户主页下载器")
    parser.add_argument("--url-file", type=Path, help="UTF-8 主页链接列表，每行一个")
    args = parser.parse_args()
    urls = None
    if args.url_file is not None:
        try:
            urls = read_urls(args.url_file)
        except (OSError, UnicodeError):
            parser.error(f"无法读取 {args.url_file}，请检查文件是否存在且为 UTF-8 编码。")
        if not urls:
            parser.error(f"{args.url_file} 没有链接，请每行填写一个抖音用户主页链接。")
    return run(main(urls))


if __name__ == "__main__":
    if sys.version_info < (3, 11):
        raise SystemExit("需要 Python 3.11 或更新版本 / Python 3.11 or newer is required.")
    raise SystemExit(cli())
