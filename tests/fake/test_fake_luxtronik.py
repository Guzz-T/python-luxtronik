
import pytest

from luxtronik import Luxtronik
from luxtronik.fake import (
    LuxtronikFake,
    LuxtronikFakeModbusInterface,
    LuxtronikFakeSocketRawInterface,
)


class TestLuxtronikFakeGlobal:

    fake = LuxtronikFake.patch_global(pytest, "class")

    def test_mock(self):
        lux = Luxtronik("my_host")
        assert isinstance(lux, Luxtronik)
        assert isinstance(lux.interface._LuxtronikSocketInterface__interface, LuxtronikFakeSocketRawInterface)
        assert isinstance(lux.interface._LuxtronikSmartHomeInterface__interface, LuxtronikFakeModbusInterface)

    def test_create(self):
        lux = self.fake.create("my_host")
        assert isinstance(lux, Luxtronik)
        assert isinstance(lux.interface._LuxtronikSocketInterface__interface, LuxtronikFakeSocketRawInterface)
        assert isinstance(lux.interface._LuxtronikSmartHomeInterface__interface, LuxtronikFakeModbusInterface)

    def test_read(self):
        lux = Luxtronik("my_host")
        field_name = "ID_WEB_Temperatur_TA"

        assert lux.calculations[field_name].value != 65.0
        self.fake["my_host"].fake_data.calculations.set_user(field_name, 65.0)
        assert lux.calculations[field_name].value != 65.0
        lux.read()
        assert lux.calculations[field_name].value == 65.0


class TestLuxtronikFakeLocal:

    def test_mock(self, monkeypatch):
        LuxtronikFake.patch_local(monkeypatch)
        lux = Luxtronik("my_host")

        assert isinstance(lux, Luxtronik)
        assert isinstance(lux.interface._LuxtronikSocketInterface__interface, LuxtronikFakeSocketRawInterface)
        assert isinstance(lux.interface._LuxtronikSmartHomeInterface__interface, LuxtronikFakeModbusInterface)

    def test_create(self):
        fake = LuxtronikFake()
        lux = fake.create("my_host")

        assert isinstance(lux, Luxtronik)
        assert isinstance(lux.interface._LuxtronikSocketInterface__interface, LuxtronikFakeSocketRawInterface)
        assert isinstance(lux.interface._LuxtronikSmartHomeInterface__interface, LuxtronikFakeModbusInterface)

    def test_read(self, monkeypatch):
        fake = LuxtronikFake.patch_local(monkeypatch)
        lux = Luxtronik("my_host")

        field_name = "ID_WEB_Temperatur_TA"

        assert lux.calculations[field_name].value != 65.0
        fake["my_host"].fake_data.calculations.set_user(field_name, 65.0)
        assert lux.calculations[field_name].value != 65.0
        lux.read()
        assert lux.calculations[field_name].value == 65.0
