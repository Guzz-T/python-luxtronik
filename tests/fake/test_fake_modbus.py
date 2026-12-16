
import pytest

from luxtronik.fake.fake_heatpump import LuxtronikFakeHeatPump
from luxtronik.fake.fake_modbus import LuxtronikFakeModbusInterface


class TestFakeModbus:

    def test_init(self):
        heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, heatpump)

        assert modbus.fake_data is heatpump.fake_data
        assert modbus.fake_errors is heatpump.fake_errors.modbus
        assert modbus._client is not None

    def test_connect_errors(self):
        heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, heatpump)

        assert modbus.read_holdings(10000, 1) is not None

        modbus.fake_errors.connection_error = True
        assert modbus.read_holdings(10000, 1) is None

        modbus.fake_errors.connection_error = ValueError("value error")
        with pytest.raises(ValueError):
            modbus.read_holdings(10000, 1)

        modbus.fake_errors.connection_error = None

        assert modbus.read_holdings(10000, 1) is not None

    def test_disconnect_errors(self):
        heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, heatpump)

        assert modbus.read_holdings(10000, 1) is not None

        modbus.fake_errors.disconnection_error = True
        assert modbus.read_holdings(10000, 1) is None

        modbus.fake_errors.disconnection_error = ValueError("value error")
        with pytest.raises(ValueError):
            modbus.read_holdings(10000, 1)

        modbus.fake_errors.disconnection_error = None

        assert modbus.read_holdings(10000, 1) is not None

    def test_read_inputs_errors(self):
        heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, heatpump)

        assert modbus.read_inputs(10000, 1) is not None

        modbus.fake_errors.read_error = True
        assert modbus.read_inputs(10000, 1) is None

        modbus.fake_errors.read_error = ValueError("value error")
        assert modbus.read_inputs(10000, 1) is None

        modbus.fake_errors.read_error = None

        assert modbus.read_inputs(10000, 1) is not None

    def test_read_holdings_errors(self):
        heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, heatpump)

        assert modbus.read_holdings(10000, 1) is not None

        modbus.fake_errors.read_error = True
        assert modbus.read_holdings(10000, 1) is None

        modbus.fake_errors.read_error = ValueError("value error")
        assert modbus.read_holdings(10000, 1) is None

        modbus.fake_errors.read_error = None

        assert modbus.read_holdings(10000, 1) is not None

    def test_write_errors(self):
        heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, heatpump)

        assert modbus.write_holdings(10000, 1) is True

        modbus.fake_errors.write_error = True
        assert modbus.write_holdings(10000, 1) is False

        modbus.fake_errors.write_error = ValueError("value error")
        assert modbus.write_holdings(10000, 1) is False

        modbus.fake_errors.write_error = None

        assert modbus.write_holdings(10000, 1) is True

    def test_read_inputs(self):
        heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, heatpump)

        heatpump.fake_data.inputs.set_raw(2, [10, 12])
        assert modbus.read_inputs(10002, 2) == [10, 12]

    def test_read_inputs_invalid(self):
        heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, heatpump)

        heatpump.fake_data.inputs.set_raw(2, [None, 12])
        assert modbus.read_inputs(10002, 2) is None

    def test_read_holdings(self):
        heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, heatpump)

        heatpump.fake_data.holdings.set_raw(2, [11, 13])
        assert modbus.read_holdings(10002, 2) == [11, 13]

    def test_read_holdings_invalid(self):
        heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, heatpump)

        heatpump.fake_data.holdings.set_raw(2, [11, None])
        assert modbus.read_holdings(10002, 2) is None

    def test_write_holdings(self):
        heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, heatpump)

        heatpump.fake_data.holdings.set_raw(2, [21, 22])
        assert heatpump.fake_data.holdings.get_raw(2, 2) == [21, 22]
        assert modbus.write_holdings(10002, [33, 34]) is True
        assert heatpump.fake_data.holdings.get_raw(2, 2) == [33, 34]

    def test_write_holdings_invalid(self):
        heatpump = LuxtronikFakeHeatPump("host")
        modbus = LuxtronikFakeModbusInterface("host", 1, heatpump)

        heatpump.fake_data.holdings.set_raw(2, [23, None])
        assert heatpump.fake_data.holdings.get_raw(2, 2) == [23, None]
        assert modbus.write_holdings(10002, [37, 38]) is False
        # Using a real heat pump field 2 ("37") would be written, but that is ok
        assert heatpump.fake_data.holdings.get_raw(2, 2) == [23, None]
