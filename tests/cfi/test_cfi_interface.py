
import logging
import socket
from unittest.mock import Mock

from luxtronik.cfi import CALCULATIONS_DEFINITIONS
from luxtronik import (
  Parameters,
  Calculations,
  Visibilities,
  LuxtronikData,
  LuxtronikSocketInterface,
)
from luxtronik.version import VER_IGNORE

class TestLuxtronikConfigData:

    def test_init(self):
        data1 = LuxtronikData()
        assert data1.parameters is not None
        assert data1.parameters.version == VER_IGNORE
        assert data1.parameters.safe
        assert data1.calculations is not None
        assert data1.calculations.version == VER_IGNORE
        assert data1.calculations.safe
        assert data1.visibilities is not None
        assert data1.visibilities.version == VER_IGNORE
        assert data1.visibilities.safe

        data2 = LuxtronikData(data1.parameters)
        assert data2.parameters is data1.parameters
        assert data2.calculations is not data1.calculations
        assert data2.visibilities is not data1.visibilities

    def test_empty(self):
        data = LuxtronikData.empty((1, 2, 0, 0), False)
        assert data.parameters is not None
        assert not data.parameters.safe
        assert data.parameters.version == (1, 2, 0, 0)
        assert data.calculations is not None
        assert data.calculations.safe
        assert data.calculations.version == (1, 2, 0, 0)
        assert data.visibilities is not None
        assert data.visibilities.safe
        assert data.visibilities.version == (1, 2, 0, 0)

class TestLuxtronikSocketInterface:

    def test_write_rejects_non_parameters(self):
        interface = LuxtronikSocketInterface("host", 1234, (3, 2))

        assert interface._write(object()) is False

    def test_auto_detect(self, monkeypatch):
        detected_version = (1, 2, 3, 4)
        monkeypatch.setattr(
            LuxtronikSocketInterface,
            "determine_version",
            classmethod(lambda cls, host, port: detected_version),
        )

        interface = LuxtronikSocketInterface("host", 1234, "detect")

        assert interface.version == detected_version
        assert interface.lock is interface.lock
        assert interface.info.type == "CFI"
        assert interface.info.host == "host"
        assert interface.info.port == 1234

    def test_create_data(self):
        interface = LuxtronikSocketInterface("host", 1234, (3, 2))
        data = interface.create_data(safe=False)
        assert data.parameters.safe is False

    def test_read_version_with_no_version_fields(self, monkeypatch):
        interface = LuxtronikSocketInterface("host")
        monkeypatch.setattr(
            interface,
            "read_calculations",
            lambda: Calculations.empty(),
        )

        assert interface.read_version() is VER_IGNORE

        monkeypatch.setattr(
            CALCULATIONS_DEFINITIONS,
            "get_version_definitions",
            lambda version: [],
        )

        assert interface.read_version() is VER_IGNORE

    def test_write_and_read_uses_supplied_data(self, monkeypatch):
        interface = LuxtronikSocketInterface("host")
        data = LuxtronikData.empty()
        monkeypatch.setattr(
            interface,
            "_with_lock_and_connect",
            lambda func, *args, **kwargs: args[-1],
        )

        assert interface.write_and_read(Parameters.empty(), data) is data

    def test_read_returns_data(self, monkeypatch):
        interface = LuxtronikSocketInterface("host")
        data = LuxtronikData.empty()
        monkeypatch.setattr(
            interface,
            "_with_lock_and_connect",
            lambda func, *args, **kwargs: args[-1],
        )

        assert interface.read(data) is data
        assert isinstance(interface.read(), LuxtronikData)

    def test_write_and_read_returns_data(self, monkeypatch):
        interface = LuxtronikSocketInterface("host")
        monkeypatch.setattr(
            interface,
            "_with_lock_and_connect",
            lambda func, *args, **kwargs: args[-1],
        )

        write_data = Parameters.empty()
        read_data = interface.write_and_read(write_data)
        assert isinstance(read_data, LuxtronikData)
        assert read_data is not write_data

        supplied_data = LuxtronikData.empty()
        assert interface.write_and_read(write_data, supplied_data) is supplied_data
        assert isinstance(interface.write_and_read(write_data), LuxtronikData)

    def test_connection_socket_errors(self, monkeypatch):
        class SocketContext:
            def __enter__(self):
                return self

            def __exit__(self, exception_type, exception, traceback):
                return False

        interface = LuxtronikSocketInterface("host")
        monkeypatch.setattr(socket, "create_connection", lambda: SocketContext())

        def gaierror():
            raise socket.gaierror("gaierror")

        assert interface._with_lock_and_connect(gaierror) is None
        assert interface._socket is None

        def RefusedError():
            raise ConnectionRefusedError("RefusedError")

        assert interface._with_lock_and_connect(RefusedError) is None
        assert interface._socket is None

        def Exception():
            raise Exception("Exception")

        assert interface._with_lock_and_connect(Exception) is None
        assert interface._socket is None

        monkeypatch.setattr(interface, "_connect", lambda: SocketContext())

        def timeout():
            raise socket.timeout("timed out")

        assert interface._with_lock_and_connect(timeout) is None
        assert interface._socket is None

        def OSError():
            raise OSError("OSError")

        assert interface._with_lock_and_connect(OSError) is None
        assert interface._socket is None

        def Exception():
            raise Exception("Exception")

        assert interface._with_lock_and_connect(Exception) is None
        assert interface._socket is None

    def test_do_write_raw_rejects_non_integer_arguments(self):
        interface = LuxtronikSocketInterface("host")

        assert not interface._do_write_raw("invalid", 1, 1)
        assert not interface._do_write_raw(1, "invalid", 1)
        assert not interface._do_write_raw(1, 1, "invalid")

    def test_read_bytes_retries_partial_reads(self, caplog):
        interface = LuxtronikSocketInterface("host")
        interface._socket = Mock()
        interface._socket.recv.side_effect = [b"ab", b"cd"]

        with caplog.at_level(logging.DEBUG):
            assert interface._read_bytes(4) == b"abcd"
        assert "CFI/host: received 2 bytes out of 4 bytes" in caplog.text

    def test_parse_skips_definitions_for_other_versions(self):
        interface = LuxtronikSocketInterface("host", version=(1, 0, 0, 0))
        parameters = Parameters()
        definition = next(
            definition
            for definition in parameters.definitions
            if not definition.version.matches(interface.version)
        )
        field = parameters.data.get(definition)
        field.raw = 1

        interface._parse(parameters, [])

        assert field.raw == 1

    def test_parse(self):
        lux = LuxtronikSocketInterface('host')
        parameters = Parameters()
        calculations = Calculations()
        visibilities = Visibilities()

        n = 2000
        t = list(range(0, n + 1))

        parameters[0].write_pending = True
        lux._parse(parameters, t)
        p = parameters.get(n)
        assert p.name == f"unknown_parameter_{n}"
        assert p.raw == n
        assert not p.write_pending

        calculations[0].write_pending = True
        lux._parse(calculations, t)
        c = calculations.get(n)
        assert c.name == f"unknown_calculation_{n}"
        assert c.raw == n
        assert not c.write_pending

        visibilities[0].write_pending = True
        lux._parse(visibilities, t)
        v = visibilities.get(n)
        assert v.name == f"unknown_visibility_{n}"
        assert v.raw == n
        assert not v.write_pending

        n = 10
        t = list(range(0, n + 1))

        parameters[0].write_pending = True
        parameters[20].write_pending = True
        parameters[40].write_pending = True
        lux._parse(parameters, t)
        for definition, field in parameters.data.items():
            #if definition.index > n:
            #    assert field.raw is None # no update
            assert not field.write_pending

        calculations[0].write_pending = True
        calculations[20].write_pending = True
        calculations[40].write_pending = True
        lux._parse(calculations, t)
        for definition, field in calculations.data.items():
            #if definition.index > n:
            #    assert field.raw is None # no update
            assert not field.write_pending

        visibilities[0].write_pending = True
        visibilities[20].write_pending = True
        visibilities[40].write_pending = True
        lux._parse(visibilities, t)
        for definition, field in visibilities.data.items():
            #if definition.index > n:
            #    assert field.raw is None # no update
            assert not field.write_pending
