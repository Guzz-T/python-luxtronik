
from luxtronik import (
    LuxtronikSocketInterface,
    LuxtronikModbusInterface,
)
from luxtronik.fake import (
    LuxtronikFakeEnvironment,
    apply_socket_mock,
    apply_modbus_mock,
    apply_mocks,
    LuxtronikFakeSocketInterface,
    LuxtronikFakeModbusInterface,
)


class TestFakeMocks:

    def test_apply_socket_mock(self, monkeypatch):
        env = LuxtronikFakeEnvironment("host")
        apply_socket_mock(monkeypatch, env)

        socket_interface = LuxtronikSocketInterface("host")
        modbus_interface = LuxtronikModbusInterface("host")

        assert isinstance(socket_interface, LuxtronikFakeSocketInterface)
        assert isinstance(modbus_interface, LuxtronikModbusInterface)

    def test_apply_modbus_mock(self, monkeypatch):
        env = LuxtronikFakeEnvironment("host")
        apply_modbus_mock(monkeypatch, env)

        socket_interface = LuxtronikSocketInterface("host")
        modbus_interface = LuxtronikModbusInterface("host")

        assert isinstance(socket_interface, LuxtronikSocketInterface)
        assert isinstance(modbus_interface, LuxtronikFakeModbusInterface)

    def test_apply_mocks(self, monkeypatch):
        env = LuxtronikFakeEnvironment("host")
        apply_mocks(monkeypatch, env)

        socket_interface = LuxtronikSocketInterface("host")
        modbus_interface = LuxtronikModbusInterface("host")

        assert isinstance(socket_interface, LuxtronikSocketInterface)
        assert isinstance(modbus_interface, LuxtronikFakeModbusInterface)

    def test_subclass_constructable(self, monkeypatch):
        env = LuxtronikFakeEnvironment("host")
        fake_heatpump = env["host"]
        apply_mocks(monkeypatch, env)

        socket_interface = LuxtronikFakeSocketInterface("host", 0, fake_heatpump)
        modbus_interface = LuxtronikFakeModbusInterface("host", 0, fake_heatpump)

        assert isinstance(socket_interface, LuxtronikSocketInterface)
        assert isinstance(modbus_interface, LuxtronikFakeModbusInterface)
