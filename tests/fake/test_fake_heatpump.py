
import pytest

from luxtronik.fake import (
    LuxtronikFakeRawData,
    LuxtronikFakeErrors,
    LuxtronikFakeHeatPump,
)


class TestFakeHeatpump:

    DUMMY_HOST = "dummy"

    def test_init(self):
        fake_heatpump = LuxtronikFakeHeatPump(self.DUMMY_HOST)
        assert fake_heatpump.host == self.DUMMY_HOST
        assert isinstance(fake_heatpump.fake_data, LuxtronikFakeRawData)
        assert isinstance(fake_heatpump.fake_errors, LuxtronikFakeErrors)

    def test_invalid_init(self):
        with pytest.raises(ValueError):
            LuxtronikFakeHeatPump(123)
