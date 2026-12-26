import sys
from asyncio import CancelledError, run


async def main():
    from src.application import TikTokDownloader

    async with TikTokDownloader() as downloader:
        try:
            await downloader.run()
        except (KeyboardInterrupt, CancelledError):
            return


if __name__ == "__main__":
    if sys.version_info < (3, 11):
        raise SystemExit("需要 Python 3.11 或更新版本 / Python 3.11 or newer is required.")
    run(main())
