from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

import luxtronik.scripts.debug_shi as debug_shi


class FakeParser:
    def __init__(self, args):
        self.args = args

    def add_argument(self, *args, **kwargs):
        pass

    def parse_args(self):
        return self.args


class FakeClient:
    def __init__(self):
        self.write_calls = []
        self.read_holding_calls = []
        self.read_input_calls = []

    def write_holding(self, target, value):
        self.write_calls.append((target, value))

    def read_holding(self, target):
        self.read_holding_calls.append(target)
        return "holding-value"

    def read_input(self, target):
        self.read_input_calls.append(target)
        return "input-value"


def prepare(monkeypatch, cmd, value=None):
    args = Namespace(ip="192.0.2.1", cmd=cmd, target="10", value=value)
    client = FakeClient()

    monkeypatch.setattr(
        debug_shi,
        "create_default_args_parser",
        lambda *unused_args, **unused_kwargs: FakeParser(args),
    )
    monkeypatch.setattr(
        debug_shi,
        "get_port_from_ip_string",
        lambda args, default_port: 1502,
    )
    monkeypatch.setattr(
        debug_shi,
        "create_modbus_tcp",
        lambda host, port: client,
    )
    return client


def test_debug_shi_write_holding(monkeypatch, capsys):
    client = prepare(monkeypatch, "write-holding", "12.5")

    debug_shi.debug_shi()

    assert client.write_calls == [("10", 12)]
    assert "Write 12.5 to SHI holding 10" in capsys.readouterr().out


def test_debug_shi_read_holding(monkeypatch, capsys):
    client = prepare(monkeypatch, "read-holding")

    debug_shi.debug_shi()

    assert client.read_holding_calls == ["10"]
    output = capsys.readouterr().out
    assert "Read holding from SHI 10" in output
    assert "'holding-value'" in output

    client = prepare(monkeypatch, " READ_holding")

    debug_shi.debug_shi()

    assert client.read_holding_calls == ["10"]
    output = capsys.readouterr().out
    assert "Read holding from SHI 10" in output
    assert "'holding-value'" in output


def test_debug_shi_read_input(monkeypatch, capsys):
    client = prepare(monkeypatch, "read-input")

    debug_shi.debug_shi()

    assert client.read_input_calls == ["10"]
    output = capsys.readouterr().out
    assert "Read input from SHI 10" in output
    assert "'input-value'" in output


def test_debug_shi_rejects_unknown_command(monkeypatch, capsys):
    prepare(monkeypatch, "unknown")

    debug_shi.debug_shi()

    assert "Command 'unknown' not supported" in capsys.readouterr().out


def test_debug_shi_module_entry_point():
    args = Namespace(ip="192.0.2.1", cmd="unknown", target="10", value=None)
    source = Path(debug_shi.__file__).read_text(encoding="utf-8")

    with patch(
        "luxtronik.scripts.create_default_args_parser",
        return_value=FakeParser(args),
    ), patch(
        "luxtronik.scripts.get_port_from_ip_string",
        return_value=1502,
    ), patch(
        "luxtronik.shi.create_modbus_tcp",
        return_value=FakeClient(),
    ):
        exec(compile(source, debug_shi.__file__, "exec"), {"__name__": "__main__"})
