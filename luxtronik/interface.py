"""Base classes and connection metadata shared by Luxtronik interfaces."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Tuple, Type, Union

from luxtronik.common import format_debug
from luxtronik.version import VER_IGNORE, VER_NONE, get_version_str


@dataclass(frozen=True)
class LuxtronikInterfaceInfo:
    """Connection metadata used to identify a Luxtronik interface."""

    LEN_TYPE = 3
    LEN_PORT = 5
    DELIMITER = "/"

    type: str
    host: str
    port: Optional[Union[str, int]] = ""
    version: Optional[Union[Tuple[int, ...], Type[VER_IGNORE], Type[VER_NONE]]] = VER_IGNORE

    def __str__(self):
        """Return the long interface description."""
        return self.long_desc

    @property
    def short_desc(self):
        """Return the host name or address."""
        _type = self.type[:self.LEN_TYPE]
        _type = _type + "." * (self.LEN_TYPE - len(_type))
        return _type \
            + self.DELIMITER \
            + self.host

    @property
    def long_desc(self):
        """Return the interface type, endpoint, and version as a string."""
        port = str(self.port)[:self.LEN_PORT]
        port = ":" + "." * (self.LEN_PORT - len(port)) + port
        version = self.DELIMITER + get_version_str(self.version)
        return self.short_desc \
            + port \
            + version

    def get_debug(self, message):
        """Combine the provided message with the device information to create a standardized log message."""
        return format_debug(self.short_desc, message)


class LuxtronikBaseInterface(ABC):
    """
    Base class for each Luxtronik interface class.
    Defines common methods that must be implemented in the derived classes.
    """

    @property
    @abstractmethod
    def lock(self):
        """
        Get the unique lock object associated with a given host.
        The same thread can acquire a RLock as often as desired.
        """
        pass

    @property
    @abstractmethod
    def info(self):
        """
        Retrieve the interface information object
        to identify the device/interface.
        """
        pass

    @property
    @abstractmethod
    def version(self):
        """Get the specified or detected version."""
        pass

    @abstractmethod
    def read_version(self):
        """Read the controller version via the first valid version field."""

    @abstractmethod
    def create_data(self, safe=True):
        """Create a data vector collection only with fields that match the stored version."""
        pass

    @abstractmethod
    def read(self, read_data=None):
        """
        Read the data of all fields within the data vector collection
        that match the configured controller version.
        """
        pass

    @abstractmethod
    def write(self, write_data):
        """
        Write the data of all fields within the data vector or data vector collection
        that match the configured controller version.
        """
        pass

    @abstractmethod
    def write_and_read(self, write_data, read_data=None):
        """
        Write and then read the data of all fields within the data vector or data vector collection
        that match the configured controller version.
        """
        pass
