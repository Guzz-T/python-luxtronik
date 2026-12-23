from argparse import Namespace
import pytest
import runpy

import luxtronik.scripts.debug_cfi as debug_cfi
from luxtronik.fake import create_fake_cfi
from tests.scripts.common import FakeParser, prepare

TEST_IP = "192.0.2.1"
TEST_PARAM_TARGET = 11 # we need a writeable celsius field
TEST_CALC_TARGET = 10 # we need a celsius field
TEST_VISI_TARGET = 10 # we need a unknown field


@pytest.mark.parametrize(
"value",
[
    12.5,
    44.4,
])
def test_debug_cfi_write_parameter(monkeypatch, capsys, value):
    fake = prepare(monkeypatch, debug_cfi, TEST_IP, 105, "write-param", TEST_PARAM_TARGET, f"{value}")

    assert fake[TEST_IP].fake_data.parameters.get_user(TEST_PARAM_TARGET) != value
    assert fake[TEST_IP].fake_data.parameters.get_user(TEST_PARAM_TARGET) is not None

    debug_cfi.debug_cfi()

    assert fake[TEST_IP].fake_data.parameters.get_user(TEST_PARAM_TARGET) == value
    assert f"Write {value} to CFI parameter {TEST_PARAM_TARGET}" in capsys.readouterr().out

@pytest.mark.parametrize(
"value",
[
    66.7,
    200.1,
])
def test_debug_cfi_read_parameter(monkeypatch, capsys, value):
    fake = prepare(monkeypatch, debug_cfi, TEST_IP, 105, "read-param", TEST_PARAM_TARGET)

    fake[TEST_IP].fake_data.parameters.set_user(TEST_PARAM_TARGET, value)

    debug_cfi.debug_cfi()

    output = capsys.readouterr().out
    assert f"Read parameter from CFI {TEST_PARAM_TARGET}" in output
    assert f"value: {value}" in output

@pytest.mark.parametrize(
"value",
[
    88.8,
    -13.2,
])
def test_debug_cfi_read_calculation(monkeypatch, capsys, value):
    fake = prepare(monkeypatch, debug_cfi, TEST_IP, 105, "read-calc", TEST_CALC_TARGET)

    fake[TEST_IP].fake_data.calculations.set_user(TEST_CALC_TARGET, value)

    debug_cfi.debug_cfi()

    output = capsys.readouterr().out
    assert f"Read calculation from CFI {TEST_CALC_TARGET}" in output
    assert f"value: {value}" in output

@pytest.mark.parametrize(
"value",
[
    1,
    0,
])
def test_debug_cfi_read_visibility(monkeypatch, capsys, value):
    fake = prepare(monkeypatch, debug_cfi, TEST_IP, 105, "read-visi", TEST_VISI_TARGET)

    fake[TEST_IP].fake_data.visibilities.set_user(TEST_VISI_TARGET, value)

    debug_cfi.debug_cfi()

    output = capsys.readouterr().out
    assert f"Read visibilities from CFI {TEST_VISI_TARGET}" in output
    assert f"value: {value}" in output

def test_debug_cfi_rejects_unknown_command(monkeypatch, capsys):
    prepare(monkeypatch, debug_cfi, TEST_IP, 105, "unknown", "foo")

    debug_cfi.debug_cfi()

    assert "Command 'unknown' not supported" in capsys.readouterr().out

def test_debug_cfi_module_entry_point(monkeypatch):
    args = Namespace(ip="192.0.2.1", cmd="unknown", target="10", value=None)

    monkeypatch.setattr(
        "luxtronik.scripts.create_default_args_parser",
        lambda *a, **kw: FakeParser(args),
    )
    monkeypatch.setattr(
        "luxtronik.scripts.get_port_from_ip_string",
        lambda args, default: 1502,
    )
    monkeypatch.setattr(
        "luxtronik.cfi.create_cfi_via_socket",
        lambda host, port: create_fake_cfi(host, port),
    )

    runpy.run_path(debug_cfi.__file__, run_name="__main__")
