
import pytest
import unittest.mock as mock

from luxtronik.cfi.constants import LUXTRONIK_DEFAULT_SOCKET_PORT
from luxtronik.cfi import CALCULATIONS_DEFINITIONS
from luxtronik import (
  Parameters,
  Calculations,
  Visibilities,
  LuxtronikConfigData,
  LuxtronikConfigInterface,
)
from luxtronik.version import VER_IGNORE, VersionRequirements
from tests.fake import FakeSocketInterface

class TestLuxtronikConfigData:

    def test_init(self):
        data1 = LuxtronikConfigData()
        assert data1.parameters is not None
        assert data1.parameters.version == VER_IGNORE
        assert data1.parameters.safe
        assert data1.calculations is not None
        assert data1.calculations.version == VER_IGNORE
        assert data1.calculations.safe
        assert data1.visibilities is not None
        assert data1.visibilities.version == VER_IGNORE
        assert data1.visibilities.safe

        data2 = LuxtronikConfigData(data1.parameters)
        assert data2.parameters is data1.parameters
        assert data2.calculations is not data1.calculations
        assert data2.visibilities is not data1.visibilities

    def test_empty(self):
        data = LuxtronikConfigData.empty((1, 2, 0, 0), False)
        assert data.parameters is not None
        assert not data.parameters.safe
        assert data.parameters.version == (1, 2, 0, 0)
        assert data.calculations is not None
        assert data.calculations.safe
        assert data.calculations.version == (1, 2, 0, 0)
        assert data.visibilities is not None
        assert data.visibilities.safe
        assert data.visibilities.version == (1, 2, 0, 0)

@mock.patch("luxtronik.cfi.interface.WAIT_TIME_AFTER_PARAMETER_WRITE", 0)
class TestLuxtronikConfigInterface:

    @staticmethod
    def create_interface(host, port=LUXTRONIK_DEFAULT_SOCKET_PORT, version=(3, 2)):
        sock = FakeSocketInterface(host, port)
        interface = LuxtronikConfigInterface(sock, version)
        return interface

    def test_auto_detect(self, monkeypatch):
        detected_version = (1, 2, 3, 4)
        monkeypatch.setattr(
            LuxtronikConfigInterface,
            "determine_version",
            classmethod(lambda cls, interface: detected_version),
        )

        interface = self.create_interface("host", 1234, "detect")

        assert interface.version == detected_version
        assert interface.lock is interface.lock
        assert interface.info.type == "CFI"
        assert interface.info.host == "host"
        assert interface.info.port == 1234

    def test_create_data(self):
        interface = self.create_interface("host", 1234)
        data = interface.create_data(safe=False)

        assert isinstance(data, LuxtronikConfigData)
        assert data.parameters.safe is False

    def test_read_version_with_no_version_fields(self, monkeypatch):
        interface = self.create_interface("host")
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

    def test_write_and_read_uses_supplied_data(self):
        interface = self.create_interface("host")
        supplied_data = LuxtronikConfigData.empty()

        read_data = interface.write_and_read(LuxtronikConfigData.empty(), supplied_data)
        assert read_data is supplied_data

    def test_read_returns_data(self):
        interface = self.create_interface("host")
        supplied_data = LuxtronikConfigData.empty()

        read_data = interface.read(supplied_data)
        assert read_data is supplied_data

        read_data = interface.read()
        assert read_data is not supplied_data
        assert isinstance(read_data, LuxtronikConfigData)

    def test_write_and_read_returns_data(self, monkeypatch):
        interface = self.create_interface("host")

        write_data = LuxtronikConfigData.empty()
        read_data = interface.write_and_read(write_data)
        assert isinstance(read_data, LuxtronikConfigData)
        assert read_data is not write_data

        supplied_data = LuxtronikConfigData.empty()
        read_data = interface.write_and_read(write_data, supplied_data)
        assert read_data is supplied_data

        read_data = interface.write_and_read(write_data)
        assert read_data is not supplied_data
        assert isinstance(read_data, LuxtronikConfigData)

    def test_parse_skips_definitions_for_other_versions(self):
        interface = self.create_interface("host", version=(1, 0, 0, 0))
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
        lux = self.create_interface('host', 3456, None)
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

    def test_read_parameters_reject_other_types(self):
        lux = self.create_interface('host', 3456, None)

        with pytest.raises(ValueError):
            lux.read_parameters(object())

    def test_write_parameters_reject_other_types(self):
        lux = self.create_interface('host', 3456, None)

        with pytest.raises(ValueError):
            lux.write_parameters(object())

    def test_write_parameter_reject_other_types(self):
        lux = self.create_interface('host', 3456, None)

        with pytest.raises(ValueError):
            lux.write_parameter(object())

    def test_read_calculations_reject_other_types(self):
        lux = self.create_interface('host', 3456, None)

        with pytest.raises(ValueError):
            lux.read_calculations(object())

    def test_read_visibilities_reject_other_types(self):
        lux = self.create_interface('host', 3456, None)

        with pytest.raises(ValueError):
            lux.read_visibilities(object())

    def test_read_reject_other_types(self):
        lux = self.create_interface('host', 3456, None)

        with pytest.raises(ValueError):
            lux.read(object())

    def test_write_reject_other_types(self):
        lux = self.create_interface('host', 3456, None)

        with pytest.raises(ValueError):
            lux.write(object())

    def test_write_and_read_reject_other_types(self):
        lux = self.create_interface('host', 3456, None)

        with pytest.raises(ValueError):
            lux.write_and_read(object())

        data = LuxtronikConfigData()
        with pytest.raises(ValueError):
            lux.write_and_read(data, object())

    def test_write_error_on_version_mismatch(self, monkeypatch):
        lux = self.create_interface('host', 3456, None)
        p = Parameters()
        p[11] = 11.0

        monkeypatch.setattr(
            VersionRequirements,
            "matches",
            lambda self, version: False
        )

        with pytest.raises(ValueError):
            lux.write_parameters(p)

    def test_write_error_on_non_safe(self):
        lux = self.create_interface('host', 3456, None)
        p = Parameters()
        p[84] = 12.0 # Celsius / non-writeable
        p[84].writeable = False

        with pytest.raises(ValueError):
            lux.write_parameters(p)
