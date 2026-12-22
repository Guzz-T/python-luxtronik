
import pytest

from luxtronik.fake import (
    LuxtronikFakeRawData,
    LuxtronikFakeErrors,
    LuxtronikFakeHeatPump,
)


class TestFakeHeatpump:

    DUMMY_HOST = "dummy"

    def test_init(self):
        heatpump = LuxtronikFakeHeatPump(self.DUMMY_HOST)
        assert heatpump.host == self.DUMMY_HOST
        assert isinstance(heatpump.fake_data, LuxtronikFakeRawData)
        assert isinstance(heatpump.fake_errors, LuxtronikFakeErrors)

    def test_invalid_init(self):
        with pytest.raises(ValueError):
            LuxtronikFakeHeatPump(123)
