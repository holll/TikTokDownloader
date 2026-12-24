#!/usr/bin/env bash

set -euo pipefail

# 将脚本放在 main.py 旁边；从任意目录调用都能找到项目文件。
BASE_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$BASE_DIR"

if [[ ! -f main.py ]]; then
    echo "错误：请将 start.sh 放在 main.py 所在目录。" >&2
    exit 1
fi

if [[ -x venv/bin/python ]]; then
    PYTHON="$BASE_DIR/venv/bin/python"
elif [[ -x .venv/bin/python ]]; then
    PYTHON="$BASE_DIR/.venv/bin/python"
else
    echo "错误：未找到虚拟环境，请先创建 venv 并安装 requirements.txt。" >&2
    exit 1
fi

URL_FILE="url.txt"
CSV_FILE="urlsave.csv"

# 先确认批处理会直接进入文本链接模式，不会把文件名交给首次运行提示。
"$PYTHON" - "$URL_FILE" <<'PY'
import json
import sqlite3
import sys
from pathlib import Path

if sys.version_info < (3, 12):
    sys.exit("错误：虚拟环境需要 Python 3.12 或更新版本。")

setup_hint = "请先用虚拟环境运行 main.py，阅读免责声明并完成首次设置。"
try:
    db = Path("Volume/DouK-Downloader.db").resolve().as_uri()
    with sqlite3.connect(f"{db}?mode=ro", uri=True) as conn:
        accepted = conn.execute(
            "SELECT VALUE FROM config_data WHERE NAME = 'Disclaimer'"
        ).fetchone()
except sqlite3.Error:
    sys.exit(f"错误：无法读取首次运行状态。{setup_hint}")
if accepted != (1,):
    sys.exit(f"错误：尚未完成首次运行。{setup_hint}")

try:
    settings = json.loads(Path("Volume/settings.json").read_text(encoding="utf-8-sig"))
except (OSError, ValueError) as exc:
    sys.exit(f"错误：无法读取 Volume/settings.json（{type(exc).__name__}）。")
if not isinstance(settings, dict):
    sys.exit("错误：Volume/settings.json 必须是 JSON 对象。")
command = settings.get("run_command")
if not isinstance(command, str) or command.upper().split() != ["5", "1", "3", "Q"]:
    sys.exit('错误：请将 Volume/settings.json 中的 "run_command" 改为 "5 1 3 Q"。')

try:
    urls = Path(sys.argv[1]).read_text(encoding="utf-8-sig")
except (OSError, UnicodeError):
    sys.exit("错误：请创建 UTF-8 编码的 url.txt，每行填写一个抖音账号主页链接。")
if not urls.strip():
    sys.exit("错误：url.txt 没有链接，请每行填写一个抖音账号主页链接。")
PY

# 只传文件名给程序，菜单由 settings.json 的 run_command 驱动。
echo "正在启动 TikTokDownloader..."
if ! printf '%s\n' "$URL_FILE" | "$PYTHON" main.py; then
    echo "错误：程序异常退出，未更新链接登记 CSV。" >&2
    exit 1
fi

echo
echo "正在登记本次输入的链接（不代表下载成功）..."

# 更新 CSV 文件
"$PYTHON" - "$URL_FILE" "$CSV_FILE" <<'PY'
import csv
import sys
from pathlib import Path

url_file = Path(sys.argv[1])
csv_file = Path(sys.argv[2])

existing_urls = set()
max_num = 0
added = 0
skipped = 0

# CSV 不存在或为空时，创建标题行
if not csv_file.exists() or csv_file.stat().st_size == 0:
    with csv_file.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["序号", "链接"])

# 读取已有链接和最大序号
with csv_file.open("r", encoding="utf-8-sig", newline="") as f:
    reader = csv.reader(f)
    next(reader, None)

    for row in reader:
        if len(row) < 2:
            continue

        existing_urls.add(row[1].strip())

        try:
            max_num = max(max_num, int(row[0]))
        except ValueError:
            continue

# 读取 URL 并追加到 CSV
with url_file.open("r", encoding="utf-8-sig") as src, \
     csv_file.open("a", encoding="utf-8", newline="") as dst:

    writer = csv.writer(dst)

    for line in src:
        url = line.strip()

        if not url:
            continue

        if url in existing_urls:
            skipped += 1
            continue

        max_num += 1
        writer.writerow([max_num, url])

        existing_urls.add(url)
        added += 1

print("CSV 文件更新完成（已去重）")
print(f"新增链接：{added}")
print(f"重复链接：{skipped}")
print(f"当前最大序号：{max_num}")
print(f"保存路径：{csv_file}")
PY

echo
echo "程序执行完成"
