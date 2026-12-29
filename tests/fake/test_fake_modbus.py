
import pytest

from luxtronik.exceptions import LuxConnectionError, LuxDataTransferError

from luxtronik.fake import LuxtronikFake
from luxtronik.fake.fake_heatpump import LuxtronikFakeHeatPump
from luxtronik.fake.fake_modbus import LuxtronikFakeModbusInterface


class TestFakeModbus:

    fake = LuxtronikFake.patch_global(pytest, "class")

    def test_init(self):
        fake_heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, fake_heatpump)

        assert modbus.fake_data is fake_heatpump.data
        assert modbus.fake_errors is fake_heatpump.errors.modbus
        assert modbus.fake_transmissions is fake_heatpump.transmissions.modbus
        assert modbus._client is not None

    def test_connect_errors(self):
        fake_heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, fake_heatpump)

        assert modbus.read_holdings(10000, 1) is not None

        modbus.fake_errors.connection_error = True
        with pytest.raises(LuxConnectionError):
            modbus.read_holdings(10000, 1)

        modbus.fake_errors.connection_error = ValueError("value error")
        with pytest.raises(ValueError):
            modbus.read_holdings(10000, 1)

        modbus.fake_errors.connection_error = None

        assert modbus.read_holdings(10000, 1) is not None

    def test_disconnect_errors(self):
        fake_heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, fake_heatpump)

        assert modbus.read_holdings(10000, 1) is not None

        modbus.fake_errors.disconnection_error = True
        with pytest.raises(LuxConnectionError):
            modbus.read_holdings(10000, 1)

        modbus.fake_errors.disconnection_error = ValueError("value error")
        with pytest.raises(ValueError):
            modbus.read_holdings(10000, 1)

        modbus.fake_errors.disconnection_error = None

        assert modbus.read_holdings(10000, 1) is not None

    def test_read_inputs_errors(self):
        fake_heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, fake_heatpump)

        assert modbus.read_inputs(10000, 1) is not None

        modbus.fake_errors.read_error = True
        with pytest.raises(LuxDataTransferError):
            modbus.read_inputs(10000, 1)

        modbus.fake_errors.read_error = ValueError("value error")
        with pytest.raises(ValueError):
            modbus.read_inputs(10000, 1)

        modbus.fake_errors.read_error = None

        assert modbus.read_inputs(10000, 1) is not None

    def test_read_holdings_errors(self):
        fake_heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, fake_heatpump)

        assert modbus.read_holdings(10000, 1) is not None

        modbus.fake_errors.read_error = True
        with pytest.raises(LuxDataTransferError):
            modbus.read_holdings(10000, 1)

        modbus.fake_errors.read_error = ValueError("value error")
        with pytest.raises(ValueError):
            modbus.read_holdings(10000, 1)

        modbus.fake_errors.read_error = None

        assert modbus.read_holdings(10000, 1) is not None

    def test_write_errors(self):
        fake_heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, fake_heatpump)

        assert modbus.write_holdings(10000, 1) is None

        modbus.fake_errors.write_error = True
        with pytest.raises(LuxDataTransferError):
            modbus.write_holdings(10000, 1)

        modbus.fake_errors.write_error = ValueError("value error")
        with pytest.raises(ValueError):
            modbus.write_holdings(10000, 1)

        modbus.fake_errors.write_error = None

        assert modbus.write_holdings(10000, 1) is None

    def test_read_inputs(self):
        fake_heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, fake_heatpump)

        fake_heatpump.data.inputs.set_raw(2, [10, 12])
        assert modbus.read_inputs(10002, 2) == [10, 12]

    def test_read_inputs_invalid(self):
        fake_heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, fake_heatpump)

        fake_heatpump.data.inputs.set_raw(2, [None, 12])
        with pytest.raises(LuxDataTransferError):
            modbus.read_inputs(10002, 2)

    def test_read_holdings(self):
        fake_heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, fake_heatpump)

        fake_heatpump.data.holdings.set_raw(2, [11, 13])
        assert modbus.read_holdings(10002, 2) == [11, 13]

    def test_read_holdings_invalid(self):
        fake_heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, fake_heatpump)

        fake_heatpump.data.holdings.set_raw(2, [11, None])
        with pytest.raises(LuxDataTransferError):
            modbus.read_holdings(10002, 2)

    def test_write_holdings(self):
        fake_heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, fake_heatpump)

        fake_heatpump.data.holdings.set_raw(2, [21, 22])
        assert fake_heatpump.data.holdings.get_raw(2, 2) == [21, 22]
        assert modbus.write_holdings(10002, [33, 34]) is None
        assert fake_heatpump.data.holdings.get_raw(2, 2) == [33, 34]

    def test_write_holdings_invalid(self):
        fake_heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, fake_heatpump)

        fake_heatpump.data.holdings.set_raw(2, [23, None])
        assert fake_heatpump.data.holdings.get_raw(2, 2) == [23, None]
        with pytest.raises(LuxDataTransferError):
            modbus.write_holdings(10002, [37, 38])
        # Using a real heat pump field 2 ("37") would be written, but that is ok
        assert fake_heatpump.data.holdings.get_raw(2, 2) == [23, None]
