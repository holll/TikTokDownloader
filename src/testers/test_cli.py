import subprocess
import sys
from os import environ
from pathlib import Path
from shutil import copy2, copytree, ignore_patterns


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_cli_starts_with_empty_volume(tmp_path):
    # The entry point derives Volume from its source location. Use an isolated
    # copy so the smoke test never reads user cookies or writes their archive.
    copy2(PROJECT_ROOT / "main.py", tmp_path / "main.py")
    copytree(
        PROJECT_ROOT / "src",
        tmp_path / "src",
        ignore=ignore_patterns("__pycache__", "testers"),
    )

    completed = subprocess.run(
        [sys.executable, "main.py"],
        cwd=tmp_path,
        input="Q\n",
        text=True,
        encoding="utf-8",
        capture_output=True,
        env={**environ, "PYTHONIOENCODING": "utf-8"},
        timeout=15,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr or completed.stdout
    assert "请输入抖音用户主页链接" in completed.stdout
    assert (tmp_path / "Volume" / "settings.json").is_file()
