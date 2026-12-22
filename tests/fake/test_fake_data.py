
import pytest

from luxtronik.cfi import (
    CALCULATIONS_DEFINITIONS,
    PARAMETERS_DEFINITIONS,
    VISIBILITIES_DEFINITIONS,
)
from luxtronik.cfi.constants import LUXTRONIK_CFI_REGISTER_BIT_SIZE
from luxtronik.shi import (
    INPUTS_DEFINITIONS,
    HOLDINGS_DEFINITIONS,
)
from luxtronik.shi.constants import LUXTRONIK_SHI_REGISTER_BIT_SIZE

from unittest.mock import MagicMock

from luxtronik.definitions import Base
from luxtronik.fake.fake_data import LuxtronikFakeBaseRawData, LuxtronikFakeRawData


class MyDef:
    index = 3
    count = 2
    field_type = Base

class TestFakeBaseRawData:

    default_data = [9, 8, 7, 6, 5, 4, 3, 2, 1]

    def test_set_and_get_raw(self, monkeypatch):
        raw_data = LuxtronikFakeBaseRawData()
        raw_data.default_data = self.default_data.copy()
        raw_data.definitions = MagicMock()
        raw_data.definitions.__getitem__.return_value = None

        assert raw_data.get_raw(4) == [5]
        raw_data.set_raw(4, 8)
        assert raw_data.get_raw(4) == [8]

        assert raw_data.get_raw(2, 3) == [7, 6, 8]
        raw_data.set_raw(3, [0, 1, 2])
        assert raw_data.get_raw(2, 5) == [7, 0, 1, 2, 3]


    def test_set_and_get_raw_invalid(self, monkeypatch):
        raw_data = LuxtronikFakeBaseRawData()
        raw_data.default_data = self.default_data.copy()
        raw_data.definitions = MagicMock()
        raw_data.definitions.__getitem__.return_value = None

        with pytest.raises(ValueError):
            raw_data.get_raw('foo')
        with pytest.raises(ValueError):
            raw_data.set_raw('foo', 8)

    def test_none_and_extend(self, monkeypatch):
        raw_data = LuxtronikFakeBaseRawData()
        raw_data.default_data = self.default_data.copy()
        raw_data.definitions = MagicMock()
        raw_data.definitions.__getitem__.return_value = None

        assert raw_data.get_raw(12, 3) == [None] * 3
        assert raw_data.get_raw(8, 3) == [1, None, None]
        raw_data.set_raw(12, [0, 1, 2])
        assert raw_data.get_raw(8, 8) == [1, None, None, None, 0, 1, 2, None]

    def test_via_definition(self, monkeypatch):
        raw_data = LuxtronikFakeBaseRawData()
        raw_data.default_data = self.default_data.copy()
        raw_data.definitions = MagicMock()
        raw_data.definitions.__getitem__.return_value = MyDef()

        assert raw_data.get_raw("xxx", 3) == [6, 5, 4]
        assert raw_data.get_raw("xxx") == [6, 5]

        raw_data.set_raw("xxx", [0, 1, 2])
        assert raw_data.default_data[2] == 7
        assert raw_data.default_data[3] == 0
        assert raw_data.default_data[4] == 1
        assert raw_data.default_data[5] == 2
        assert raw_data.default_data[6] == 3

    def test_set_and_get_user_invalid(self, monkeypatch):
        raw_data = LuxtronikFakeBaseRawData()
        raw_data.default_data = self.default_data.copy()
        raw_data.definitions = MagicMock()
        raw_data.definitions.__getitem__.return_value = None

        with pytest.raises(ValueError):
            raw_data.get_user("xxx")
        with pytest.raises(ValueError):
            raw_data.set_user("xxx", 8)
        assert raw_data.default_data == self.default_data

        raw_data.definitions.__getitem__.return_value = MyDef()
        monkeypatch.setattr(MyDef.field_type, "from_heatpump", lambda value: None)
        monkeypatch.setattr(MyDef.field_type, "to_heatpump", lambda value: None)
        monkeypatch.setattr("luxtronik.fake.fake_data.extract_raw_value", lambda d, t, v, s, o: v)

        assert raw_data.get_user("xxx") is None
        with pytest.raises(ValueError):
             raw_data.set_user("xxx", 8)


        monkeypatch.setattr(MyDef.field_type, "to_heatpump", lambda value: value)
        monkeypatch.setattr("luxtronik.fake.fake_data.get_raw_arr", lambda d, t, r, s: None)

        with pytest.raises(ValueError):
            raw_data.set_user("xxx", 8)

    def test_set_and_get_user(self, monkeypatch):
        raw_data = LuxtronikFakeBaseRawData()
        raw_data.default_data = self.default_data.copy()
        raw_data.definitions = MagicMock()
        raw_data.definitions.__getitem__.return_value = MyDef()
        monkeypatch.setattr(MyDef.field_type, "to_heatpump", lambda values: [value * 2 for value in values])
        monkeypatch.setattr(MyDef.field_type, "from_heatpump", lambda values: [value // 2 for value in values])
        monkeypatch.setattr("luxtronik.fake.fake_data.get_raw_arr", lambda d, t, r, s: r)
        monkeypatch.setattr("luxtronik.fake.fake_data.extract_raw_value", lambda d, t, v, s, o: v)

        assert raw_data.get_user("xxx") == [3, 2]
        raw_data.set_user("xxx", [2, 1])
        assert raw_data.default_data[3] == 4
        assert raw_data.default_data[4] == 2
        assert raw_data.get_user("xxx") == [2, 1]


class TestFakeRawData:

    def test_init(self):
        fake_data = LuxtronikFakeRawData()

        assert fake_data.calculations.definitions is CALCULATIONS_DEFINITIONS
        assert fake_data.calculations.register_bit_size is LUXTRONIK_CFI_REGISTER_BIT_SIZE
        assert isinstance(fake_data.calculations.default_data, list)

        assert fake_data.parameters.definitions is PARAMETERS_DEFINITIONS
        assert fake_data.parameters.register_bit_size is LUXTRONIK_CFI_REGISTER_BIT_SIZE
        assert isinstance(fake_data.parameters.default_data, list)

        assert fake_data.visibilities.definitions is VISIBILITIES_DEFINITIONS
        assert fake_data.visibilities.register_bit_size is LUXTRONIK_CFI_REGISTER_BIT_SIZE
        assert isinstance(fake_data.visibilities.default_data, list)

        assert fake_data.inputs.definitions is INPUTS_DEFINITIONS
        assert fake_data.inputs.register_bit_size is LUXTRONIK_SHI_REGISTER_BIT_SIZE
        assert isinstance(fake_data.inputs.default_data, list)

        assert fake_data.holdings.definitions is HOLDINGS_DEFINITIONS
        assert fake_data.holdings.register_bit_size is LUXTRONIK_SHI_REGISTER_BIT_SIZE
        assert isinstance(fake_data.holdings.default_data, list)
