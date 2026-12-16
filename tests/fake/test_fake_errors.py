
import pytest

from luxtronik.fake import LuxtronikFakeErrors


class TestFakeErrors:

    def test_init(self):
        errors = LuxtronikFakeErrors()
        assert errors.socket.connection_error is False
        assert errors.socket.disconnection_error is False
        assert errors.socket.read_error is False
        assert errors.socket.write_error is False
        assert errors.modbus.connection_error is False
        assert errors.modbus.disconnection_error is False
        assert errors.modbus.read_error is False
        assert errors.modbus.write_error is False

    def test_getter(self):
        errors = LuxtronikFakeErrors()

        with pytest.raises(AssertionError):
            errors.connection_error
        with pytest.raises(AssertionError):
            errors.disconnection_error
        with pytest.raises(AssertionError):
            errors.read_error
        with pytest.raises(AssertionError):
            errors.write_error

    def test_setter(self):
        errors = LuxtronikFakeErrors()

        errors.connection_error = True
        assert errors.socket.connection_error is True
        assert errors.modbus.connection_error is True

        errors.disconnection_error = None
        assert errors.socket.disconnection_error is None
        assert errors.modbus.disconnection_error is None

        errors.read_error = OSError("read failed")
        assert isinstance(errors.socket.read_error, OSError)
        assert isinstance(errors.modbus.read_error, OSError)

        errors.write_error = ValueError("write failed")
        assert isinstance(errors.socket.write_error, ValueError)
        assert isinstance(errors.modbus.write_error, ValueError)

    def test_reset(self):
        errors = LuxtronikFakeErrors()

        errors.connection_error = True
        errors.read_error = OSError("read failed")

        errors.reset()

        assert errors.socket.connection_error is False
        assert errors.modbus.connection_error is False
        assert errors.socket.read_error is False
        assert errors.modbus.read_error is False
