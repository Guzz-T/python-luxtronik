
import pytest

from luxtronik.cfi.constants import (
    LUXTRONIK_PARAMETERS_WRITE,
    LUXTRONIK_PARAMETERS_READ,
    LUXTRONIK_CALCULATIONS_READ,
    LUXTRONIK_VISIBILITIES_READ,
)
from luxtronik.fake.fake_heatpump import LuxtronikFakeHeatPump
from luxtronik.fake.fake_socket import LuxtronikFakeSocketRawInterface


class TestFakeSocket:

    def test_init(self):
        heatpump = LuxtronikFakeHeatPump("host")
        socket = LuxtronikFakeSocketRawInterface("host", 1, heatpump)

        assert socket.fake_data is heatpump.fake_data
        assert socket.fake_errors is heatpump.fake_errors.socket

    def test_connect_errors(self):
        heatpump = LuxtronikFakeHeatPump("host")
        socket = LuxtronikFakeSocketRawInterface("host", 1, heatpump)

        assert socket.read_raw(LUXTRONIK_PARAMETERS_READ) != []

        socket.fake_errors.connection_error = True
        assert socket.read_raw(LUXTRONIK_PARAMETERS_READ) == []

        socket.fake_errors.connection_error = ValueError("value error")
        assert socket.read_raw(LUXTRONIK_PARAMETERS_READ) == []

        socket.fake_errors.connection_error = None

        assert socket.read_raw(LUXTRONIK_PARAMETERS_READ) != []

    def test_disconnect_errors(self):
        heatpump = LuxtronikFakeHeatPump("host")
        socket = LuxtronikFakeSocketRawInterface("host", 1, heatpump)

        assert socket.read_raw(LUXTRONIK_VISIBILITIES_READ) != []

        socket.fake_errors.disconnection_error = True
        assert socket.read_raw(LUXTRONIK_VISIBILITIES_READ) == []

        socket.fake_errors.disconnection_error = ValueError("value error")
        # Something like this should not happen, so it is ok, that this
        # exception is not caught.
        with pytest.raises(ValueError):
            socket.read_raw(LUXTRONIK_VISIBILITIES_READ)

        socket.fake_errors.disconnection_error = None

        assert socket.read_raw(LUXTRONIK_VISIBILITIES_READ) != []

    def test_read_errors(self):
        heatpump = LuxtronikFakeHeatPump("host")
        socket = LuxtronikFakeSocketRawInterface("host", 1, heatpump)

        assert socket.read_raw(LUXTRONIK_CALCULATIONS_READ) != []

        socket.fake_errors.read_error = True
        assert socket.read_raw(LUXTRONIK_CALCULATIONS_READ) == []

        socket.fake_errors.read_error = ValueError("value error")
        assert socket.read_raw(LUXTRONIK_CALCULATIONS_READ) == []

        socket.fake_errors.read_error = None

        assert socket.read_raw(LUXTRONIK_CALCULATIONS_READ) != []

    def test_write_errors(self):
        heatpump = LuxtronikFakeHeatPump("host")
        socket = LuxtronikFakeSocketRawInterface("host", 1, heatpump)

        assert socket.write_raw(LUXTRONIK_PARAMETERS_WRITE, 1, 0) is True

        socket.fake_errors.write_error = True
        assert socket.write_raw(LUXTRONIK_PARAMETERS_WRITE, 1, 0) is False

        socket.fake_errors.write_error = ValueError("value error")
        assert socket.write_raw(LUXTRONIK_PARAMETERS_WRITE, 1, 0) is False

        socket.fake_errors.write_error = None

        assert socket.write_raw(LUXTRONIK_PARAMETERS_WRITE, 1, 0) is True

    def test_read_calculations(self):
        heatpump = LuxtronikFakeHeatPump("host")
        socket = LuxtronikFakeSocketRawInterface("host", 1, heatpump)

        assert socket.read_raw(LUXTRONIK_CALCULATIONS_READ) != []

    def test_read_calculations_invalid(self):
        heatpump = LuxtronikFakeHeatPump("host")
        socket = LuxtronikFakeSocketRawInterface("host", 1, heatpump)

        heatpump.fake_data.calculations.set_raw(2, None)
        assert socket.read_raw(LUXTRONIK_CALCULATIONS_READ) == []

    def test_read_parameters(self):
        heatpump = LuxtronikFakeHeatPump("host")
        socket = LuxtronikFakeSocketRawInterface("host", 1, heatpump)

        assert socket.read_raw(LUXTRONIK_PARAMETERS_READ) != []

    def test_read_parameters_invalid(self):
        heatpump = LuxtronikFakeHeatPump("host")
        socket = LuxtronikFakeSocketRawInterface("host", 1, heatpump)

        heatpump.fake_data.parameters.set_raw(2, None)
        assert socket.read_raw(LUXTRONIK_PARAMETERS_READ) == []

    def test_write_parameters(self):
        heatpump = LuxtronikFakeHeatPump("host")
        socket = LuxtronikFakeSocketRawInterface("host", 1, heatpump)

        heatpump.fake_data.parameters.set_raw(2, [21, 22])
        assert heatpump.fake_data.parameters.get_raw(2, 2) == [21, 22]
        assert socket.write_raw(LUXTRONIK_PARAMETERS_WRITE, 2, 44) is True
        assert heatpump.fake_data.parameters.get_raw(2, 2) == [44, 22]

    def test_write_parameters_invalid(self):
        heatpump = LuxtronikFakeHeatPump("host")
        socket = LuxtronikFakeSocketRawInterface("host", 1, heatpump)

        heatpump.fake_data.parameters.set_raw(2, [None, 24])
        assert heatpump.fake_data.parameters.get_raw(2, 2) == [None, 24]
        assert socket.write_raw(LUXTRONIK_PARAMETERS_WRITE, 2, 39) is False
        assert heatpump.fake_data.parameters.get_raw(2, 2) == [None, 24]
