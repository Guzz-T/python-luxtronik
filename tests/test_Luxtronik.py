from unittest.mock import patch

from luxtronik.shi.interface import LuxtronikSmartHomeData
from luxtronik import (
    LuxtronikConfigData,
    Parameters,
    Holdings,
    LuxtronikAllData,
    LuxtronikInterface,
    Luxtronik
)
from tests.fake import (
    FakeConfigInterface,
    FakeShiInterface,
    fake_determine_version
)


@patch("luxtronik.LuxtronikConfigInterface", FakeConfigInterface)
@patch("luxtronik.LuxtronikConfigInterface.read_parameters", FakeConfigInterface.read_parameters)
@patch("luxtronik.LuxtronikConfigInterface.read_visibilities", FakeConfigInterface.read_visibilities)
@patch("luxtronik.LuxtronikConfigInterface.read_calculations", FakeConfigInterface.read_calculations)
@patch("luxtronik.LuxtronikConfigInterface.write_parameters", FakeConfigInterface.write_parameters)
#@patch("luxtronik.LuxtronikConfigInterface.determine_version", fake_determine_version)
@patch("luxtronik.LuxtronikConfigInterface.write", FakeConfigInterface.write)
@patch("luxtronik.LuxtronikSmartHomeInterface", FakeShiInterface)
@patch("luxtronik.LuxtronikSmartHomeInterface.read_inputs", FakeShiInterface.read_inputs)
@patch("luxtronik.LuxtronikSmartHomeInterface.read_holdings", FakeShiInterface.read_holdings)
@patch("luxtronik.LuxtronikSmartHomeInterface.determine_version", fake_determine_version)
class TestLuxtronik:

    def test_if_init(self):
        lux = LuxtronikInterface('host', 1234, 5678)

        assert lux.info.long_desc == "Lux/host:1234;5678/3.99.11.0"
        assert lux.version == (3, 99, 11, 0)

    def test_if_lock(self):
        lux = LuxtronikInterface('host', 1234, 5678, 'ignore')
        lux.lock.acquire(blocking=False)
        lux.lock.acquire(blocking=False)
        lux.lock.release()
        lux.lock.release()

    def test_if_create_all_data(self):
        lux = LuxtronikInterface('host', 1234, 5678, 'ignore')

        data = lux.create_all_data()
        assert type(data) is LuxtronikAllData

        data = lux.create_data()
        assert type(data) is LuxtronikAllData

    def test_if_read_version(self):
        lux = LuxtronikInterface('host', 1234, 5678, 'ignore')
        expected_version = (1, 2, 3, 4)

        with patch(
            "luxtronik.LuxtronikConfigInterface.read_version",
            return_value=expected_version,
        ) as read_version:
            assert lux.read_version() == expected_version

        read_version.assert_called_once_with(lux)

    def test_if_read_all(self):
        FakeConfigInterface.reset()
        FakeShiInterface.reset()
        lux = LuxtronikInterface('host', 1234, 5678, 'ignore')

        assert FakeConfigInterface.read_counter == 0
        assert FakeShiInterface.read_counter == 0

        data1 = lux.read_all()
        assert type(data1) is LuxtronikAllData
        assert data1.parameters.get(0).raw == 2
        assert data1.inputs[0].raw == 3
        assert FakeConfigInterface.read_counter == 3
        assert FakeShiInterface.read_counter == 2

        data2 = lux.read(data1)
        assert data2 is data1
        assert FakeConfigInterface.read_counter == 6
        assert FakeShiInterface.read_counter == 4

    def test_if_write_all(self):
        FakeConfigInterface.reset()
        FakeShiInterface.reset()
        lux = LuxtronikInterface('host', 1234, 5678, 'ignore')

        assert FakeConfigInterface.write_counter == 0
        assert FakeShiInterface.write_counter == 0

        p = Parameters()
        result = lux.write_all(p)
        assert result is True
        assert FakeConfigInterface.write_counter == 1
        assert FakeShiInterface.write_counter == 0

        d = LuxtronikAllData()
        data = lux.write_and_read(p, d)
        assert data is d
        assert data.inputs[0].raw == 3
        assert FakeConfigInterface.write_counter == 2
        assert FakeShiInterface.write_counter == 0

        h = Holdings()
        result = lux.write_all(h)
        assert result is True
        assert FakeConfigInterface.write_counter == 2
        assert FakeShiInterface.write_counter == 1

        s = LuxtronikSmartHomeData()
        result = lux.write(s)
        assert result is True
        assert FakeConfigInterface.write_counter == 2
        assert FakeShiInterface.write_counter == 2

        a = LuxtronikConfigData()
        result = lux.write(a)
        assert result is True
        assert FakeConfigInterface.write_counter == 3
        assert FakeShiInterface.write_counter == 2

        result = lux.write_all(None)
        assert result is False
        assert FakeConfigInterface.write_counter == 3
        assert FakeShiInterface.write_counter == 2

        d = LuxtronikAllData()
        data = lux.write_and_read(d, d)
        assert data is d
        assert data.inputs[0].raw == 3
        assert FakeConfigInterface.write_counter == 4
        assert FakeShiInterface.write_counter == 3

    def test_write_propagates_cfi_and_shi_failures(self, monkeypatch):
        lux = LuxtronikInterface('host', 1234, 5678, 'ignore')
        monkeypatch.setattr(FakeConfigInterface, "write", lambda self, data: False)
        assert lux.write(LuxtronikAllData()) is False

        monkeypatch.setattr(FakeConfigInterface, "write_parameters", lambda self, data: False)
        assert lux.write(Parameters()) is False

        monkeypatch.setattr(FakeShiInterface, "write_holdings", lambda self, data: False)
        assert lux.write(Holdings()) is False

    def test_write_and_read_returns_data_when_read_data_is_omitted(self):
        lux = LuxtronikInterface('host', 1234, 5678, 'ignore')

        result = lux.write_and_read(Parameters())

        assert isinstance(result, LuxtronikAllData)
        assert result.inputs[0].raw == 3

    def test_write_and_read_returns_data_when_read_fails(self, monkeypatch):
        lux = LuxtronikInterface('host', 1234, 5678, 'ignore')
        monkeypatch.setattr(FakeConfigInterface, "read", lambda self, data: None)

        result = lux.write_and_read(Parameters())

        assert isinstance(result, LuxtronikAllData)

    def test_lux_init(self):
        lux = Luxtronik('host', 1234, 5678)

        assert isinstance(lux, LuxtronikAllData)
        assert isinstance(lux.interface, LuxtronikInterface)

    def test_read(self):
        FakeConfigInterface.reset()
        FakeShiInterface.reset()
        lux = Luxtronik('host', 1234, 5678)

        # 1x via the automatic version detection (only CFI)
        # 3x via the data initialization
        assert FakeConfigInterface.read_counter == 1 + 3
        # 2x via the data initialization
        assert FakeShiInterface.read_counter == 2

        assert lux.read() is lux
        assert lux.parameters.get(0).raw == 2
        assert lux.inputs[0].raw == 3
        assert FakeConfigInterface.read_counter == 1 + 3 + 3
        assert FakeShiInterface.read_counter == 2 + 2

    def test_read_parameters(self):
        FakeConfigInterface.reset()
        FakeShiInterface.reset()
        lux = Luxtronik('host', 1234, 5678)

        # see comments in test_read
        assert FakeConfigInterface.read_counter == 1 + 3
        assert FakeShiInterface.read_counter == 2

        lux.read_parameters()
        assert lux.parameters.get(0).raw == 2
        assert lux.inputs[0].raw == 3
        assert FakeConfigInterface.read_counter == 1 + 3 + 1
        assert FakeShiInterface.read_counter == 2

    def test_read_visibilities(self):
        FakeConfigInterface.reset()
        FakeShiInterface.reset()
        lux = Luxtronik('host', 1234, 5678)

        # see comments in test_read
        assert FakeConfigInterface.read_counter == 1 + 3
        assert FakeShiInterface.read_counter == 2

        lux.read_visibilities()
        assert lux.visibilities.get(0).raw == 4
        assert lux.inputs[0].raw == 3
        assert FakeConfigInterface.read_counter == 1 + 3 + 1
        assert FakeShiInterface.read_counter == 2

    def test_read_calculations(self):
        FakeConfigInterface.reset()
        FakeShiInterface.reset()
        lux = Luxtronik('host', 1234, 5678)

        # see comments in test_read
        assert FakeConfigInterface.read_counter == 1 + 3
        assert FakeShiInterface.read_counter == 2

        lux.read_calculations()
        assert lux.calculations.get(0).raw == 6
        assert lux.inputs[0].raw == 3
        assert FakeConfigInterface.read_counter == 1 + 3 + 1
        assert FakeShiInterface.read_counter == 2

    def test_read_inputs(self):
        FakeConfigInterface.reset()
        FakeShiInterface.reset()
        lux = Luxtronik('host', 1234, 5678)

        # see comments in test_read
        assert FakeConfigInterface.read_counter == 1 + 3
        assert FakeShiInterface.read_counter == 2

        lux.read_inputs()
        assert lux.parameters.get(0).raw == 2
        assert lux.inputs[0].raw == 3
        assert FakeConfigInterface.read_counter == 1 + 3
        assert FakeShiInterface.read_counter == 2 + 1

    def test_read_holdings(self):
        FakeConfigInterface.reset()
        FakeShiInterface.reset()
        lux = Luxtronik('host', 1234, 5678)

        # see comments in test_read
        assert FakeConfigInterface.read_counter == 1 + 3
        assert FakeShiInterface.read_counter == 2

        lux.read_holdings()
        assert lux.parameters.get(0).raw == 2
        assert lux.holdings[1].raw == 5
        assert FakeConfigInterface.read_counter == 1 + 3
        assert FakeShiInterface.read_counter == 2 + 1

    def test_write(self):
        FakeConfigInterface.reset()
        FakeShiInterface.reset()
        lux = Luxtronik('host', 1234, 5678)

        # see comments in test_read
        assert FakeConfigInterface.write_counter == 0
        assert FakeConfigInterface.read_counter == 1 + 3
        assert FakeShiInterface.write_counter == 0
        assert FakeShiInterface.read_counter == 2

        result = lux.write()
        assert result
        assert FakeConfigInterface.write_counter == 1
        assert FakeConfigInterface.read_counter == 1 + 3
        assert FakeShiInterface.write_counter == 1
        assert FakeShiInterface.read_counter == 2

        data = LuxtronikAllData()
        result = lux.write(data)
        assert result
        assert FakeConfigInterface.write_counter == 2
        assert FakeConfigInterface.read_counter == 1 + 3
        assert FakeShiInterface.write_counter == 2
        assert FakeShiInterface.read_counter == 2

    def test_write_and_read(self):
        FakeConfigInterface.reset()
        FakeShiInterface.reset()
        lux = Luxtronik('host', 1234, 5678)

        # see comments in test_read
        assert FakeConfigInterface.write_counter == 0
        assert FakeConfigInterface.read_counter == 1 + 3
        assert FakeShiInterface.write_counter == 0
        assert FakeShiInterface.read_counter == 2

        result = lux.write_and_read()
        assert result is lux
        assert FakeConfigInterface.write_counter == 1
        assert FakeConfigInterface.read_counter == 1 + 3 + 3
        assert FakeShiInterface.write_counter == 1
        assert FakeShiInterface.read_counter == 2 + 2

        data = LuxtronikAllData()
        result = lux.write_and_read(data)
        assert result is lux
        assert FakeConfigInterface.write_counter == 2
        assert FakeConfigInterface.read_counter == 1 + 3 + 3 + 3
        assert FakeShiInterface.write_counter == 2
        assert FakeShiInterface.read_counter == 2 + 2 + 2
