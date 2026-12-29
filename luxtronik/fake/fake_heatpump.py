

"""Fake heat pump state shared by CFI and SHI transports."""

from luxtronik.fake.fake_data import LuxtronikFakeRawData
from luxtronik.fake.fake_errors import LuxtronikFakeErrors
from luxtronik.fake.fake_transmissions import LuxtronikFakeTransmissions


class LuxtronikFakeHeatPump:
    """Fake heat pump state shared by its fake transports."""

    def __init__(self, host):
        """
        Initialize fake data and error configuration for a host.

        Args:
            host (str): Host identifier associated with this fake heat pump.

        Raises:
            ValueError: If the provided host is not a string.
        """
        if not isinstance(host, str):
            raise ValueError(f"host must be a string instead of {host}")
        self.host = host
        self.fake_data = LuxtronikFakeRawData()
        self.fake_errors = LuxtronikFakeErrors()
        self.fake_transmissions = LuxtronikFakeTransmissions()

    def reset(self):
        """Resets all parts of the fake heat pump to their initial state."""
        self.fake_data.reset()
        self.fake_errors.reset()
        self.fake_transmissions.reset()
