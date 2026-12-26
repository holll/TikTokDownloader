# DouK-Downloader

A focused Douyin user-homepage archiver. The current version collects public posts from a Douyin user page, downloads videos and image posts, optionally downloads static/dynamic covers, and writes a compact `profile.json` for downstream archive viewers.

## Scope

- Douyin user profile and published-post APIs
- Video and image-post downloads
- Optional static and dynamic covers
- Date filtering, proxy support, resume, and skip-existing records
- SQLite download records
- Stable archive layout: `UID{uid}_{nickname}_发布作品/`
- Atomic `profile.json` output

TikTok, live-stream downloading, ffmpeg, favorites, liked posts, collections, search, trends, comment collection, standalone music downloads, Excel/CSV export, clipboard reading or monitoring, GUI, Web API/WebUI, and automatic browser-cookie extraction are not part of this edition.

## Requirements

Running from source requires **Python 3.11 or newer**. Debian 12's built-in Python 3.11 works without replacing the system interpreter. If venv support is missing, install it with `sudo apt install python3-venv` (omit `sudo` when running as root). From the project directory:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Install dependencies inside the virtual environment rather than into Debian's externally managed system Python (PEP 668).

## Run

On Linux or macOS, run `./start.sh` to use `.venv` (or an existing `venv` as a fallback). You can also run the entry point directly:

```bash
.venv/bin/python main.py
```

Put a UTF-8 `url.txt` next to `start.sh`, one Douyin user homepage per line. The launcher skips blank lines, processes the list in order, and logs homepage failures without stopping the remaining entries. The file takes precedence over `accounts_urls`; an empty list is an error. Without `url.txt`, the launcher uses the configured accounts or prompts for input. It does not write `urlsave.csv`.

You can also specify the list directly: `.venv/bin/python main.py --url-file url.txt`.

On the first run, the tool creates `Volume/settings.json`. Downloads go to `Volume/Download/` by default. Enter the Douyin cookie manually and put a Douyin user URL in `accounts_urls`. Legacy entries for non-published posts are skipped; remove the old `tab` field to download an account’s published posts instead. If no account is configured, enter a user homepage URL in the terminal; enter `Q` to quit.

## Archive layout

```text
UID123_Nickname_发布作品/
├── profile.json
├── YYYY-MM-DD HH.MM.SS-视频-昵称-描述.mp4
├── YYYY-MM-DD HH.MM.SS-图集-昵称-描述_1.jpg
├── YYYY-MM-DD HH.MM.SS-视频-昵称-描述.cover.jpeg  # optional poster
├── YYYY-MM-DD HH.MM.SS-视频-昵称-描述.motion.webp  # optional animated cover
└── ...
```

The Python process owns Douyin requests, cookies, signing, and media downloads. A separate archive viewer can scan the media directories and `profile.json` without calling Douyin or sharing this project's SQLite database.

## License

GPL-3.0. Verify that collection, downloading, storage, and redistribution comply with applicable law and platform rules.
