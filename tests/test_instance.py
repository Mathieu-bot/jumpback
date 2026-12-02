import os
import subprocess
import sys

from jumpback.shell import instance


def test_second_instance_signals_the_first(tmp_path):
    first = subprocess.Popen(["sleep", "30"])
    (tmp_path / "jumpback.pid").write_text(str(first.pid))
    assert instance.acquire(str(tmp_path), is_ours=lambda pid: True) is False
    assert first.wait(timeout=5) == -instance.SIGNAL                  # the signal reached it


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


def test_pid_file_never_follows_a_link_nor_lives_in_a_shared_folder(tmp_path):
    victim = tmp_path / "victim"
    victim.write_text("keep")
    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    (private / "jumpback.pid").symlink_to(victim)
    assert instance.acquire(str(private), is_ours=lambda pid: False) is True
    shared = tmp_path / "shared"
    shared.mkdir()
    shared.chmod(0o777)
    assert instance.acquire(str(shared), is_ours=lambda pid: False) is True
    assert victim.read_text() == "keep" and not (shared / "jumpback.pid").exists()
