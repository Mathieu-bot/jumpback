import os
import signal
import subprocess
import sys

from jumpback.shell import instance


def test_second_instance_signals_the_first(tmp_path):
    first = subprocess.Popen(["sleep", "30"])
    (tmp_path / "jumpback.pid").write_text(str(first.pid))
    assert instance.acquire(str(tmp_path), is_ours=lambda pid: True) is False
    assert first.wait(timeout=5) == -signal.SIGUSR1                   # the signal reached it


def test_stale_pid_file_is_taken_over(tmp_path):
    (tmp_path / "jumpback.pid").write_text("999999")
    assert instance.acquire(str(tmp_path), is_ours=lambda pid: False) is True
    assert (tmp_path / "jumpback.pid").read_text() == str(os.getpid())
    instance.release(str(tmp_path))
    assert not (tmp_path / "jumpback.pid").exists()


def test_only_our_own_command_line_counts(tmp_path):
    script = tmp_path / "jumpback"
    script.write_text("import time; time.sleep(30)")
    ours = subprocess.Popen([sys.executable, str(script)])
    shell = subprocess.Popen(["bash", "-c", "sleep 30; echo jumpback"])      # mentions the name, is not us
    try:
        assert instance.is_our_app(ours.pid) and not instance.is_our_app(shell.pid)
        assert not instance.is_our_app(os.getpid())
    finally:
        ours.kill(); shell.kill(); ours.wait(); shell.wait()
