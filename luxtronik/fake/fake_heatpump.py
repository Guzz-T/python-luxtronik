

"""Fake heat pump state shared by CFI and SHI transports."""

from luxtronik.fake.fake_data import LuxtronikFakeRawData
from luxtronik.fake.fake_errors import LuxtronikFakeErrors


class LuxtronikFakeHeatPump:
    """Fake heat pump state shared by its fake transports."""

    def __init__(self, host):
        """
        Initialize fake data and error configuration for a host.

        Args:
            host (str): Host identifier associated with this fake heat pump.
        """
        self.host = host
        self.fake_data = LuxtronikFakeRawData()
        self.fake_errors = LuxtronikFakeErrors()
