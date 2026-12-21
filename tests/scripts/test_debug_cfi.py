from argparse import Namespace
import runpy
from unittest.mock import patch

import luxtronik.scripts.debug_cfi as debug_cfi


class FakeParser:
    def __init__(self, args):
        self.args = args

    def add_argument(self, *args, **kwargs):
        pass

    def parse_args(self):
        return self.args


class FakeClient:
    def __init__(self):
        self.write_parameter_calls = []

    def write_parameter(self, target, value):
        self.write_parameter_calls.append((target, value))

    def read_parameters(self):
        return {"10": "parameter-value"}

    def read_calculations(self):
        return {"10": "calculation-value"}

    def read_visibilities(self):
        return {"10": "visibility-value"}


def prepare(monkeypatch, cmd, value=None):
    args = Namespace(ip="192.0.2.1", cmd=cmd, target="10", value=value)
    client = FakeClient()

    monkeypatch.setattr(
        debug_cfi,
        "create_default_args_parser",
        lambda *unused_args, **unused_kwargs: FakeParser(args),
    )
    monkeypatch.setattr(
        debug_cfi,
        "get_port_from_ip_string",
        lambda args, default_port: 1502,
    )
    monkeypatch.setattr(
        debug_cfi,
        "LuxtronikConfigInterface",
        lambda host, port: client,
    )
    return client


def test_debug_cfi_write_parameter(monkeypatch, capsys):
    client = prepare(monkeypatch, "write-param", "12.5")

    debug_cfi.debug_cfi()

    assert client.write_parameter_calls == [("10", 12)]
    assert "Write 12.5 to CFI parameter 10" in capsys.readouterr().out

    client = prepare(monkeypatch, "write_PARAM", "12.5")

    debug_cfi.debug_cfi()

    assert client.write_parameter_calls == [("10", 12)]
    assert "Write 12.5 to CFI parameter 10" in capsys.readouterr().out


def test_debug_cfi_read_parameter(monkeypatch, capsys):
    prepare(monkeypatch, "read-param")

    debug_cfi.debug_cfi()

    output = capsys.readouterr().out
    assert "Read parameter from CFI 10" in output
    assert "'parameter-value'" in output


def test_debug_cfi_read_calculation(monkeypatch, capsys):
    prepare(monkeypatch, "read-calc")

    debug_cfi.debug_cfi()

    output = capsys.readouterr().out
    assert "Read calculation from CFI 10" in output
    assert "'calculation-value'" in output


def test_debug_cfi_read_visibility(monkeypatch, capsys):
    prepare(monkeypatch, "read-visi")

    debug_cfi.debug_cfi()

    output = capsys.readouterr().out
    assert "Read visibilities from CFI 10" in output
    assert "'visibility-value'" in output


def test_debug_cfi_rejects_unknown_command(monkeypatch, capsys):
    prepare(monkeypatch, "unknown")

    debug_cfi.debug_cfi()

    assert "Command 'unknown' not supported" in capsys.readouterr().out


def test_debug_cfi_module_entry_point(monkeypatch):
    args = Namespace(ip="192.0.2.1", cmd="unknown", target="10", value=None)
    monkeypatch.setattr(
        debug_cfi,
        "create_default_args_parser",
        lambda *unused_args, **unused_kwargs: FakeParser(args),
    )

    with patch("luxtronik.scripts.create_default_args_parser", return_value=FakeParser(args)), patch(
        "luxtronik.scripts.get_port_from_ip_string",
        return_value=1502,
    ), patch(
        "luxtronik.LuxtronikConfigInterface",
        return_value=FakeClient(),
    ):
        runpy.run_path(debug_cfi.__file__, run_name="__main__")
