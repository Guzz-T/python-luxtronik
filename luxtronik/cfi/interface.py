"""Main components of the Luxtronik config interface."""

import logging
import time

from luxtronik.constants import LUXTRONIK_VERSION_IGNORE
from luxtronik.collections import integrate_data, get_check_and_create_def_field_pair
from luxtronik.datatypes import Base
from luxtronik.definitions import (
    resolve_name_or_idx_input,
    LuxtronikDefinitionsList
)
from luxtronik.interface import LuxtronikInterfaceInfo, LuxtronikBaseInterface
from luxtronik.version import VER_IGNORE, parse_version, resolve_version_input
from luxtronik.cfi.constants import (
    LUXTRONIK_PARAMETERS_WRITE,
    LUXTRONIK_PARAMETERS_READ,
    LUXTRONIK_CALCULATIONS_READ,
    LUXTRONIK_VISIBILITIES_READ,
    WAIT_TIME_AFTER_PARAMETER_WRITE,
    LUXTRONIK_CFI_REGISTER_BIT_SIZE,
)
from luxtronik.cfi.calculations import Calculations, CALCULATIONS_DEFINITIONS
from luxtronik.cfi.parameters import Parameters, PARAMETERS_DEFINITIONS
from luxtronik.cfi.visibilities import Visibilities, VISIBILITIES_DEFINITIONS


LOGGER = logging.getLogger(__name__)

READ = True
WRITE = False
SAFE = True

###############################################################################
# Config interface data
###############################################################################

class LuxtronikConfigData:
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
        safe=SAFE
    ):
        """
        Initialize a LuxtronikConfigData instance.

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
        safe=SAFE
    ):
        """
        Initialize an empty LuxtronikConfigData instance
        (= no fields are added to the data vectors).

        Args:
            version (tuple[int, ...] | str | None): The version is added to the data vectors
                so some checks can be performed later.
                (default: LUXTRONIK_VERSION_IGNORE)
            safe (bool): If true, prevent parameters marked as not secure
                from being written to.

        Returns:
            LuxtronikConfigData: Returns the newly created config data instance.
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

class LuxtronikConfigInterface(LuxtronikBaseInterface):
    """
    Luxtronik read/write interface for configuration fields.

    This class builds on the simple addr/count/data interface and
    provides indexing and name resolution for easier access.

    Note: This class is grouped with other classes in the Luxtronik section.
    Use unique identifiers (e.g., name-mangled attributes such as `self.__version`)
    for methods and fields. The test suite checks this. Avoid calling public
    methods internally (e.g., `self.version`), as this may cause the wrong
    function to be called.
    """

    def __init_instance(self, interface, version, parameters, calculations, visibilities):
        """Reusable method to initialize all instance variables."""
        # Use name-mangling for unique field names. See class description.
        self.__interface = interface
        self.__version = version # is never none
        self.__info = LuxtronikInterfaceInfo(
            'CFI',
            interface.info.host,
            interface.info.port,
            version
        )
        self._filtered_parameters = parameters
        self._filtered_calculations = calculations
        self._filtered_visibilities = visibilities

    def __init__(self, interface, version=LUXTRONIK_VERSION_IGNORE):
        """
        Initialize the config interface.

        Args:
            interface (LuxtronikSocketInterface): The underlying read/write interface.
            version (tuple[int, ...] | str | None): Version to be used for creating fields or data vectors.
                This ensures that the data vectors only contain valid fields.
                If None is passed, all available fields are added.
                Additionally, the version is used to perform consistency checks.
                (default: LUXTRONIK_VERSION_IGNORE)
        """
        version, do_auto_detect = resolve_version_input(version)

        if do_auto_detect:
            version = LuxtronikConfigInterface.determine_version(interface)
            LOGGER.info(f"Auto-detect version {version}")

        self.__init_instance(
            interface,
            version,
            LuxtronikDefinitionsList.filtered(PARAMETERS_DEFINITIONS, version),
            LuxtronikDefinitionsList.filtered(CALCULATIONS_DEFINITIONS, version),
            LuxtronikDefinitionsList.filtered(VISIBILITIES_DEFINITIONS, version)
        )

    @classmethod
    def __temp(cls, interface):
        """Create a temporary interface that allows probing all version fields."""
        obj = cls.__new__(cls) # This bypasses __init__().
        obj.__init_instance(interface, VER_IGNORE, PARAMETERS_DEFINITIONS,
            CALCULATIONS_DEFINITIONS, VISIBILITIES_DEFINITIONS)
        return obj

    @property
    def lock(self):
        """Return the lock shared with the underlying Socket interface."""
        return self.__interface._lock

    @property
    def info(self):
        """Return metadata identifying this config interface."""
        return self.__info

# Version methods ##############################################################

    @classmethod
    def determine_version(cls, interface):
        """
        Determine the version of the Luxtronik controller.

        This is a little bit ugly! The controller version is needed to locate
        the version field. As a workaround, probe each known version field until one
        returns a valid, parseable version. This works as long as the version field remains unchanged.

        Args:
            interface (LuxtronikSocketInterface): The underlying read/write interface.

        Returns:
            tuple[int, ...] | VER_IGNORE: The controller version, or `VER_IGNORE`
                if no version could be determined.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        """
        # Create a temporary interface, that allows any field, to read out the version info
        cfi = LuxtronikConfigInterface.__temp(interface)
        return cfi.read_version()

    @property
    def version(self):
        """Return the controller version used to filter supported fields."""
        return self.__version

    def read_version(self):
        """
        Determine the Luxtronik controller version using one of the valid
        version fields.

        Returns:
            tuple[int, ...] | VER_IGNORE: The controller version, or `VER_IGNORE`
                if no version could be determined.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        """
        definitions = CALCULATIONS_DEFINITIONS.get_version_definitions(self.__version)
        calcs = self.read_calculations()
        for definition in definitions:
            field = calcs.get(definition)
            if field is not None:
                parsed = parse_version(field.get_version_str())
                if parsed is not None:
                    return parsed
        LOGGER.warning(self.__info.get_debug(
            "It was not possible to determine the controller version via the CFI."
        ))
        return VER_IGNORE

# Helper methods ##############################################################

    def create_data(self, safe=SAFE):
        """See LuxtronikBaseInterface.create_data description."""
        return LuxtronikConfigData(None, None, None, self.__version, safe)


# Read methods ################################################################

    def read(self, read_data=None):
        """
        Read all available data from the heat pump into the provided data vector collection.
        The data vector collection is returned, including when it was created by this method.

        Args:
            read_data (LuxtronikConfigData | None): Existing data vector collection to update.

        Returns:
            LuxtronikConfigData: The updated or newly created data vector collection.

        Raises:
            ValueError: If the read_data argument is provided but is not of type LuxtronikConfigData.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        """
        if read_data is None:
            read_data = LuxtronikConfigData(None, None, None, self.__version, True)
        if not isinstance(read_data, LuxtronikConfigData):
            raise ValueError(self.__info.get_debug(
                "`read_data` must be of type `LuxtronikConfigData`."))
        self.__interface.with_lock_and_connect(self._read, read_data)
        return read_data

    def read_parameters(self, parameters=None):
        """
        Read parameters from the heat pump into the parameter data vector.

        Args:
            parameters (Parameters | None): Existing parameter data vector to update.

        Returns:
            Parameters: The updated or newly created parameter data vector.

        Raises:
            ValueError: If the parameters argument is provided but is not of type Parameters.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        """
        if parameters is None:
            parameters = Parameters(self.__version)
        if not isinstance(parameters, Parameters):
            raise ValueError(self.__info.get_debug(
                "`parameters` must be of type `Parameters`."))
        self.__interface.with_lock_and_connect(self._read_parameters, parameters)
        return parameters

    def read_calculations(self, calculations=None):
        """
        Read calculations from the heat pump into the calculation data vector.

        Args:
            calculations (Calculations | None): Existing calculation data vector to update.

        Returns:
            Calculations: The updated or newly created calculation data vector.

        Raises:
            ValueError: If the calculations argument is provided but is not of type Calculations.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        """
        if calculations is None:
            calculations = Calculations(self.__version)
        if not isinstance(calculations, Calculations):
            raise ValueError(self.__info.get_debug(
                "`calculations` must be of type `Calculations`."))
        self.__interface.with_lock_and_connect(self._read_calculations, calculations)
        return calculations

    def read_visibilities(self, visibilities=None):
        """
        Read visibilities from the heat pump into the visibility data vector.

        Args:
            visibilities (Visibilities | None): Existing visibility data vector to update.

        Returns:
            Visibilities: The updated or newly created visibility data vector.

        Raises:
            ValueError: If the visibilities argument is provided but is not of type Visibilities.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        """
        if visibilities is None:
            visibilities = Visibilities(self.__version)
        if not isinstance(visibilities, Visibilities):
            raise ValueError(self.__info.get_debug(
                "`visibilities` must be of type `Visibilities`."))
        self.__interface.with_lock_and_connect(self._read_visibilities, visibilities)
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

        Raises:
            ValueError: If no value is provided in case of a non-field def_field_name_or_idx argument.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        """
        if not isinstance(def_field_name_or_idx, Base) and value is None:
            raise ValueError(self.__info.get_debug(
                "Value is `None` for a non-field target."))
        self.__interface.with_lock_and_connect(self._write_parameter, def_field_name_or_idx, value, safe)

    def write_parameters(self, parameters):
        """
        Write all pending parameters to the heat pump.

        Args:
            parameters (LuxtronikConfigData): Parameter data vector containing values to write.

        Raises:
            ValueError: If the parameters argument is provided but is not of type Parameters.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        """
        if not isinstance(parameters, Parameters):
            raise ValueError(self.__info.get_debug(
                "`parameters` must be of type `Parameters`."))
        self.__interface.with_lock_and_connect(self._write, parameters)

    def write(self, write_data):
        """
        Write all pending parameters to the heat pump.

        Args:
            write_data (LuxtronikConfigData): Parameter data vector containing values to write.

        Raises:
            ValueError: If the write_data argument is provided but is not of type LuxtronikConfigData.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        """
        if not isinstance(write_data, LuxtronikConfigData):
            raise ValueError(self.__info.get_debug(
                "`write_data` must be of type `LuxtronikConfigData`."))
        self.__interface.with_lock_and_connect(self._write, write_data)

    def write_and_read(self, write_data, read_data=None):
        """
        Write pending parameters, then read all available data.

        Args:
            write_data (LuxtronikConfigData): Parameter data vector containing values to write.
            read_data (LuxtronikConfigData | None): Existing data vector collection to update.

        Returns:
            LuxtronikConfigData: The updated or newly created data vector collection.

        Raises:
            ValueError: If the write_data or read_data argument is provided but is not of type LuxtronikConfigData.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        """
        if read_data is None:
            read_data = LuxtronikConfigData(None, None, None, self.__version, True)
        if not isinstance(read_data, LuxtronikConfigData):
            raise ValueError(self.__info.get_debug(
                "`read_data` must be of type `LuxtronikConfigData`."))
        if not isinstance(write_data, LuxtronikConfigData):
            raise ValueError(self.__info.get_debug(
                "`write_data` must be of type `LuxtronikConfigData`."))
        self.__interface.with_lock_and_connect(self._write_and_read, write_data, read_data)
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
        if isinstance(write_data, LuxtronikConfigData):
            write_data = write_data.parameters
        count = 0
        try:
            for definition, field in write_data.items():
                if field.write_pending:
                    if not definition.version.matches(self.__version):
                        raise ValueError(self.__info.get_debug(
                            f"Field {definition.name} not supported in this version!"))
                    self._do_write_field(LUXTRONIK_PARAMETERS_WRITE, \
                        definition.index, field, write_data.safe)
                    count += 1
        finally:
            # Give the heat pump a short time to handle the value changes/calculations:
            time.sleep(WAIT_TIME_AFTER_PARAMETER_WRITE)
        LOGGER.info(self.__info.get_debug(f"Write {count} parameters"))

    def _do_write_field(self, cmd, index, field, safe=True):
        """
        Write a single field to the Luxtronik controller.

        This method checks whether the field can be safely written,
        resets its write-pending flag, validates the raw value, and
        delegates the actual write operation to write_raw()
        of the underlying interface.

        Args:
            cmd (int): Command specifying the type of write operation.
            index (int): Index of the field to write.
            field (Field): Field object containing the raw value and metadata.
            safe (bool): If True, perform safety checks before writing.

        Raises:
            ValueError: If the data to write is invalid
              or not safe for writing.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        """
        # Reset the write_pending flag, so that a failed write operation
        # is not repeated at the next write
        field.write_pending = False
        value = field.raw

        if not field.is_raw_valid():
            raise ValueError(self.__info.get_debug(
                f"Value {value} of '{field.name}' is invalid!"))

        if safe and not field.writeable:
            raise ValueError(self.__info.get_debug(
                f"'{field.name}' not safe for writing!"))

        self.__interface.write_raw(cmd, index, value)

    def _read_vector(self, vector, cmd, name):
        data = self.__interface.read_raw(cmd, 0)
        LOGGER.info(self.__info.get_debug(f"Read {len(data)} {name}"))
        self._parse(vector, data)
        return vector

    def _read_parameters(self, parameters):
        """Read parameter register values into the supplied parameter data vector."""
        return self._read_vector(
            parameters,
            LUXTRONIK_PARAMETERS_READ,
            "parameters",
        )

    def _read_calculations(self, calculations):
        """Read calculation values into the supplied calculation data vector."""
        return self._read_vector(
            calculations,
            LUXTRONIK_CALCULATIONS_READ,
            "calculations",
        )

    def _read_visibilities(self, visibilities):
        """Read visibility values into the supplied visibility data vector."""
        return self._read_vector(
            visibilities,
            LUXTRONIK_VISIBILITIES_READ,
            "visibilities",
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

        Raises:
            ValueError: If the field to write can not be resolved or the field is not safe for writing.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        """
        definition, field = get_check_and_create_def_field_pair(
            def_field_name_or_idx,
            PARAMETERS_DEFINITIONS,
            self.__version
        )

        if definition is None or field is None:
            name_or_idx = resolve_name_or_idx_input(def_field_name_or_idx)

            if not isinstance(name_or_idx, int):
                raise ValueError(self.__info.get_debug(
                    f"Target '{def_field_name_or_idx}' invalid!"))

            if safe:
                raise ValueError(self.__info.get_debug(
                    "Unknown targets can not be written when using safe=True"))

            index = name_or_idx
            try:
                self.__interface.write_raw(LUXTRONIK_PARAMETERS_WRITE, index, value)
            finally:
                # Give the heat pump a short time to handle the value changes/calculations:
                time.sleep(WAIT_TIME_AFTER_PARAMETER_WRITE)
            return

        if value is not None:
            field.value = value

        try:
            self._do_write_field(LUXTRONIK_PARAMETERS_WRITE, definition.index, field, safe)
        finally:
            # Give the heat pump a short time to handle the value changes/calculations:
            time.sleep(WAIT_TIME_AFTER_PARAMETER_WRITE)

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
