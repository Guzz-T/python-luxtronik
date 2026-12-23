from argparse import Namespace
import pytest
import runpy

import luxtronik.scripts.debug_shi as debug_shi
from luxtronik.fake import create_fake_shi
from tests.scripts.common import FakeParser, prepare

TEST_IP = "192.0.2.2"
TEST_HOLDING_TARGET = 21 # we need a writeable celsius field
TEST_INPUT_TARGET = 100 # we need a celsius field


@pytest.mark.parametrize(
"value",
[
    11.8,
    39.7,
])
def test_debug_shi_write_holding(monkeypatch, capsys, value):
    fake = prepare(monkeypatch, debug_shi, TEST_IP, 105, "write-holding", TEST_HOLDING_TARGET, f"{value}")

    assert fake[TEST_IP].fake_data.holdings.get_user(TEST_HOLDING_TARGET) != value
    assert fake[TEST_IP].fake_data.holdings.get_user(TEST_HOLDING_TARGET) is not None

    debug_shi.debug_shi()

    assert fake[TEST_IP].fake_data.holdings.get_user(TEST_HOLDING_TARGET) == value
    assert f"Write {value} to SHI holding {TEST_HOLDING_TARGET}" in capsys.readouterr().out

@pytest.mark.parametrize(
"value",
[
    66.7,
    200.1,
])
def test_debug_shi_read_holding1(monkeypatch, capsys, value):
    fake = prepare(monkeypatch, debug_shi, TEST_IP, 105, "read-holding", TEST_HOLDING_TARGET)

    fake[TEST_IP].fake_data.holdings.set_user(TEST_HOLDING_TARGET, value)

    debug_shi.debug_shi()

    output = capsys.readouterr().out
    assert f"Read holding from SHI {TEST_HOLDING_TARGET}" in output
    assert f"value: {value}" in output

@pytest.mark.parametrize(
"value",
[
    -3.7,
     4.5,
])
def test_debug_shi_read_holding2(monkeypatch, capsys, value):
    fake = prepare(monkeypatch, debug_shi, TEST_IP, 105, " READ_holding", TEST_HOLDING_TARGET)

    fake[TEST_IP].fake_data.holdings.set_user(TEST_HOLDING_TARGET, value)

    debug_shi.debug_shi()

    output = capsys.readouterr().out
    assert f"Read holding from SHI {TEST_HOLDING_TARGET}" in output
    assert f"value: {value}" in output

@pytest.mark.parametrize(
"value",
[
    20.0,
    10.0,
])
def test_debug_shi_read_input(monkeypatch, capsys, value):
    fake = prepare(monkeypatch, debug_shi, TEST_IP, 105, "read-input", TEST_INPUT_TARGET)

    fake[TEST_IP].fake_data.inputs.set_user(TEST_INPUT_TARGET, value)

    debug_shi.debug_shi()

    output = capsys.readouterr().out
    assert f"Read input from SHI {TEST_INPUT_TARGET}" in output
    assert f"value: {value}" in output

def test_debug_shi_rejects_unknown_command(monkeypatch, capsys):
    prepare(monkeypatch, debug_shi, TEST_IP, 105, "unknown", "foo")

    debug_shi.debug_shi()

    assert "Command 'unknown' not supported" in capsys.readouterr().out

def test_debug_shi_module_entry_point(monkeypatch):
    args = Namespace(ip="192.0.2.2", cmd="unknown", target="10", value=None)

    monkeypatch.setattr(
        "luxtronik.scripts.create_default_args_parser",
        lambda *a, **kw: FakeParser(args),
    )
    monkeypatch.setattr(
        "luxtronik.scripts.get_port_from_ip_string",
        lambda args, default: 1502,
    )
    monkeypatch.setattr(
        "luxtronik.shi.create_shi_via_modbus",
        lambda host, port: create_fake_shi(host, port),
    )

    runpy.run_path(debug_shi.__file__, run_name="__main__")
