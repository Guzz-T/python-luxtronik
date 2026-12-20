
from luxtronik import (
    LuxtronikSocketRawInterface,
    LuxtronikModbusTcpInterface,
)
from luxtronik.fake import (
    LuxtronikFakeEnvironment,
    apply_socket_mock,
    apply_modbus_mock,
    apply_mocks,
    LuxtronikFakeSocketRawInterface,
    LuxtronikFakeModbusInterface,
)


class TestFakeMocks:

    def test_apply_socket_mock(self, monkeypatch):
        env = LuxtronikFakeEnvironment("host")
        apply_socket_mock(monkeypatch, env)

        socket_interface = LuxtronikSocketRawInterface("host")
        modbus_interface = LuxtronikModbusTcpInterface("host")

        assert isinstance(socket_interface, LuxtronikFakeSocketRawInterface)
        assert isinstance(modbus_interface, LuxtronikModbusTcpInterface)

    def test_apply_modbus_mock(self, monkeypatch):
        env = LuxtronikFakeEnvironment("host")
        apply_modbus_mock(monkeypatch, env)

        socket_interface = LuxtronikSocketRawInterface("host")
        modbus_interface = LuxtronikModbusTcpInterface("host")

        assert isinstance(socket_interface, LuxtronikSocketRawInterface)
        assert isinstance(modbus_interface, LuxtronikFakeModbusInterface)

    def test_apply_mocks(self, monkeypatch):
        env = LuxtronikFakeEnvironment("host")
        apply_mocks(monkeypatch, env)

        socket_interface = LuxtronikSocketRawInterface("host")
        modbus_interface = LuxtronikModbusTcpInterface("host")

        assert isinstance(socket_interface, LuxtronikSocketRawInterface)
        assert isinstance(modbus_interface, LuxtronikFakeModbusInterface)

    def test_subclass_constructable(self, monkeypatch):
        env = LuxtronikFakeEnvironment("host")
        heatpump = env["host"]
        apply_mocks(monkeypatch, env)

        socket_interface = LuxtronikFakeSocketRawInterface("host", 0, heatpump)
        modbus_interface = LuxtronikFakeModbusInterface("host", 0, heatpump)

        assert isinstance(socket_interface, LuxtronikSocketRawInterface)
        assert isinstance(modbus_interface, LuxtronikFakeModbusInterface)
