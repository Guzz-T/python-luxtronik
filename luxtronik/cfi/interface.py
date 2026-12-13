"""Main components of the Luxtronik config interface."""

import logging
import socket
import struct
import time

from luxtronik.constants import LUXTRONIK_VERSION_IGNORE
from luxtronik.collections import integrate_data, get_check_and_create_def_field_pair
from luxtronik.common import get_host_lock
from luxtronik.definitions import (
    resolve_name_or_idx_input,
    LuxtronikDefinitionsList
)
from luxtronik.interface import LuxtronikInterfaceInfo, LuxtronikBaseInterface
from luxtronik.version import VER_IGNORE, parse_version, resolve_version_input
from luxtronik.cfi.constants import (
    LUXTRONIK_DEFAULT_CFI_PORT,
    LUXTRONIK_PARAMETERS_WRITE,
    LUXTRONIK_PARAMETERS_READ,
    LUXTRONIK_CALCULATIONS_READ,
    LUXTRONIK_VISIBILITIES_READ,
    LUXTRONIK_SOCKET_READ_SIZE_INTEGER,
    LUXTRONIK_SOCKET_READ_SIZE_CHAR,
    WAIT_TIME_AFTER_PARAMETER_WRITE,
    LUXTRONIK_CFI_REGISTER_BIT_SIZE,
)
from luxtronik.cfi.calculations import Calculations, CALCULATIONS_DEFINITIONS
from luxtronik.cfi.parameters import Parameters, PARAMETERS_DEFINITIONS
from luxtronik.cfi.visibilities import Visibilities, VISIBILITIES_DEFINITIONS

LOGGER = logging.getLogger(__name__)

###############################################################################
# Config interface data
###############################################################################

class LuxtronikData:
    """
    Data vector collection of parameters, calculations, and visibilities.
    Also provides high-level access to their data values.

    Note: This class is grouped with other classes in the Luxtronik section.
    Use unique identifiers (e.g., name-mangled attributes such as `self.__version`)
    for methods and fields. The test suite checks this. Avoid calling public
    methods internally (e.g., `self.version`), as this may cause the wrong
    function to be called.
    """

    def __init__(
        self,
        parameters=None,
        calculations=None,
        visibilities=None,
        version=LUXTRONIK_VERSION_IGNORE,
        safe=True
    ):
        """
        Initialize a LuxtronikData instance.

        Args:
            parameters (Parameters): Optional parameters data vector. If not provided,
                a new `Parameters` instance is created.
            calculations (Calculations): Optional calculations data vector. If not provided,
                a new `Calculations` instance is created.
            visibilities (Visibilities): Optional visibilities data vector. If not provided,
                a new `Visibilities` instance is created.
            version (tuple[int, ...] | str | None): Version to be used for creating the data vectors.
                This ensures that the data vectors only contain valid fields.
                If None is passed, all available fields are added.
                (default: LUXTRONIK_VERSION_IGNORE)
            safe (bool): If true, prevent parameters marked as not secure
                from being written to.
        """
        version, _ = resolve_version_input(version) # no auto-detect possible here
        self.parameters = Parameters(version, safe) if parameters is None else parameters
        self.calculations = Calculations(version) if calculations is None else calculations
        self.visibilities = Visibilities(version) if visibilities is None else visibilities

    @classmethod
    def empty(
        cls,
        version=LUXTRONIK_VERSION_IGNORE,
        safe=True
    ):
        """
        Initialize an empty LuxtronikData instance
        (= no fields are added to the data vectors).

        Args:
            version (tuple[int, ...] | str | None): The version is added to the data vectors
                so some checks can be performed later.
                (default: LUXTRONIK_VERSION_IGNORE)
            safe (bool): If true, prevent parameters marked as not secure
                from being written to.
        """
        obj = cls.__new__(cls)
        version, _ = resolve_version_input(version) # no auto-detect possible here
        obj.parameters = Parameters.empty(version, safe)
        obj.calculations = Calculations.empty(version)
        obj.visibilities = Visibilities.empty(version)
        return obj

    def get_firmware_version(self):
        """Return the firmware version reported by the calculations data vector."""
        return self.calculations.get_firmware_version()


###############################################################################
# Config interface
###############################################################################

class LuxtronikSocketInterface(LuxtronikBaseInterface):
    """
    Luxtronik read/write interface via socket.

    Note: This class is grouped with other classes in the Luxtronik section.
    Use unique identifiers (e.g., name-mangled attributes such as `self.__version`)
    for methods and fields. The test suite checks this. Avoid calling public
    methods internally (e.g., `self.version`), as this may cause the wrong
    function to be called.
    """

    def __init_instance(self, host, port, version, parameters, calculations, visibilities):
        """Reusable method to initialize all instance variables."""
        # Use name-mangling for unique field names. See class description.
        # Acquire a lock object for this host to ensure thread safety
        self.__lock = get_host_lock(host)
        self.__host = host
        self.__port = port
        self._socket = None
        self.__version = version # is never none
        self.__info = LuxtronikInterfaceInfo(
            'CFI',
            host,
            port,
            version
        )
        self._filtered_parameters = parameters
        self._filtered_calculations = calculations
        self._filtered_visibilities = visibilities

    def __init__(self, host, port=LUXTRONIK_DEFAULT_CFI_PORT, version=LUXTRONIK_VERSION_IGNORE):
        """
        Initialize the config interface.

        Args:
            host (str): IP address or name of the host.
            port (int): Port to use.
            version (tuple[int, ...] | str | None): Version to be used for creating fields or data vectors.
                This ensures that the data vectors only contain valid fields.
                If None is passed, all available fields are added.
                Additionally, the version is used to perform consistency checks.
                (default: LUXTRONIK_VERSION_IGNORE)
        """
        version, do_auto_detect = resolve_version_input(version)

        if do_auto_detect:
            version = LuxtronikSocketInterface.determine_version(host, port)
            LOGGER.info(f"Auto-detect version {version}")

        self.__init_instance(
            host,
            port,
            version,
            LuxtronikDefinitionsList.filtered(PARAMETERS_DEFINITIONS, version),
            LuxtronikDefinitionsList.filtered(CALCULATIONS_DEFINITIONS, version),
            LuxtronikDefinitionsList.filtered(VISIBILITIES_DEFINITIONS, version)
        )

    @classmethod
    def __temp(cls, host, port):
        """Construct a temporary interface used to determine the CFI version."""
        obj = cls.__new__(cls) # This bypasses __init__().
        obj.__init_instance(host, port, VER_IGNORE, PARAMETERS_DEFINITIONS,
            CALCULATIONS_DEFINITIONS, VISIBILITIES_DEFINITIONS)
        return obj

    @property
    def lock(self):
        """Return the lock shared by interfaces communicating with this host."""
        return self.__lock

    @property
    def info(self):
        """Return metadata identifying this config interface."""
        return self.__info

# Version methods ##############################################################

    @classmethod
    def determine_version(cls, host, port):
        """
        Determine the version of the Luxtronik controller.

        This is a little bit ugly! The controller version is required
        to locate the version field. As a workaround, probe each ever-known
        version field until one yields a valid read and a parsable version.
        This approach works as long as the version field has not changed.

        Returns:
            tuple[int, ...] if a version is parsed, or `VER_IGNORE` if readable
            calculation data contains no parseable version.

        Raises:
            AttributeError: If reading calculations returns None.
        """
        # Create a temporary interface that allows any field, then read the version.
        cfi_interface = LuxtronikSocketInterface.__temp(host, port)
        return cfi_interface.read_version()

    @property
    def version(self):
        """Return the controller version used to filter supported fields."""
        return self.__version

    def read_version(self):
        """
        Determine the Luxtronik controller version using one of the valid
        version fields.

        Returns:
            tuple[int, ...] if a version is parsed, or `VER_IGNORE` if readable
            calculation data contains no parseable version.

        Raises:
            AttributeError: If reading calculations returns None.
        """
        definitions = CALCULATIONS_DEFINITIONS.get_version_definitions(self.__version)
        calcs = self.read_calculations()
        for definition in definitions:
            field = calcs.get(definition)
            if field is not None:
                parsed = parse_version(field.get_version_str())
                if parsed is not None:
                    return parsed
        LOGGER.warning(
            f"{self.__info.short_desc}: It was not possible to determine the controller version via the CFI."
        )
        return VER_IGNORE

# Helper methods ##############################################################

    def create_data(self, safe=True):
        """See LuxtronikBaseInterface.create_data description"""
        return LuxtronikData(None, None, None, self.__version, safe)

    def _connect(self):
        """Create a socket connection, logging connection failures."""
        try:
            return socket.create_connection((self.__host, self.__port))
        except socket.gaierror as e:
            LOGGER.error(
                f"{self.__info.long_desc}: Failed to connect to Luxtronik heat pump. "
                f"Address-related error: {e}."
            )
            return None
        except ConnectionRefusedError as e:
            LOGGER.error(
                f"{self.__info.long_desc}: Failed to connect to Luxtronik heat pump. "
                f"Connection refused: {e}."
            )
            return None
        except Exception as e:
            LOGGER.error(
                f"{self.__info.long_desc}: Failed to connect to Luxtronik heat pump. "
                f"Connection error: {e}."
            )
            return None

    def _with_lock_and_connect(self, func, *args, **kwargs):
        """
        Invoke a read/write function after connecting, while holding the host lock.

        This ensures that only one socket operation is performed at a time,
        which helps avoid instability in the Luxtronik controller.

        Returns:
            The wrapped function's result, or None if the connection or socket
            operation fails.
        """
        with self.__lock:
            sock = self._connect()
            if sock is None:
                return None

            try:
                with sock:
                    self._socket = sock
                    LOGGER.info(
                        f"{self.__info.long_desc}: Connected to CFI of Luxtronik heat pump."
                    )
                    return func(*args, **kwargs)
            except socket.timeout as e:
                LOGGER.error(
                    f"{self.__info.long_desc}: Socket operation with Luxtronik heat pump "
                    f"timed out: {e}."
                )
                return None
            except OSError as e:
                LOGGER.error(
                    f"{self.__info.long_desc}: Socket operation with Luxtronik heat pump "
                    f"failed: {e}."
                )
                return None
            except Exception as e:
                LOGGER.error(
                    f"{self.__info.long_desc}: Socket operation with Luxtronik heat pump "
                    f"failed. Unknown exception: {e}."
                )
                return None
            finally:
                self._socket = None

# Read methods ################################################################

    def read(self, read_data=None):
        """
        Read all available data from the heat pump into the provided data vector collection.
        The data vector collection is returned, including when it was created by this method.

        Args:
            read_data (LuxtronikData | None): Existing data vector collection to update.

        Returns:
            LuxtronikData: The updated or newly created data vector collection.
        """
        if not isinstance(read_data, LuxtronikData):
            read_data = LuxtronikData(None, None, None, self.__version, True)
        self._with_lock_and_connect(self._read, read_data)
        return read_data

    def read_parameters(self, parameters=None):
        """
        Read parameters from the heat pump into the parameter data vector.

        Args:
            parameters (Parameters | None): Existing parameter data vector to update.

        Returns:
            Parameters: The updated or newly created parameter data vector.
        """
        if not isinstance(parameters, Parameters):
            parameters = Parameters(self.__version)
        self._with_lock_and_connect(self._read_parameters, parameters)
        return parameters

    def read_calculations(self, calculations=None):
        """
        Read calculations from the heat pump into the calculation data vector.

        Args:
            calculations (Calculations | None): Existing calculation data vector to update.

        Returns:
            Calculations: The updated or newly created calculation data vector.
        """
        if not isinstance(calculations, Calculations):
            calculations = Calculations(self.__version)
        self._with_lock_and_connect(self._read_calculations, calculations)
        return calculations

    def read_visibilities(self, visibilities=None):
        """
        Read visibilities from the heat pump into the visibility data vector.

        Args:
            visibilities (Visibilities | None): Existing visibility data vector to update.

        Returns:
            Visibilities: The updated or newly created visibility data vector.
        """
        if not isinstance(visibilities, Visibilities):
            visibilities = Visibilities(self.__version)
        self._with_lock_and_connect(self._read_visibilities, visibilities)
        return visibilities

# Write methods ###############################################################

    def write_parameter(self, def_field_name_or_idx, value=None, safe=True):
        """
        Write one parameter using a lock-protected socket connection.

        Args:
            def_field_name_or_idx (LuxtronikDefinition | Base | str | int):
                Parameter definition, field, name, or index.
            value (any | None): Optional value in the field's user-facing format,
                replacing the field's current value when supplied. For an unknown
                raw index, the value must be an integer.
            safe (bool): If True, reject writes to fields not marked writable.

        Returns:
            bool: True if the parameter was written successfully, False if
                the write was rejected or failed.
        """
        result = self._with_lock_and_connect(self._write_parameter, def_field_name_or_idx, value, safe)
        return result if result is not None else False

    def write_parameters(self, parameters):
        """
        Write all pending parameters to the heat pump.

        Args:
            parameters (LuxtronikData): Parameter data vector containing values to write.

        Returns:
            bool: True if the write operation was executed, otherwise False.
        """
        if not isinstance(parameters, Parameters):
            LOGGER.error(f"{self.__info.short_desc}: Provided data is not a Parameters instance.")
            return False

        result = self._with_lock_and_connect(self._write, parameters)
        return result if result is not None else False

    def write(self, write_data):
        """
        Write all pending parameters to the heat pump.

        Args:
            write_data (LuxtronikData): Parameter data vector containing values to write.

        Returns:
            bool: True if the write operation was executed, otherwise False.
        """
        if not isinstance(write_data, LuxtronikData):
            LOGGER.error(f"{self.__info.short_desc}: Provided data is not a LuxtronikData instance.")
            return False

        result = self._with_lock_and_connect(self._write, write_data)
        return result if result is not None else False

    def write_and_read(self, write_data, read_data=None):
        """
        Write pending parameters, then read all available data.

        Args:
            write_data (LuxtronikData): Parameter data vector containing values to write.
            read_data (LuxtronikData | None): Existing data vector collection to update.

        Returns:
            LuxtronikData: The updated or newly created data vector collection.
        """
        if not isinstance(read_data, LuxtronikData):
            read_data = LuxtronikData(None, None, None, self.__version, True)

        if not isinstance(write_data, LuxtronikData):
            LOGGER.error(f"{self.__info.short_desc}: Provided data is not a LuxtronikData instance.")
            return read_data

        self._with_lock_and_connect(self._write_and_read, write_data, read_data)
        return read_data

# Private methods ###############################################################

    def _read(self, read_data):
        """Read parameters, calculations, and visibilities into the data vector collection."""
        self._read_parameters(read_data.parameters)
        self._read_calculations(read_data.calculations)
        self._read_visibilities(read_data.visibilities)
        return read_data

    def _write_and_read(self, write_data, read_data):
        """Write pending parameters, then read all data vectors."""
        self._write(write_data)
        return self._read(read_data)

    def _write(self, write_data):
        """Write pending parameter fields."""
        if isinstance(write_data, LuxtronikData):
            write_data = write_data.parameters
        if not isinstance(write_data, Parameters):
            LOGGER.error(f"{self.__info.short_desc}: Only parameters are writable!")
            return False
        count = 0
        result = True
        for definition, field in write_data.items():
            if definition.version.matches(self.__version) and field.write_pending:
                valid = self._do_write_field(LUXTRONIK_PARAMETERS_WRITE, \
                        definition.index, field, write_data.safe)
                if valid:
                    count += 1
                else:
                    result = False
        LOGGER.info(f"{self.__info.short_desc}: Write {count} parameters")
        # Give the heat pump a short time to handle the value changes/calculations:
        time.sleep(WAIT_TIME_AFTER_PARAMETER_WRITE)
        return result

    def _do_write_field(self, cmd, index, field, safe=True):
        """
        Write a single field to the Luxtronik controller.

        This method checks whether the field can be safely written,
        resets its write-pending flag, validates the raw value, and
        delegates the actual write operation to _do_write_raw().

        Args:
            cmd (int): Command specifying the type of write operation.
            index (int): Index of the field to write.
            field (Field): Field object containing the raw value and metadata.
            safe (bool): If True, perform safety checks before writing.

        Returns:
            bool: True if the field passed validation and the controller response
                matched the requested write, otherwise False.
        """
        # Reset the write_pending flag
        field.write_pending = False
        value = field.raw
        if not field.check_for_write(safe):
            LOGGER.warning(
                f"{self.__info.short_desc}: Write: Parameter id '{index}' "
                f"or value '{value}' invalid!"
            )
            return False
        return self._do_write_raw(cmd, index, value)

    def _do_write_raw(self, cmd, index, value):
        """
        Write a single raw value to the Luxtronik controller.

        Args:
            cmd (int): Command specifying the type of data to write.
                Currently only LUXTRONIK_PARAMETERS_WRITE is supported.
            index (int): Index of the field to write.
            value (int): Value to write.

        Returns:
            bool: True if the controller response matched the requested command
                and index, otherwise False.
        """
        if not isinstance(cmd, int):
            LOGGER.error(
                f"{self.__info.short_desc}: Write: Command '{cmd}' invalid! Must be an integer."
            )
            return False
        if not isinstance(index, int):
            LOGGER.error(
                f"{self.__info.short_desc}: Write: Index '{index}' invalid! Must be an integer."
            )
            return False
        if not isinstance(value, int):
            LOGGER.error(
                f"{self.__info.short_desc}: Write: Value '{value}' invalid! Must be an integer."
            )
            return False
        LOGGER.debug(f"{self.__info.short_desc}: Write: Index '{index}' set to '{value}'")
        self._send_ints(cmd, index, value)
        command = self._read_int()
        LOGGER.debug(f"{self.__info.short_desc}: Write: Command {command}")
        idx = self._read_int()
        LOGGER.debug(f"{self.__info.short_desc}: Write: Index {idx}")
        return (command == cmd) and (index == idx)

    def _read_vector(self, vector, cmd, name, read_func, has_status=False):
        data = []
        self._send_ints(cmd, 0)
        cmd = self._read_int()
        LOGGER.debug(f"{self.__info.short_desc}: Command {cmd}")
        if has_status:
            stat = self._read_int()
            LOGGER.debug(f"{self.__info.short_desc}: Stat {stat}")
        length = self._read_int()
        LOGGER.debug(f"{self.__info.short_desc}: Length {length}")
        for _ in range(length):
            data.append(read_func())
        LOGGER.info(f"{self.__info.short_desc}: Read {length} {name}")
        self._parse(vector, data)
        return vector

    def _read_parameters(self, parameters):
        """Read parameter register values into the supplied parameter data vector."""
        return self._read_vector(
            parameters,
            LUXTRONIK_PARAMETERS_READ,
            "parameters",
            self._read_int,
        )

    def _read_calculations(self, calculations):
        """Read calculation values into the supplied calculation data vector."""
        return self._read_vector(
            calculations,
            LUXTRONIK_CALCULATIONS_READ,
            "calculations",
            self._read_int,
            has_status=True,
        )

    def _read_visibilities(self, visibilities):
        """Read visibility values into the supplied visibility data vector."""
        return self._read_vector(
            visibilities,
            LUXTRONIK_VISIBILITIES_READ,
            "visibilities",
            self._read_char,
        )

    def _write_parameter(self, def_field_name_or_idx, value=None, safe=True):
        """
        Write a single parameter to the Luxtronik controller. Primarily used for debug purposes.

        Args:
            def_field_name_or_idx (LuxtronikDefinition | Base | str | int):
                Target to write to. May be a definition, a field, a name, or an index.
                Unknown indices can be written, but the safe flag must be set to false for that.
            value (any | None): Optional field value in its user-facing format.
                For an unknown raw index, it must be an integer. When supplied
                for a known field, it overrides the field's current value.
            safe (bool): If True, prevents writing if the field's `writeable` flag is not set.

        Returns:
            bool: True if the write operation was executed, otherwise False.
        """
        definition, field = get_check_and_create_def_field_pair(
            def_field_name_or_idx,
            PARAMETERS_DEFINITIONS,
            self.__version
        )

        if definition is None or field is None:
            name_or_idx = resolve_name_or_idx_input(def_field_name_or_idx)
            if isinstance(name_or_idx, int) and not safe:
                index = name_or_idx
                return self._do_write_raw(LUXTRONIK_PARAMETERS_WRITE, index, value)
            else:
                LOGGER.warning(
                    f"{self.__info.short_desc}: Write: Target '{def_field_name_or_idx}' invalid!"
                )
                return False

        if value is not None:
            field.value = value

        result = self._do_write_field(LUXTRONIK_PARAMETERS_WRITE, definition.index, field, safe)

        # Give the heat pump a short time to handle the value changes/calculations:
        time.sleep(WAIT_TIME_AFTER_PARAMETER_WRITE)

        return result

    def _send_ints(self, *ints):
        "Low-level helper to send a tuple of ints"
        data = struct.pack(">" + "i" * len(ints), *ints)
        LOGGER.debug(f"{self.__info.short_desc}: sending {data}")
        self._socket.sendall(data)

    def _read_bytes(self, count):
        "Low-level helper to receive a precise number of bytes"
        total_reading = b""

        while len(total_reading) is not count:
            missing = count - len(total_reading)

            reading = self._socket.recv( missing )

            if len(reading) == 0:
                LOGGER.error(f"{self.__info.short_desc}: Connection died.")
                raise ConnectionError(f"{self.__info.short_desc}: Connection died.")

            total_reading += reading

            if len(reading) is not missing:
                LOGGER.debug(
                    f"{self.__info.short_desc}: received {len(reading)} bytes "
                    f"out of {missing} bytes. Will read again."
                )

        return total_reading

    def _read_int(self):
        "Low-level helper to receive an int"
        reading = self._read_bytes(LUXTRONIK_SOCKET_READ_SIZE_INTEGER)
        return struct.unpack(">i", reading)[0]

    def _read_char(self):
        "Low-level helper to receive a signed int"
        reading = self._read_bytes(LUXTRONIK_SOCKET_READ_SIZE_CHAR)
        return struct.unpack(">b", reading)[0]

    def _parse(self, data_vector, raw_data):
        """
        Parse raw data into the corresponding fields.

        Args:
            data_vector (DataVector): Data vector in which
                the raw data is to be integrated.
            raw_data (list[int]): List of raw register values.
                The raw data must start at register index 0.
        """
        raw_len = len(raw_data)
        # Prepare a list of undefined indices
        undefined = set(range(raw_len))

        # integrate the data into the fields
        for pair in data_vector.data.items():
            definition, field = pair
            # skip this field if not supported by the controller
            if not definition.version.matches(self.__version):
                continue
            # skip this field if there are not enough data
            next_idx = definition.index + definition.count
            if next_idx > raw_len:
                # not enough registers
                field.clear()
                continue
            # remove all used indices from the list of undefined indices
            for index in range(definition.index, next_idx):
                undefined.discard(index)
            # integrate_data() also resets the write_pending flag,
            # intentionally only for read fields
            pair.integrate_data(raw_data, LUXTRONIK_CFI_REGISTER_BIT_SIZE)

        # create an unknown field for additional data
        if self.__version == VER_IGNORE:
            for index in undefined:
                # LOGGER.warning(f"Entry '%d' not in list of {self.name}", index)
                definition = data_vector.definitions.create_unknown_definition(index)
                field = definition.create_field()
                integrate_data(definition, field, raw_data, LUXTRONIK_CFI_REGISTER_BIT_SIZE, index)
                data_vector.data.add_sorted(definition, field)
