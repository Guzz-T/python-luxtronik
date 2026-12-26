from dataclasses import FrozenInstanceError

import pytest

from luxtronik.interface import LuxtronikBaseInterface, LuxtronikInterfaceInfo
from luxtronik.version import VER_IGNORE


class TestInterfaceInfo:

    def test_long_desc(self):
        info = LuxtronikInterfaceInfo("LUX-too-much", "abc", 123)
        assert info.long_desc == "LUX/abc:..123/VER_IGNORE"

        info = LuxtronikInterfaceInfo("LUX", "bcd")
        assert info.long_desc == "LUX/bcd:...../VER_IGNORE"

        info = LuxtronikInterfaceInfo("LU", "cde", "123", (3, 1, 2, 0))
        assert info.long_desc == "LU./cde:..123/3.1.2.0"


def test_interface_info_string_uses_long_description():
    info = LuxtronikInterfaceInfo("LUX", "heat-pump", "8889", (3, 1, 2, 0))

    assert str(info) == info.long_desc

def test_interface_info_is_immutable():
    info = LuxtronikInterfaceInfo("LUX", "heat-pump", 8889)

    assert info.type == "LUX"
    assert info.version is VER_IGNORE

    with pytest.raises(FrozenInstanceError):
        info.host = "other"


def test_abstract_interface_stubs_return_none():
    base = LuxtronikBaseInterface

    assert base.lock.fget(None) is None
    assert base.info.fget(None) is None
    assert base.version.fget(None) is None
    assert base.read_version(None) is None
    assert base.create_data(None) is None
    assert base.read(None) is None
    assert base.write(None, None) is None
    assert base.write_and_read(None, None, None) is None
