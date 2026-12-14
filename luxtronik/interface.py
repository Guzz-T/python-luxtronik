"""Base classes and connection metadata shared by Luxtronik interfaces."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Tuple, Type, Union

from luxtronik.version import VER_IGNORE, VER_NONE, get_version_str


@dataclass(frozen=True)
class LuxtronikInterfaceInfo:
    """Connection metadata used to identify a Luxtronik interface."""

    type: str
    host: str
    port: Optional[Union[str, int]]
    version: Optional[Union[Tuple[int, ...], Type[VER_IGNORE], Type[VER_NONE]]] = VER_IGNORE

    def __str__(self):
        """Return the long interface description."""
        return self.long_desc

    @property
    def short_desc(self):
        """Return the host name or address."""
        return f"{self.type}/{self.host}"

    @property
    def long_desc(self):
        """Return the interface type, endpoint, and version as a string."""
        return f"{self.type}/{self.host}:{self.port}/{get_version_str(self.version)}"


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

        Returns:
            RLock: The lock object of the interface.
        """
        pass

    @property
    @abstractmethod
    def info(self):
        """
        Retrieve the interface information object
        to identify the device/interface.

        Returns:
            LuxtronikInterfaceInfo: The general information
                (host, port, ...) of the interface.
        """
        pass

    @property
    @abstractmethod
    def version(self):
        """
        Get the specified or detected version.

        Returns:
            tuple[int, ...] | VER_IGNORE | VER_NONE: The used version, or a
                sentinel when a concrete version is ignored, unavailable, or
                pending detection.
        """
        pass

    @abstractmethod
    def read_version(self):
        """
        Read the controller version via the first valid version field.

        Returns:
            tuple[int, ...] | VER_IGNORE: The read controller version, or the
                sentinel if it could not be determined.
        """

    @abstractmethod
    def create_data(self, safe=True):
        """
        Create a data vector collection only with fields that match the stored version.

        Args:
            safe (bool): If true, prevent writable fields marked as
                not secure from being written to.

        Returns:
            type of the data vector collection: The created data vector collection.
        """
        pass

    @abstractmethod
    def read(self, read_data=None):
        """
        Read the data of all fields within the data vector collection
        that match the configured controller version.

        Args:
            read_data (type of the data vector collection | None): Optional existing data vector collection.
                If None is provided, a new instance is created.

        Returns:
            type of the data vector collection | None: The passed / created
                data vector collection, or None if the interface operation fails.
        """
        pass

    @abstractmethod
    def write(self, write_data):
        """
        Write the data of all fields within the data vector or data vector collection
        that match the configured controller version.

        Args:
            write_data (type of the data vector collection or data vector):
                The data vector collection or data vector containing field data.
                If None is provided, the write is aborted.

        Returns:
            bool | None: The concrete interface's write result, if provided.
        """
        pass

    @abstractmethod
    def write_and_read(self, write_data, read_data=None):
        """
        Write and then read the data of all fields within the data vector or data vector collection
        that match the configured controller version.

        Args:
            write_data (type of the data vector collection or data vector):
                The data vector collection or data vector containing field data.
                If None is provided, the write is aborted.
            read_data (type of the data vector collection | None): Optional existing data vector collection
                for the read data. If None is provided, a new instance is created.

        Returns:
            bool | type of the data vector collection | None: The read collection
                or operation status provided by the concrete interface, or None
                if its operation fails.
        """
        pass
