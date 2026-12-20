import pytest

from luxtronik import (
    LuxtronikSocketRawInterface,
    LuxtronikModbusTcpInterface,
)
from luxtronik.fake import (
    LuxtronikFakeEnvironment,
    apply_mocks,
    LuxtronikFakeSocketRawInterface,
    LuxtronikFakeModbusInterface,
)


# Apply the patch only for this module, so the user could use scope="session"
env = LuxtronikFakeEnvironment("host")
@pytest.fixture(scope="module", autouse=True)
def luxtronik_patch():
    mp = pytest.MonkeyPatch()
    apply_mocks(mp, env)
    yield mp
    # Reset at the end of this file
    mp.undo()


class TestGlobalMock:

    def test_mocks1(self):
      socket_interface = LuxtronikSocketRawInterface("host")
      modbus_interface = LuxtronikModbusTcpInterface("host")

      assert isinstance(socket_interface, LuxtronikFakeSocketRawInterface)
      assert isinstance(modbus_interface, LuxtronikFakeModbusInterface)

    def test_mocks2(self):
      socket_interface = LuxtronikSocketRawInterface("host")
      modbus_interface = LuxtronikModbusTcpInterface("host")

      assert isinstance(socket_interface, LuxtronikFakeSocketRawInterface)
      assert isinstance(modbus_interface, LuxtronikFakeModbusInterface)
