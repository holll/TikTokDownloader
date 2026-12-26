import subprocess
import sys
from os import environ, name as os_name
from pathlib import Path
from shlex import quote
from shutil import copy2, copytree, ignore_patterns, which

import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def isolated_project(tmp_path):
    # The entry point derives Volume from its source location. Use an isolated
    # copy so the smoke test never reads user cookies or writes their archive.
    copy2(PROJECT_ROOT / "main.py", tmp_path / "main.py")
    copytree(
        PROJECT_ROOT / "src",
        tmp_path / "src",
        ignore=ignore_patterns("__pycache__", "testers"),
    )
    return tmp_path


def _launcher(project, env_name):
    if os_name == "nt" or which("bash") is None:
        pytest.skip("start.sh is a Unix Bash launcher")
    script = project / "start.sh"
    copy2(PROJECT_ROOT / "start.sh", script)
    interpreter = project / env_name / "bin" / "python"
    interpreter.parent.mkdir(parents=True)
    interpreter.write_text(
        f'#!/bin/sh\nexec {quote(sys.executable)} "$@"\n', encoding="utf-8"
    )
    interpreter.chmod(0o755)
    return [str(script)]


def _run_cli(argv, cwd, stdin=""):
    return subprocess.run(
        argv,
        cwd=cwd,
        input=stdin,
        text=True,
        encoding="utf-8",
        capture_output=True,
        env={**environ, "PYTHONIOENCODING": "utf-8"},
        timeout=15,
        check=False,
    )


@pytest.mark.parametrize("launcher_env", [None, ".venv", "venv"])
def test_cli_starts_with_empty_volume(isolated_project, launcher_env):
    project = isolated_project
    if launcher_env:
        argv = _launcher(project, launcher_env)
        cwd = project.parent  # Launch from outside the project.
    else:
        argv = [sys.executable, "main.py"]
        cwd = project

    completed = _run_cli(argv, cwd, stdin="Q\n")
    assert completed.returncode == 0, completed.stderr or completed.stdout
    assert "请输入抖音用户主页链接" in completed.stdout
    assert (project / "Volume" / "settings.json").is_file()
    assert not (project / "urlsave.csv").exists()


def test_launcher_reads_url_file_in_order_without_using_the_terminal(isolated_project):
    project = isolated_project
    argv = _launcher(project, ".venv")
    url_file = project / "url.txt"
    # Deliberately invalid inputs exercise processing without external traffic.
    original = "\ufeff invalid-one \r\n\r\ninvalid-two".encode("utf-8")
    url_file.write_bytes(original)
    volume = project / "Volume"
    volume.mkdir()
    (volume / "settings.json").write_text(
        '{"accounts_urls":[{"url":"configured-account"}]}', encoding="utf-8"
    )

    completed = _run_cli(argv, project.parent)
    assert completed.returncode == 1, completed.stderr or completed.stdout
    assert completed.stdout.index("账号处理失败：invalid-one") < completed.stdout.index(
        "账号处理失败：invalid-two"
    )
    assert "请输入抖音用户主页链接" not in completed.stdout
    assert "configured-account" not in completed.stdout
    assert url_file.read_bytes() == original
    assert not (project / "urlsave.csv").exists()


def test_launcher_rejects_empty_url_file(isolated_project):
    project = isolated_project
    argv = _launcher(project, ".venv")
    (project / "url.txt").write_bytes(b"\xef\xbb\xbf \r\n\r\n")

    completed = _run_cli(argv, project.parent)
    assert completed.returncode == 2
    assert "没有链接" in completed.stderr
    assert not (project / "Volume").exists()
