__author__ = 'lahav pelts'

# Runs whole lines through the real shell: internal commands, scripts, pipes and redirects.
# Uses only commands that exist on every system, so it also runs in CI on Linux.

import os
import subprocess
import time

import pytest

from shell import Shell


@pytest.fixture
def shell(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return Shell()


def test_pipe_of_three_scripts_into_a_file(shell, tmp_path):
    shell.run_line('printToScreen.py | grep.py "0[2-4]" | countLines.py > res.txt')
    assert (tmp_path / 'res.txt').read_text().strip() == 'Total lines: 3'


def test_append_adds_to_the_file_and_write_replaces_it(shell, tmp_path):
    shell.run_line('echo one > log.txt')
    shell.run_line('echo two >> log.txt')
    assert (tmp_path / 'log.txt').read_text().split() == ['one', 'two']
    shell.run_line('echo three > log.txt')
    assert (tmp_path / 'log.txt').read_text().split() == ['three']


def test_scripts_can_append_too(shell, tmp_path):
    shell.run_line('echo first > log.txt')
    shell.run_line('printToScreen.py | countLines.py >> log.txt')
    assert (tmp_path / 'log.txt').read_text().splitlines() == ['first', 'Total lines: 10']


def test_file_names_with_spaces(shell, tmp_path):
    shell.run_line('echo hello > "my file.txt"')
    assert (tmp_path / 'my file.txt').read_text().strip() == 'hello'
    shell.run_line('countLines.py < "my file.txt" > count.txt')
    assert (tmp_path / 'count.txt').read_text().strip() == 'Total lines: 1'


def test_hebrew_survives_a_round_trip(shell, tmp_path, capsys):
    shell.run_line('echo שלום > a.txt')
    assert (tmp_path / 'a.txt').read_text(encoding='utf-8').strip() == 'שלום'
    shell.run_line('type a.txt')
    assert 'שלום' in capsys.readouterr().out


def test_internal_command_into_a_pipe(shell, tmp_path):
    (tmp_path / 'a.txt').write_text('x\ny\nz\n')
    shell.run_line('type a.txt | countLines.py > n.txt')
    assert (tmp_path / 'n.txt').read_text().strip() == 'Total lines: 3'


def test_nothing_keeps_running_when_a_later_part_of_the_pipe_fails(shell, tmp_path, monkeypatch):
    (tmp_path / 'forever.py').write_text('import time\nwhile True: time.sleep(0.1)\n')
    monkeypatch.setenv('MY_PATH', str(tmp_path) + os.pathsep + os.environ['MY_PATH'])
    started = []
    real = subprocess.Popen
    monkeypatch.setattr(subprocess, 'Popen', lambda *a, **k: started.append(real(*a, **k)) or started[-1])
    with pytest.raises(FileNotFoundError):
        shell.run_line('forever.py | countLines.py < missing.txt')
    time.sleep(0.3)
    try:
        assert [p.poll() is None for p in started] == [False]
    finally:
        for p in started:
            p.kill()


def test_unknown_command_starts_nothing(shell, capsys):
    shell.run_line('printToScreen.py | no-such-command')
    assert 'not recognized' in capsys.readouterr().err
