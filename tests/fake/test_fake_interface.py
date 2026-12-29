
from luxtronik import (
    Luxtronik,
    LuxtronikInterface,
    LuxtronikConfigInterface,
    LuxtronikSmartHomeInterface,
)
from luxtronik.fake import (
    create_fake_cfi,
    create_fake_shi,
    create_fake_lux,
    create_fake,
    LuxtronikFakeRawData,
    LuxtronikFakeErrors,
    LuxtronikFakeModbusInterface,
    LuxtronikFakeSocketInterface,
    LuxtronikFakeTransmissions,
)


class TestFakeInterface:

    DUMMY_HOST = "dummy"

    def test_create_cfi(self):
        cfi = create_fake_cfi(self.DUMMY_HOST, version=(1, 0, 0, 0))
        assert isinstance(cfi, LuxtronikConfigInterface)
        assert isinstance(cfi._LuxtronikConfigInterface__interface, LuxtronikFakeSocketInterface)
        assert isinstance(cfi.fake_data, LuxtronikFakeRawData)
        assert isinstance(cfi.fake_errors, LuxtronikFakeErrors.FakeSocketErrors)
        assert isinstance(cfi.fake_transmissions, LuxtronikFakeTransmissions.FakeTransmissionList)
        assert cfi.version == (1, 0, 0, 0)

    def test_create_shi(self):
        shi = create_fake_shi(self.DUMMY_HOST, version=(2, 1, 0, 0))
        assert isinstance(shi, LuxtronikSmartHomeInterface)
        assert isinstance(shi._LuxtronikSmartHomeInterface__interface, LuxtronikFakeModbusInterface)
        assert isinstance(shi.fake_data, LuxtronikFakeRawData)
        assert isinstance(shi.fake_errors, LuxtronikFakeErrors.FakeModbusErrors)
        assert isinstance(shi.fake_transmissions, LuxtronikFakeTransmissions.FakeTransmissionList)
        assert shi.version == (2, 1, 0, 0)

    def test_create_lux(self):
        lux = create_fake_lux(self.DUMMY_HOST, version=(3, 5, 0, 0))
        assert isinstance(lux, LuxtronikInterface)
        assert isinstance(lux._LuxtronikConfigInterface__interface, LuxtronikFakeSocketInterface)
        assert isinstance(lux._LuxtronikSmartHomeInterface__interface, LuxtronikFakeModbusInterface)
        assert isinstance(lux.fake_data, LuxtronikFakeRawData)
        assert isinstance(lux.fake_errors, LuxtronikFakeErrors)
        assert isinstance(lux.fake_transmissions, LuxtronikFakeTransmissions)
        assert lux.version == (3, 5, 0, 0)

    def test_create(self):
        lux = create_fake(self.DUMMY_HOST, safe=False, version=(4, 7, 0, 0))
        assert isinstance(lux, Luxtronik)
        assert isinstance(lux._interface, LuxtronikInterface)
        assert isinstance(lux._interface._LuxtronikConfigInterface__interface, LuxtronikFakeSocketInterface)
        assert isinstance(lux._interface._LuxtronikSmartHomeInterface__interface, LuxtronikFakeModbusInterface)
        assert isinstance(lux.fake_data, LuxtronikFakeRawData)
        assert isinstance(lux.fake_errors, LuxtronikFakeErrors)
        assert isinstance(lux.fake_transmissions, LuxtronikFakeTransmissions)
        assert lux.version == (4, 7, 0, 0)
