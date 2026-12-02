"""
Commonly used methods and classes throughout
the Luxtronik smart home interface (SHI) module.
"""

###############################################################################
# Smart home telegrams
###############################################################################

class LuxtronikSmartHomeTelegram:
    """
    Base class for Luxtronik smart home read and write telegrams.
    """

    @property
    def addr(self):
        """Return the starting register address."""
        return self._addr

    @property
    def count(self):
        """Return the number of registers represented by the telegram."""
        return self._count

    @property
    def data(self):
        """Return the telegram payload or response data."""
        return self._data

    def prepare(self):
        """Hook for subclasses to reset state before a telegram is reused."""
        pass

###############################################################################
# Smart home read telegrams
###############################################################################

class LuxtronikSmartHomeReadTelegram(LuxtronikSmartHomeTelegram):
    """
    Represents a read operation for one or more smart home registers.

    A telegram encapsulates both the request parameters (`addr`, `count`)
    and the response data (`data`). It is primarily used to support
    list-based read operations.
    """

    def __init__(self, addr, count):
        """
        Initialize a read telegram.

        Args:
            addr (int): Starting register address to read from.
            count (int): Number of 16-bit registers to read.
        """
        self._addr = addr
        self._count = count
        self._data = []

    @LuxtronikSmartHomeTelegram.data.setter
    def data(self, value):
        """Store response data only when it contains exactly `count` values."""
        self._data = value if isinstance(value, list) \
            and len(value) == self._count else None

    def prepare(self):
        "Prepare the telegram for a (repeat) read operation"
        self._data = []

class LuxtronikSmartHomeReadHoldingsTelegram(LuxtronikSmartHomeReadTelegram):
    """Read telegram for holding registers."""

class LuxtronikSmartHomeReadInputsTelegram(LuxtronikSmartHomeReadTelegram):
    """Read telegram for input registers."""

###############################################################################
# Smart home write telegrams
###############################################################################

class LuxtronikSmartHomeWriteTelegram(LuxtronikSmartHomeTelegram):
    """
    Represents a write operation for one or more smart home registers.

    A write telegram encapsulates the request parameters (`addr`, `count`)
    and the payload (`data`). It is primarily used to support list-based
    write operations.
    """

    def __init__(self, addr, data):
        """
        Initialize a write telegram.

        Args:
            addr (int): Starting register address to write to.
            data (list[int]): Values to be written. If None or not a list,
                the telegram will be initialized with an empty payload.
        """
        self._addr = addr
        self._count = 0
        self._data = []
        self.data = data

    @LuxtronikSmartHomeTelegram.data.setter
    def data(self, value):
        """Replace the payload and update the number of registers."""
        self._data = value if isinstance(value, list) else []
        self._count = len(self._data)

class LuxtronikSmartHomeWriteHoldingsTelegram(LuxtronikSmartHomeWriteTelegram):
    """Write telegram for holding registers."""

###############################################################################
# Set of all usable telegrams
###############################################################################

LuxtronikSmartHomeTelegrams = {
    LuxtronikSmartHomeReadHoldingsTelegram,
    LuxtronikSmartHomeReadInputsTelegram,
    LuxtronikSmartHomeWriteHoldingsTelegram,
}
