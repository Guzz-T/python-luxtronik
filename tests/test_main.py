import runpy
import sys
from unittest.mock import Mock, patch

import pytest

import luxtronik.__main__ as cli


@pytest.mark.parametrize(
    ("command", "handler"),
    [
        ("dump", "dump_cfi"),
        ("dump-cfi", "dump_cfi"),
        ("dump-shi", "dump_shi"),
        ("changes", "watch_cfi"),
        ("watch-cfi", "watch_cfi"),
        ("watch-shi", "watch_shi"),
        ("debug-cfi", "debug_cfi"),
        ("debug-shi", "debug_shi"),
        ("discover", "discover"),
    ],
)
def test_main_dispatches_command_and_removes_it_from_argv(monkeypatch, command, handler):
    callback = Mock()
    monkeypatch.setattr(cli, handler, callback)
    monkeypatch.setattr(sys, "argv", ["luxtronik", command, "target"])

    cli.main()

    callback.assert_called_once_with()
    assert sys.argv == ["luxtronik", "target"]


def test_main_rejects_unknown_command(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["luxtronik", "unknown"])

    with pytest.raises(SystemExit) as exc_info:
        cli.main()

    assert exc_info.value.code == 1
    output = capsys.readouterr().out
    assert "Unrecognized command" in output
    assert "CLI for Luxtronik controllers" in output


@pytest.mark.parametrize(
    ("results", "expected"),
    [
        ([], ["0 heat pumps reported back"]),
        ([("192.0.2.1", 7777)], [
            "1 heat pump reported back",
            "Heat pump #0 -> IP address: 192.0.2.1 port: 7777",
        ]),
        ([("192.0.2.1", 7777), ("192.0.2.2", 8888)], [
            "2 heat pumps reported back",
            "Heat pump #0 -> IP address: 192.0.2.1 port: 7777",
            "Heat pump #1 -> IP address: 192.0.2.2 port: 8888",
        ]),
    ],
)
def test_discover_formats_results(monkeypatch, capsys, results, expected):
    monkeypatch.setattr(cli, "_discover", lambda: results)

    cli.discover()

    assert capsys.readouterr().out.splitlines() == expected


def test_main_module_guard(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["luxtronik", "dump-cfi"])
    with patch("luxtronik.scripts.dump_cfi.dump_cfi") as dump_cfi:
        runpy.run_path(cli.__file__, run_name="__main__")

    dump_cfi.assert_called_once_with()
