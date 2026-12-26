"""Luxtronik heat pump interface."""

# -*- coding: utf-8 -*-
# region Imports
from __future__ import annotations

import logging

from luxtronik.constants import LUXTRONIK_VERSION_DETECT, LUXTRONIK_VERSION_IGNORE
from luxtronik.common import get_host_lock
from luxtronik.discover import discover  # noqa: F401
from luxtronik.exceptions import LuxError  # noqa: F401
from luxtronik.interface import LuxtronikInterfaceInfo
from luxtronik.version import VER_IGNORE, resolve_version_input

from luxtronik.cfi import (
    LUXTRONIK_DEFAULT_SOCKET_PORT,
    LuxtronikSocketInterface,
    Calculations,  # noqa: F401
    Parameters,  # noqa: F401
    Visibilities,  # noqa: F401
    LuxtronikConfigData,
    LuxtronikConfigInterface,
)
from luxtronik.shi import (
    LUXTRONIK_DEFAULT_MODBUS_PORT,
    LuxtronikModbusInterface,
    Holdings,  # noqa: F401
    Inputs,  # noqa: F401
    LuxtronikSmartHomeData,
    LuxtronikSmartHomeInterface,
)
# endregion Imports


LOGGER = logging.getLogger(__name__)


# Also offering the old name for backward compatibility
LuxtronikData = LuxtronikConfigData

class LuxtronikAllData(LuxtronikConfigData, LuxtronikSmartHomeData):
    """
    Data vector collection for all Luxtronik data vectors.

    The collection currently consists of:
    - `parameters`
    - `calculations`
    - `visibilities`
    - `holdings`
    - `inputs`
    """

    def __init__(
        self,
        parameters=None,
        calculations=None,
        visibilities=None,
        holdings=None,
        inputs=None,
        version=LUXTRONIK_VERSION_IGNORE,
        safe=True
    ):
        """
        Initialize a LuxtronikAllData instance.

        Args:
            parameters (Parameters): Optional parameters data vector. If not provided,
                a new `Parameters` instance is created.
            calculations (Calculations): Optional calculations data vector. If not provided,
                a new `Calculations` instance is created.
            visibilities (Visibilities): Optional visibilities data vector. If not provided,
                a new `Visibilities` instance is created.
            holdings (Holdings): Optional holdings data vector. If not provided,
                a new `Holdings` instance is created.
            inputs (Inputs): Optional inputs data vector. If not provided,
                a new `Inputs` instance is created.
            version (tuple[int, ...] | str | None): Version to be used for creating the data vectors.
                This ensures that the data vectors only contain valid fields.
                If None is passed, all available fields are added.
            safe (bool): If true, prevent parameter and holding fields marked as
                not secure from being written to.
        """
        version, _ = resolve_version_input(version) # no auto-detect possible here
        LuxtronikConfigData.__init__(self, parameters, calculations, visibilities, version, safe)
        LuxtronikSmartHomeData.__init__(self, holdings, inputs, version, safe)

    @classmethod
    def empty(
        cls,
        version=LUXTRONIK_VERSION_IGNORE,
        safe=True
    ):
        """
        Initialize an empty LuxtronikAllData instance
        (= no fields are added to the data vectors).

        Args:
            version (tuple[int, ...] | str | None): The version is added to the data vectors
                so some checks can be performed later.
                (default: LUXTRONIK_VERSION_IGNORE)
            safe (bool): If true, prevent holding fields marked as
                not secure from being written to.

        Returns:
            LuxtronikAllData: The newly created data collection.
        """
        obj = cls.__new__(cls)
        version, _ = resolve_version_input(version) # no auto-detect possible here
        LuxtronikConfigData.__init__(
            obj,
            Parameters.empty(version, safe),
            Calculations.empty(version),
            Visibilities.empty(version),
            version,
            safe
        )
        LuxtronikSmartHomeData.__init__(
            obj,
            Holdings.empty(version, safe),
            Inputs.empty(version),
            version,
            safe
        )
        return obj

    def get_firmware_version(self):
        """Return the firmware version reported by the calculations data vector."""
        return LuxtronikConfigData.get_firmware_version(self)


class LuxtronikInterface(LuxtronikConfigInterface, LuxtronikSmartHomeInterface):
    """
    Combined interface that can be used to control both
    the config interface and the smart home interface.

    Attention! It must be ensured that `LuxtronikConfigInterface` and
    `LuxtronikSmartHomeInterface` do not instantiate the same fields.
    Otherwise, the derivations will overwrite each other.
    Luckily, there's a pytest for that.
    """

    def __init_instance(
        self,
        host,
        port_socket,
        port_modbus,
        version,
        socket_interface,
        modbus_interface
    ):
        self.__lock = get_host_lock(host)

        version, auto_detect = resolve_version_input(version)
        if auto_detect:
            version = self.determine_version(socket_interface, modbus_interface)

        self.__info = LuxtronikInterfaceInfo(
            'Lux',
            host,
            f"{port_socket};{port_modbus}",
            version
        )

        LuxtronikConfigInterface.__init__(self, socket_interface, version)
        LuxtronikSmartHomeInterface.__init__(self, modbus_interface, version)

    def __init__(
        self,
        host,
        port_socket=LUXTRONIK_DEFAULT_SOCKET_PORT,
        port_modbus=LUXTRONIK_DEFAULT_MODBUS_PORT,
        version=LUXTRONIK_VERSION_DETECT
    ):
        """
        Initialize the "combined" luxtronik interface.

        Args:
            host (str): Hostname or IP address of the heat pump.
            port_socket (int): TCP port for the config interface
                  (default: LUXTRONIK_DEFAULT_SOCKET_PORT).
            port_modbus (int): TCP port for the smart home interface (via Modbus TCP)
                  (default: LUXTRONIK_DEFAULT_MODBUS_PORT).
            version (tuple[int, ...] | str | None): Version to be used for creating the interface.
                This ensures that the created data vectors only contain valid fields.
                If None is passed, all available fields will be added.
        """
        socket_interface = LuxtronikSocketInterface(host, port_socket)
        modbus_interface = LuxtronikModbusInterface(host, port_modbus)

        self.__init_instance(
            host,
            port_socket,
            port_modbus,
            version,
            socket_interface,
            modbus_interface
        )

    @classmethod
    def with_interface(
        cls,
        socket_interface,
        modbus_interface,
        version=LUXTRONIK_VERSION_DETECT
    ):
        """
        Create a new compatibility wrapper and read the controller data.

        Args:
            socket_interface (LuxtronikSocketInterface): A luxtronik socket interface object.
            modbus_interface (LuxtronikModbusInterface): A luxtronik modbus interface object.
            version (tuple[int, ...] | str | None): Version to be used for creating the interface.
                This ensures that the created data vectors only contain valid fields.
                If None is passed, all available fields will be added.

        Returns:
            LuxtronikInterface: The newly created luxtronik interface instance.
        """
        obj = cls.__new__(cls) # This bypasses __init__().
        obj.__init_instance(
            socket_interface.info.host,
            socket_interface.info.port,
            modbus_interface.info.port,
            version, socket_interface,
            modbus_interface
        )
        return obj

    @property
    def lock(self):
        """Return the lock shared by both interfaces for this host."""
        return self.__lock

    @property
    def info(self):
        """Return metadata identifying the combined interface."""
        return self.__info

    @classmethod
    def determine_version(cls, socket_interface, modbus_interface):
        """
        Determine the version of the Luxtronik controller.

        This is a little bit ugly! The controller version is needed to locate
        the version field. As a workaround, probe each known version field until one
        returns a valid, parseable version. This works as long as the version field remains unchanged.

        Args:
            socket_interface (LuxtronikSocketInterface): The underlying read/write socket interface.
            modbus_interface (LuxtronikModbusInterface): The underlying read/write modbus interface.

        Returns:
            tuple[int, ...] | VER_IGNORE: The controller version, or `VER_IGNORE`
                if no version could be determined.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        """
        # Use the CFI since this should always be available
        version = LuxtronikConfigInterface.determine_version(socket_interface)
        # If the version is still unknown, try this via the SHI
        if version == VER_IGNORE:
            version = LuxtronikSmartHomeInterface.determine_version(modbus_interface)
        return version

    @property
    def version(self):
        """Return the controller version detected or configured for the interface."""
        return LuxtronikConfigInterface.version.fget(self)

    def read_version(self):
        """Return the controller version reported by the config interface."""
        return LuxtronikConfigInterface.read_version(self)

    def create_data(self, safe=True):
        """Create a version-filtered collection containing all interface data."""
        return self.create_all_data(safe)

    def create_all_data(self, safe=True):
        """
        Create a data vector collection only with fields that match the stored version.

        Args:
            safe (bool): If true, prevent holding fields marked as
                not secure from being written to.

        Returns:
            LuxtronikAllData: The created data vector collection.
        """
        return LuxtronikAllData(None, None, None, None, None, self.version, safe)

    def read_all(self, read_data=None):
        """
        Read the data of all fields within the data vector collection
        that match the configured controller version.

        Args:
            read_data (LuxtronikAllData | None): Optional existing data vector collection.
                If None is provided, a new instance is created.

        Returns:
            LuxtronikAllData: The passed / created data vector collection.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        """
        if not isinstance(read_data, LuxtronikAllData):
            read_data = self.create_all_data(True)

        with self.lock:
            LuxtronikConfigInterface.read(self, read_data)
            LuxtronikSmartHomeInterface.read(self, read_data)
        return read_data

    def read(self, read_data=None):
        """
        Calls `read_all()`. Please check its documentation.
        Exists mainly to standardize the various interfaces.
        """ #noqa: DOC201
        return self.read_all(read_data)

    def write_all(self, write_data):
        """
        Write the data of all fields within the data vector or data vector collection
        that match the configured controller version.

        Args:
            write_data (LuxtronikAllData | LuxtronikConfigData | LuxtronikSmartHomeData | Parameters | Holdings):
                The data vector collection or data vector containing field data.
                If None is provided, the write is aborted.

        Returns:
            bool: False for unsupported input. True in case the write was attempted.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        """
        if isinstance(write_data, Parameters):
            with self.lock:
                return LuxtronikConfigInterface.write_parameters(self, write_data)
        elif isinstance(write_data, Holdings):
            with self.lock:
                return LuxtronikSmartHomeInterface.write_holdings(self, write_data)
        # Because of LuxtronikAllData(LuxtronikSmartHomeData) we must use type(..)
        elif type(write_data) is LuxtronikSmartHomeData:
            with self.lock:
                return LuxtronikSmartHomeInterface.write(self, write_data)
        elif type(write_data) is LuxtronikConfigData:
            with self.lock:
                return LuxtronikConfigInterface.write(self, write_data)
        elif isinstance(write_data, LuxtronikAllData):
            with self.lock:
                result = LuxtronikConfigInterface.write(self, write_data)
                result = LuxtronikSmartHomeInterface.write(self, write_data) and result
                return result
        else:
            LOGGER.warning("Abort write! No data to write provided.")
            return False

    def write(self, write_data):
        """
        Calls `write_all()`. Please check its documentation.
        Exists mainly to standardize the various interfaces.
        """ #noqa: DOC201
        return self.write_all(write_data)

    def write_and_read(self, write_data, read_data=None):
        """
        Write and then read the data of all fields within the data vector collection
        that match the configured controller version.

        Args:
            write_data (LuxtronikAllData | LuxtronikConfigData | LuxtronikSmartHomeData | Parameters | Holdings):
                The data vector collection or data vector containing field data.
                If None is provided, the write is aborted.
            read_data (LuxtronikAllData | None): Optional existing data vector collection
                for the read data. If None is provided, a new instance is created.

        Returns:
            LuxtronikAllData: The passed / created read collection.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        """
        with self.lock:
            self.write_all(write_data)
            return self.read_all(read_data)


class Luxtronik(LuxtronikAllData):
    """
    Wrapper around the data and the read/write interface.
    Mainly to ensure backwards compatibility
    of the read/write interface to other projects.
    """

    def __init__(
        self,
        host,
        port=LUXTRONIK_DEFAULT_SOCKET_PORT,
        safe=True,
        port_modbus=LUXTRONIK_DEFAULT_MODBUS_PORT,
        version=LUXTRONIK_VERSION_DETECT
    ):
        """
        Initialize the compatibility wrapper and read the controller data.

        Args:
            host (str): Hostname or IP address of the heat pump.
            port (int): Port used by the config interface.
            safe (bool): Whether writes are restricted to fields marked writable.
            port_modbus (int): Port used by the Modbus smart home interface.
            version (tuple[int, ...] | str | None): Controller version or version mode.
        """
        self._interface = LuxtronikInterface(host, port, port_modbus, version)
        super().__init__(version=self._interface.version, safe=safe)
        self.read()

    @classmethod
    def with_interface(cls, interface, safe=True):
        """
        Create a new compatibility wrapper and read the controller data.

        Args:
            interface (LuxtronikInterface): A luxtronik interface object.
            safe (bool): Whether writes are restricted to fields marked writable.

        Returns:
            Luxtronik: The newly created luxtronik instance.
        """
        obj = cls.__new__(cls) # This bypasses __init__().
        obj._interface = interface
        super().__init__(obj, version=interface.version, safe=safe)
        obj.read()
        return obj

    @property
    def interface(self):
        """Return the combined interface used by this compatibility wrapper."""
        return self._interface

    @property
    def version(self):
        """Return the version used by this compatibility wrapper."""
        return self._interface.version

    def read(self):
        """Attempt to read all data vectors and return this wrapper instance, and return it."""
        return self._interface.read(self)

    def read_parameters(self):
        """Read parameters into this wrapper's parameter data vector, and return it."""
        return self._interface.read_parameters(self.parameters)

    def read_calculations(self):
        """Read calculations into this wrapper's calculations data vector, and return it."""
        return self._interface.read_calculations(self.calculations)

    def read_visibilities(self):
        """Read visibilities into this wrapper's visibilities data vector, and return it."""
        return self._interface.read_visibilities(self.visibilities)

    def read_holdings(self):
        """Read holdings into this wrapper's holdings data vector, and return it."""
        return self._interface.read_holdings(self.holdings)

    def read_inputs(self):
        """Read inputs into this wrapper's inputs data vector, and return it."""
        return self._interface.read_inputs(self.inputs)

    def write(self, write_data=None):
        """Write this wrapper's data or the supplied object; return True on success."""
        if write_data is None:
            return self._interface.write(self)
        else:
            return self._interface.write(write_data)

    def write_and_read(self, write_data=None):
        """Write data, refresh this wrapper, and return it."""
        if write_data is None:
            return self._interface.write_and_read(self, self)
        else:
            return self._interface.write_and_read(write_data, self)
