
"""Helpers for patching real Luxtronik constructors to use fake transports."""

from luxtronik.cfi import LuxtronikSocketInterface
from luxtronik.cfi.constants import LUXTRONIK_DEFAULT_SOCKET_PORT
import luxtronik.cfi.interface as cfi_interface

from luxtronik.shi import LuxtronikModbusInterface
from luxtronik.shi.constants import (
    LUXTRONIK_DEFAULT_MODBUS_PORT,
    LUXTRONIK_DEFAULT_MODBUS_TIMEOUT,
)
import luxtronik.shi.modbus as shi_modbus

from luxtronik.fake.fake_modbus import LuxtronikFakeModbusInterface
from luxtronik.fake.fake_socket import LuxtronikFakeSocketInterface


def _passthrough_new(cls, *args, **kwargs):
    """Create an instance without forwarding constructor arguments."""
    return object.__new__(cls)


def _ensure_safe_new(base_class):
    """Provide an argument-tolerant ``__new__`` before it is monkeypatched."""
    if "__new__" not in base_class.__dict__:
        base_class.__new__ = staticmethod(_passthrough_new)


def apply_socket_mock(monkeypatch, env):
    """
    Patch the CFI raw-interface constructor to create fake transports.

    Args:
        monkeypatch: Pytest monkeypatch fixture or compatible object.
        env (LuxtronikFakeEnvironment): Environment providing per-host fake state.
    """
    _ensure_safe_new(LuxtronikSocketInterface)

    class FakeSocketConstructor(LuxtronikFakeSocketInterface):
        def __init__(self, host, port=LUXTRONIK_DEFAULT_SOCKET_PORT):
            """Initialize a fake socket using the environment entry for host."""
            super().__init__(host, port, env.get(host))

    def create_socket(cls, *args, **kwargs):
        """Return the fake subclass for the real CFI raw-interface class."""
        if cls is LuxtronikSocketInterface:
            return object.__new__(FakeSocketConstructor)
        return object.__new__(cls)

    monkeypatch.setattr(
        LuxtronikSocketInterface,
        "__new__",
        staticmethod(create_socket),
    )
    monkeypatch.setattr(
        cfi_interface,
        "WAIT_TIME_AFTER_PARAMETER_WRITE",
        0,
    )


def apply_modbus_mock(monkeypatch, env):
    """
    Patch the SHI Modbus constructor to create fake transports.

    Args:
        monkeypatch: Pytest monkeypatch fixture or compatible object.
        env (LuxtronikFakeEnvironment): Environment providing per-host fake state.
    """
    _ensure_safe_new(LuxtronikModbusInterface)

    class FakeModbusConstructor(LuxtronikFakeModbusInterface):
        def __init__(
            self,
            host,
            port=LUXTRONIK_DEFAULT_MODBUS_PORT,
            timeout=LUXTRONIK_DEFAULT_MODBUS_TIMEOUT,
        ):
            """Initialize a fake Modbus transport using the host's fake state."""
            super().__init__(host, port, env.get(host))

    def create_modbus(cls, *args, **kwargs):
        """Return the fake subclass for the real Modbus interface class."""
        if cls is LuxtronikModbusInterface:
            return object.__new__(FakeModbusConstructor)
        return object.__new__(cls)

    monkeypatch.setattr(
        LuxtronikModbusInterface,
        "__new__",
        staticmethod(create_modbus),
    )
    monkeypatch.setattr(
        shi_modbus,
        "LUXTRONIK_WAIT_TIME_AFTER_HOLDING_WRITE",
        0,
    )


def apply_mocks(monkeypatch, env):
    """
    Patch both CFI and SHI constructors to use fake transports.

    Args:
        monkeypatch: Pytest monkeypatch fixture or compatible object.
        env (LuxtronikFakeEnvironment): Environment providing per-host fake state.
    """
    apply_socket_mock(monkeypatch, env)
    apply_modbus_mock(monkeypatch, env)
