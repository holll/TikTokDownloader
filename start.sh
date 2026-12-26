#!/usr/bin/env bash

set -euo pipefail

# 从任意工作目录启动都使用脚本所在的项目目录。
BASE_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd -- "$BASE_DIR"

if [[ ! -f main.py ]]; then
    printf '%s\n' '错误：请将 start.sh 放在 main.py 所在目录。' >&2
    exit 1
fi

if [[ -x .venv/bin/python ]]; then
    PYTHON="$BASE_DIR/.venv/bin/python"
elif [[ -x venv/bin/python ]]; then
    PYTHON="$BASE_DIR/venv/bin/python"
else
    printf '%s\n' \
        '错误：未找到项目虚拟环境。请在项目目录运行：' \
        '  python3 -m venv .venv' \
        '  .venv/bin/python -m pip install -r requirements.txt' >&2
    exit 1
fi

# 让单个 Python 进程按文件顺序处理主页，复用客户端和下载记录。
if [[ -e url.txt || -L url.txt ]]; then
    exec "$PYTHON" main.py --url-file url.txt
fi
exec "$PYTHON" main.py
