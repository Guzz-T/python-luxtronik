"""Main components of the Luxtronik smart home interface."""

import logging

from luxtronik.common import classproperty
from luxtronik.constants import LUXTRONIK_VERSION_IGNORE
from luxtronik.collections import (
    get_data_arr,
    get_and_check_def,
    get_check_and_create_def_field_pair
)
from luxtronik.definitions import (
    LuxtronikDefinitionsList,
)
from luxtronik.interface import LuxtronikInterfaceInfo, LuxtronikBaseInterface
from luxtronik.exceptions import LuxDataTransferError
from luxtronik.version import VER_IGNORE, parse_version, resolve_version_input
from luxtronik.shi.constants import LUXTRONIK_SHI_REGISTER_BIT_SIZE
from luxtronik.shi.common import (
    LuxtronikSmartHomeReadHoldingsTelegram,
    LuxtronikSmartHomeReadInputsTelegram,
    LuxtronikSmartHomeWriteHoldingsTelegram,
)
from luxtronik.shi.vector import DataVectorSmartHome
from luxtronik.shi.holdings import Holdings, HOLDINGS_DEFINITIONS
from luxtronik.shi.inputs import Inputs, INPUTS_DEFINITIONS
from luxtronik.shi.contiguous import ContiguousDataBlockList


LOGGER = logging.getLogger(__name__)

READ = True
WRITE = False
SAFE = True

###############################################################################
# Smart home interface data
###############################################################################

class LuxtronikSmartHomeData:
    """
    Data vector collection for all smart home interface data vectors.

    Holds both the `holdings` and `inputs` data vectors that represent
    the smart home data exposed by the Luxtronik controller.

    Note: This class is grouped with other classes in the Luxtronik section.
    Use unique identifiers (e.g., name-mangled attributes such as `self.__version`)
    for methods and fields. The test suite checks this. Avoid calling public
    methods internally (e.g., `self.version`), as this may cause the wrong
    function to be called.
    """

    def __init__(
        self,
        holdings=None,
        inputs=None,
        version=LUXTRONIK_VERSION_IGNORE,
        safe=SAFE
    ):
        """
        Initialize a LuxtronikSmartHomeData instance.

        Args:
            holdings (Holdings): Optional holdings data vector. If not provided,
                a new `Holdings` instance is created.
            inputs (Inputs): Optional inputs data vector. If not provided,
                a new `Inputs` instance is created.
            version (tuple[int, ...] | str | None): Version to be used for creating the data vectors.
                This ensures that the data vectors only contain valid fields.
                If None is passed, all available fields are added.
                (default: LUXTRONIK_VERSION_IGNORE)
            safe (bool): If true, prevent holding fields marked as
                not secure from being written to.
        """
        version, _ = resolve_version_input(version) # no auto-detect possible here
        self.holdings = Holdings(version, safe) if holdings is None else holdings
        self.inputs = Inputs(version) if inputs is None else inputs

    @classmethod
    def empty(
        cls,
        version=LUXTRONIK_VERSION_IGNORE,
        safe=SAFE
    ):
        """
        Initialize an empty LuxtronikSmartHomeData instance
        (= no fields are added to the data vectors).

        Args:
            version (tuple[int, ...] | str | None): The version is added to the data vectors
                so some checks can be performed later.
                (default: LUXTRONIK_VERSION_IGNORE)
            safe (bool): If true, prevent holding fields marked as
                not secure from being written to.

        Returns:
            LuxtronikSmartHomeData: The newly created data collections instance.
        """
        obj = cls.__new__(cls)
        version, _ = resolve_version_input(version) # no auto-detect possible here
        obj.holdings = Holdings.empty(version, safe)
        obj.inputs = Inputs.empty(version)
        return obj

    def get_firmware_version(self):
        """Return the firmware version reported by the inputs data vector."""
        return self.inputs.get_firmware_version()


###############################################################################
# Smart home interface
###############################################################################

class LuxtronikSmartHomeInterface(LuxtronikBaseInterface):
    """
    Read/write interface for Luxtronik smart home fields.

    This class builds on the simple addr/count/data interface and
    provides indexing and name resolution for easier access.

    This interface contains an internal list of operations to be executed.
    Operations can be added to the list using the "collect" methods.
    "Send" will process the entire list and then clear it. "Read" or "write" methods
    (except "raw") also adds an operation and then processes the entire list,
    which is cleared afterwards.

    Note: This class is grouped with other classes in the Luxtronik section.
    Use unique identifiers (e.g., name-mangled attributes such as `self.__version`)
    for methods and fields. The test suite checks this. Avoid calling public
    methods internally (e.g., `self.version`), as this may cause the wrong
    function to be called.
    """

    def __init_instance(self, interface, version, holdings, inputs):
        """Reusable method to initialize all instance variables."""
        # Use name-mangling for unique field names. See class description.
        self.__interface = interface
        self.__version = version # is never none
        self.__info = LuxtronikInterfaceInfo(
            'SHI',
            interface._host,
            interface._port,
            version
        )
        self._blocks_list = []
        self._filtered_holdings = holdings
        self._filtered_inputs = inputs

    def __init__(self, interface, version=LUXTRONIK_VERSION_IGNORE):
        """
        Initialize the smart home interface.

        Args:
            interface (LuxtronikModbusInterface): The underlying read/write interface.
            version (tuple[int, ...] | str | None): Version to be used for creating fields or data vectors.
                This ensures that the data vectors only contain valid fields.
                If None is passed, all available fields are added.
                Additionally, the version is used to perform consistency checks.
                (default: LUXTRONIK_VERSION_IGNORE)
        """
        version, do_auto_detect = resolve_version_input(version)

        if do_auto_detect:
            version = LuxtronikSmartHomeInterface.determine_version(interface)
            LOGGER.info(f"Auto-detect version {version}")

        self.__init_instance(
            interface,
            version,
            LuxtronikDefinitionsList.filtered(HOLDINGS_DEFINITIONS, version),
            LuxtronikDefinitionsList.filtered(INPUTS_DEFINITIONS, version)
        )

    @classmethod
    def __temp(cls, interface):
        """Create a temporary interface that allows probing all version fields."""
        obj = cls.__new__(cls) # This bypasses __init__().
        obj.__init_instance(interface, VER_IGNORE, HOLDINGS_DEFINITIONS, INPUTS_DEFINITIONS)
        return obj

    @property
    def lock(self):
        """Return the lock shared with the underlying Modbus interface."""
        return self.__interface._lock

    @property
    def info(self):
        """Return metadata identifying this smart home interface."""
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
            interface (LuxtronikModbusInterface):  The underlying read/write interface.

        Returns:
            tuple[int, ...] | VER_IGNORE: The controller version, or `VER_IGNORE`
                if no version could be determined.
        """
        # Create a temporary interface, that allows any field, to read out the version info
        shi = LuxtronikSmartHomeInterface.__temp(interface)
        return shi.read_version()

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
        """
        definitions = INPUTS_DEFINITIONS.get_version_definitions(self.__version)
        for definition in definitions:
            field = self.read_input(definition)
            if field is not None:
                parsed = parse_version(field.get_version_str())
                if parsed is not None:
                    return parsed
        LOGGER.warning(self.__info.get_debug(
            "It was not possible to determine the controller version via the SHI."
        ))
        return VER_IGNORE

# Helper methods ##############################################################

    def _get_index_from_name(self, name):
        """
        Extract the index from an 'unknown' identifier (e.g. 'Unknown_Input_105').

        Args:
            name (str): The identifier string.

        Returns:
            int | None: The extracted index, or None if it cannot be determined.
        """
        parts = name.split("_")
        if len(parts) == 3 and parts[2].isdigit():
            return int(parts[2])
        return None

    def _get_temporary_definition_index(self, name_or_idx):
        """
        Get a register index from an integer, numeric string, or unknown-field name.

        Args:
            name_or_idx (str | int): Field name or register index.

        Returns:
            int | None: The extracted index, or None if the input is unsupported.
        """
        if isinstance(name_or_idx, int):
            return name_or_idx
        if not isinstance(name_or_idx, str):
            return None
        if name_or_idx.isdigit():
            return int(name_or_idx)
        if not name_or_idx.lower().startswith("unknown_"):
            return None

        index = self._get_index_from_name(name_or_idx)
        if index is None:
            LOGGER.debug(self.__info.get_debug(
                f"Cannot determine index from name '{name_or_idx}'. "
                "Use format 'Unknown_Input_INDEX'."
            ))
        return index

    def _try_create_definition(self, def_name_or_idx, definitions):
        """
        Retrieve a matching definition, or create a temporary unknown definition
        for a numeric index or a parseable unknown-field name. The definitions
        version requirement is ignored. Return None if the
        input cannot be resolved.

        Args:
            def_name_or_idx (LuxtronikDefinition | str | int):
                The field name, register index or a definition object.
            definitions (LuxtronikDefinitionsList):
                Definition list to look up the requested field.

        Returns:
            LuxtronikDefinition | None: A matching or temporary definition, or None
                if the input cannot be resolved.
        """
        definition = get_and_check_def(def_name_or_idx, definitions, VER_IGNORE)
        if definition is not None:
            return definition

        LOGGER.debug(self.__info.get_debug(
            f"Definition for {def_name_or_idx} "
            f"not found. Attempting to create a temporary one."
        ))

        index = self._get_temporary_definition_index(def_name_or_idx)
        if index is not None:
            return definitions.create_unknown_definition(index)

        LOGGER.debug(self.__info.get_debug(
            f"Could not find or generate a definition for {def_name_or_idx}."
        ))
        return None


# Telegram methods ############################################################

    def _create_read_telegram(self, block, telegram_type):
        """
        Create a read telegram of type `telegram_type` from this `ContiguousDataBlock`.

        Args:
            block (ContiguousDataBlock): Register block to read.
            telegram_type (class of LuxtronikSmartHomeReadTelegram):
                Type of the telegram to create.

        Returns:
            LuxtronikSmartHomeReadTelegram:
                The created telegram.
        """
        return telegram_type(block.first_addr, block.overall_count)

    def _create_write_telegram(self, block, telegram_type):
        """
        Create a write telegram of type `telegram_type` from this `ContiguousDataBlock`.

        Args:
            block (ContiguousDataBlock): Register block to write.
            telegram_type (class of LuxtronikSmartHomeWriteTelegram):
                Type of the telegram to create.

        Returns:
            LuxtronikSmartHomeWriteTelegram | None:
                The created telegram or None in case of an error.
        """
        data_arr = block.get_data_arr()
        if data_arr is None:
            LOGGER.error(self.__info.get_debug(
                f"Failed to create a {telegram_type} telegram! "
                "The provided data is not valid."
            ))
            return None
        return telegram_type(block.first_addr, data_arr)

    def _create_telegram(self, block, type_name, read_not_write):
        """
        Create a read or write telegram from this `ContiguousDataBlock`.

        Args:
            block (ContiguousDataBlock): Register block for the telegram.
            type_name (str): Name of the data vector the block belongs to.
            read_not_write (bool): Whether the operation is a read or write.

        Returns:
            LuxtronikSmartHomeReadTelegram | LuxtronikSmartHomeWriteTelegram | None:
                The created telegram or None in case of an error.
        """
        if type_name == self.holdings.name and (read_not_write == READ):
            return self._create_read_telegram(block, LuxtronikSmartHomeReadHoldingsTelegram)
        if type_name == self.inputs.name and (read_not_write == READ):
            return self._create_read_telegram(block, LuxtronikSmartHomeReadInputsTelegram)
        if type_name == self.holdings.name and (read_not_write == WRITE):
            return self._create_write_telegram(block, LuxtronikSmartHomeWriteHoldingsTelegram)
        LOGGER.error(self.__info.get_debug(
            f"Could not create a telegram for {block}. Skip this operation."
        ))
        return None

    def _create_telegrams(self, blocks_list):
        """
        Create read and/or write telegrams from the blocks list.

        Args:
            blocks_list (list[ContiguousDataBlockList]):
                List of contiguous block lists.

        Returns:
            list[tuple[ContiguousDataBlock, LuxtronikSmartHomeReadTelegram
                | LuxtronikSmartHomeWriteTelegram, bool]]:
                Blocks, telegrams, and operation types for `_send_and_integrate`.
        """
        telegrams_data = []
        for blocks in blocks_list:
            for block in blocks:
                telegram = self._create_telegram(block, blocks.type_name, blocks.read_not_write)
                if telegram is not None:
                    telegrams_data.append((block, telegram, blocks.read_not_write))
        return telegrams_data

    def _reset_write_pending_flags(self, telegrams_data):
        """
        Clear pending flags for write telegrams.
        `_create_telegrams` must be called beforehand.

        Args:
            telegrams_data (list[tuple[ContiguousDataBlockList, str, bool]]):
                Blocks, telegrams, and operation types to integrate.
        """
        for block, telegram, read_not_write in telegrams_data:
            if (read_not_write != READ):
                for part in block:
                    part.field.write_pending = False

    def _integrate_data(self, telegrams_data):
        """
        Integrate read telegram data.
        `_create_telegrams` must be called beforehand.

        Args:
            telegrams_data (list[tuple[ContiguousDataBlockList, str, bool]]):
                Blocks, telegrams, and operation types to integrate.

        Returns:
            bool: True if all data could be integrated.
        """
        success = True
        for block, telegram, read_not_write in telegrams_data:
            if (read_not_write == READ):
                # integrate_data() also resets the write_pending flag,
                # intentionally only for read fields
                valid = block.integrate_data(telegram.data)
                if not valid:
                    LOGGER.debug(self.__info.get_debug(
                        f"Failed to integrate read data into {block}"))
                success &= valid
        return success


# Main methods ################################################################

    def _prepare_read_field(self, definition, field):
        """
        Check whether the field definition matches the configured controller version.

        Args:
            definition (LuxtronikDefinition):
                Definition object related to the field to be read.
            field (Base):
                Field to be read.

        Returns:
            bool: True if all checks have been passed, False otherwise.
        """
        # Skip non-supported fields
        if not definition.version.matches(self.__version):
            return False

        return True

    def _prepare_write_field(self, definition, field, safe, data):
        """
        Check whether the field to be written
        - matches the configured controller version
        - has pending data or has a value supplied via `data`
        - is writable (if `safe` is True)
        and assigns any supplied value to the field before validating it.

        Args:
            definition (LuxtronikDefinition):
                Definition object related to the field to be written.
            field (Base):
                Field to be written.
            safe (bool): Whether to enforce the field's safety flag.
            data (any): Optional value to assign before writing.

        Returns:
            bool: True if all checks have been passed, False otherwise.
        """
        # Skip non-supported fields
        if not definition.version.matches(self.__version):
            return False

        # Skip fields that have no pending user data unless data is provided.
        if not field.write_pending and data is None:
            return False

        # Override the field's data with the provided data
        if data is not None:
            field.value = data

        # Abort if field's value is invalid
        if not field.is_raw_valid():
            return False

        # Abort if field is not writable or the value is invalid
        if safe and not field.writeable:
            return False

        # Abort if insufficient data is provided
        if not get_data_arr(definition, field, LUXTRONIK_SHI_REGISTER_BIT_SIZE):
            LOGGER.warning(self.__info.get_debug(
                "Data error / insufficient data provided: "
                f"name={definition.name}, data={field.raw}"
            ))
            return False
        return True

    def _resolve_field_for_collection(self, def_field_name_or_idx, definitions):
        """
        Resolve a field and create a temporary field for trial mode when needed.

        Args:
            def_field_name_or_idx (LuxtronikDefinition | Base | str | int):
                Field name, register index, field object, or definition object.
            definitions (LuxtronikDefinitionsList): Definitions for the field type.

        Returns:
            tuple[LuxtronikDefinition | None, Base | None]: The resolved definition
                and field, or None values when they cannot be resolved.
        """
        definition, field = get_check_and_create_def_field_pair(
            def_field_name_or_idx,
            definitions,
            self.__version,
        )
        if (
            self.__version is VER_IGNORE
            and definition is None
            and isinstance(def_field_name_or_idx, (int, str))
        ):
            definition = self._try_create_definition(def_field_name_or_idx, definitions)
            if definition is None:
                return None, None
            field = definition.create_field()
        return definition, field

    def _prepare_field_for_collection(self, definition, field, read_not_write, safe, data):
        """Validate a resolved field for its requested read or write operation."""
        if read_not_write == READ:
            return self._prepare_read_field(definition, field)
        if read_not_write == WRITE:
            return self._prepare_write_field(definition, field, safe, data)
        return True

    def _collect_field(self, blocks_list, def_field_name_or_idx, definitions, \
        read_not_write, safe, data):
        """
        Add a single field to the blocks list.

        The field may correspond to multiple registers and can be specified by
        name (str), register index (int), or directly as a field or definition object.
        The definition must match the configured version. When version filtering
        is ignored, a numeric index or parseable unknown-field name can be probed
        using a temporary definition.

        Args:
            blocks_list (list[ContiguousDataBlockList]):
                List of contiguous block lists.
            def_field_name_or_idx (LuxtronikDefinition | Base | str | int):
                Field name, register index, field object or definition object.
            definitions (LuxtronikDefinitionsList):
                List of definitions containing the desired field definition.
            read_not_write (bool): If True, the field is collected for read, otherwise for write.
            safe (bool): If True, do not collect the field for write when it is marked as non-writable.
            data (any): Optional value to assign to the field before writing.

        Returns:
            Base | None: The field added to the pending operations, or None if it cannot be collected.
        """
        if def_field_name_or_idx is None:
            return None

        definition, field = self._resolve_field_for_collection(def_field_name_or_idx, definitions)
        if definition is None:
            return None

        if not self._prepare_field_for_collection(definition, field, read_not_write, safe, data):
            return None

        blocks = ContiguousDataBlockList(definitions.name, read_not_write)
        blocks.append_single(definition, field)
        blocks_list.append(blocks)
        return field

    def _collect_fields_without_version_filter(
        self, blocks_list, data_vector, definitions, read_not_write
    ):
        """Collect every read field, or only writable fields, in trial mode."""
        blocks = ContiguousDataBlockList(definitions.name, read_not_write)
        if (read_not_write == READ):
            for definition, field in data_vector.data.items():
                # _prepare_read_field will never fail, no need to call it
                #if self._prepare_read_field(definition, field):
                blocks.append_single(definition, field)
        else:
            for definition, field in data_vector.data.items():
                if self._prepare_write_field(definition, field, data_vector.safe, None):
                    blocks.append_single(definition, field)
        if len(blocks) > 0:
            blocks_list.append(blocks)

    def _collect_versioned_read_fields(self, blocks_list, data_vector, definitions):
        """Add supported fields to read to the contiguous blocks."""
        if all(definition.version.matches(self.__version) for definition in data_vector):
            # We can directly use the prepared read-blocks
            data_vector.update_read_blocks()
            if len(data_vector._read_blocks) > 0:
                blocks_list.append(data_vector._read_blocks)
        else:
            blocks = ContiguousDataBlockList(definitions.name, True)
            for definition, field in data_vector.data.items():
                if definition.version.matches(self.__version):
                    blocks.collect(definition, field)
            if len(blocks) > 0:
                blocks_list.append(blocks)

    def _collect_versioned_write_fields(self, blocks_list, data_vector, definitions):
        """Add supported writable fields to the contiguous blocks."""
        blocks = ContiguousDataBlockList(definitions.name, False)
        # Organize data into contiguous blocks
        for definition, field in data_vector.data.items():
            if self._prepare_write_field(definition, field, data_vector.safe, None):
                blocks.collect(definition, field)
        if len(blocks) > 0:
            blocks_list.append(blocks)

    def _collect_fields(self, blocks_list, data_vector, definitions, read_not_write):
        """
        Add all fields to the blocks list.
        Fields are filtered by the configured version. When version filtering
        is ignored, all fields are scheduled for reads; writes still require
        pending, valid data for a writable field.

        Args:
            blocks_list (list[ContiguousDataBlockList]):
                List of contiguous block lists.
            data_vector (DataVectorSmartHome): The data vector class providing fields.
            definitions (LuxtronikDefinitionsList):
                List of definitions containing the desired field definitions.
            read_not_write (bool): If True, the fields are collected for read, otherwise for write.
        """
        if not isinstance(data_vector, DataVectorSmartHome):
            return

        if self.__version is VER_IGNORE:
            # Trial-and-error mode: Add a block for every field
            self._collect_fields_without_version_filter(
                blocks_list, data_vector, definitions, read_not_write
            )
            return

        if (read_not_write == READ):
            self._collect_versioned_read_fields(blocks_list, data_vector, definitions)
        else:
            self._collect_versioned_write_fields(blocks_list, data_vector, definitions)

    def _send_telegrams(self, telegrams):
        """Send the telegrams one at a time using trial-and-error, or send them all at once."""
        if self.__version is VER_IGNORE:
            # Trial-and-error mode: Send telegrams one at a time
            # and ignore LuxDataTransferError exceptions
            for telegram in telegrams:
                try:
                    self.__interface.send(telegram)
                except LuxDataTransferError:
                    pass
        else:
            # Normal mode: Send the whole telegram list
            self.__interface.send(telegrams)

    def _log_telegram_counts(self, telegrams):
        """Log the number of registers read or written."""
        count = {'hr': 0, 'hw': 0, 'ir': 0, 'u': 0}
        for t in telegrams:
            if isinstance(t, LuxtronikSmartHomeReadHoldingsTelegram):
                count['hr'] += t.count
            elif isinstance(t, LuxtronikSmartHomeReadInputsTelegram):
                count['ir'] += t.count
            elif isinstance(t, LuxtronikSmartHomeWriteHoldingsTelegram):
                count['hw'] += t.count
            else:
                count['u'] += t.count
        if count['hr'] > 0:
            LOGGER.info(self.__info.get_debug(f"Read {count['hr']} holdings"))
        if count['ir'] > 0:
            LOGGER.info(self.__info.get_debug(f"Read {count['ir']} inputs"))
        if count['hw'] > 0:
            LOGGER.info(self.__info.get_debug(f"Write {count['hw']} holdings"))
        if count['u'] > 0:
            LOGGER.info(self.__info.get_debug(f"Write {count['u']} unknowns?"))

    def _send_and_integrate(self, blocks_list):
        """
        Generate all necessary telegrams and then send them.
        Subsequently, the retrieved data is integrated into the provided fields.

        Args:
            blocks_list (list[ContiguousDataBlockList]):
                List of contiguous block lists.

        Returns:
            bool: True if the data could be integrated correctly, otherwise False.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        In trial-and-error mode, LuxDataTransferError are ignored.
        """
        # Convert the list of contiguous blocks to telegrams
        telegrams_data = self._create_telegrams(blocks_list)
        # Send all telegrams. The retrieved data is returned within the telegrams
        telegrams = [data[1] for data in telegrams_data]
        try:
            self._send_telegrams(telegrams)
        finally:
            # Reset pending flags after send
            self._reset_write_pending_flags(telegrams_data)
        self._log_telegram_counts(telegrams)
        # Transfer the data from the telegrams into the fields.
        # Ignore errors in the trial-and-error mode
        success = self._integrate_data(telegrams_data) or (self.__version == VER_IGNORE)
        return success


# Collect and send methods ####################################################

    def collect_holding_for_read(self, def_field_name_or_idx):
        """
        Collect a single field to read.
        The field must match the configured version. When version filtering is
        ignored, a numeric index or parseable unknown-field name can be probed.

        Args:
            def_field_name_or_idx (LuxtronikDefinition | Base | str | int):
                Field name, register index, field object or definition object.

        Returns:
            Base | None: The field added to the pending operations, or None if it cannot be collected.
        """
        return self._collect_field(self._blocks_list, def_field_name_or_idx, \
            self.holdings, READ, SAFE, None)

    def collect_holding_for_write(self, def_field_name_or_idx, data=None, safe=True):
        """
        Collect a single field to write.
        The field must match the configured version. When version filtering is
        ignored, a numeric index or parseable unknown-field name can be probed.
        The field must have pending data or `data` must be supplied, and it must
        pass the writable and data-validity checks.

        Args:
            def_field_name_or_idx (LuxtronikDefinition | Base | str | int):
                Field name, register index, field object or definition object.
            data (any): Optional value to assign to the field before writing.
            safe (bool): If True, do not collect the field when it is marked as non-writable.

        Returns:
            Base | None: The field object with integrated data, or None in case of an error.
        """
        return self._collect_field(self._blocks_list, def_field_name_or_idx, \
            self.holdings, WRITE, safe, data)

    def collect_holding(self, def_field_name_or_idx, data=None, safe=True):
        """
        Collect a pending field for writing and, if that succeeds, for reading.
        The field must match the configured version. When version filtering is
        ignored, a numeric index or parseable unknown-field name can be probed.
        The field must have pending data or `data` must be supplied, and it must
        pass the writable and data-validity checks.

        Args:
            def_field_name_or_idx (LuxtronikDefinition | Base | str | int):
                Field name, register index, field object or definition object.
            data (any): Optional value to assign to the field before writing.
            safe (bool): If True, do not collect the field for write when it is marked as non-writable.

        Returns:
            Base | None: The field object with integrated data, or None in case of an error.
        """
        field = self._collect_field(self._blocks_list, def_field_name_or_idx, \
            self.holdings, WRITE, safe, data)
        if field is None:
            return None
        self._collect_field(self._blocks_list, field, \
            self.holdings, READ, SAFE, None)
        return field

    def collect_holdings_for_read(self, holdings):
        """
        Schedule holdings fields valid for the configured version for reading.

        Args:
            holdings (Holdings): The holdings object containing field data.
                If None is provided, nothing is collected.
        """
        self._collect_fields(self._blocks_list, holdings, self.holdings, READ)

    def collect_holdings_for_write(self, holdings):
        """
        Collect pending, writable holdings fields valid for the configured version
        for writing.

        Args:
            holdings (Holdings): The holdings object containing field data.
                If None is provided, nothing is collected.
        """
        self._collect_fields(self._blocks_list, holdings, self.holdings, WRITE)

    def collect_holdings(self, holdings):
        """
        Schedule pending, writable holdings fields valid for the configured version
        for writing, then schedule valid holdings fields for reading.

        Args:
            holdings (Holdings): The holdings object containing field data.
                If None is provided, nothing is collected.
        """
        self.collect_holdings_for_write(holdings)
        self.collect_holdings_for_read(holdings)

    def collect_input(self, def_field_name_or_idx):
        """
        Collect a single field to read.
        The field must match the configured version. When version filtering is
        ignored, a numeric index or parseable unknown-field name can be probed.

        Args:
            def_field_name_or_idx (LuxtronikDefinition | Base | str | int):
                Field name, register index, field object or definition object.

        Returns:
            Base | None: The field object with integrated data, or None in case of an error.
        """
        return self._collect_field(self._blocks_list, def_field_name_or_idx, \
            self.inputs, READ, SAFE, None)

    def collect_inputs(self, inputs):
        """
        Schedule input fields valid for the configured version for reading.

        Args:
            inputs (Inputs): The inputs object containing field data.
                If None is provided, nothing is collected.
        """
        self._collect_fields(self._blocks_list, inputs, self.inputs, READ)

    def collect_data_for_read(self, read_data):
        """
        Schedule fields valid for the configured version from all data vectors
        in the collection for reading.

        Args:
            read_data (LuxtronikSmartHomeData): The data vector collection containing field data.
                If None is provided, nothing is collected.
        """
        if not isinstance(read_data, LuxtronikSmartHomeData):
            return
        self.collect_holdings_for_read(read_data.holdings)
        self.collect_inputs(read_data.inputs)

    def collect_data_for_write(self, write_data):
        """
        Collect pending, writable holdings fields in the data collection that
        are valid for the configured version.

        Args:
            write_data (LuxtronikSmartHomeData): The data vector collection containing field data to write.
                If None is provided, nothing is collected.
        """
        if not isinstance(write_data, LuxtronikSmartHomeData):
            return
        self.collect_holdings_for_write(write_data.holdings)

    def collect_data(self, write_data, read_data):
        """
        Schedule pending, writable holdings fields valid for the configured
        version for writing, then valid holdings and inputs for reading.

        Args:
            write_data (LuxtronikSmartHomeData): The data vector collection containing field data to write.
            read_data (LuxtronikSmartHomeData): The data vector collection containing field data to read.
        """
        if not isinstance(write_data, LuxtronikSmartHomeData):
            return
        if not isinstance(read_data, LuxtronikSmartHomeData):
            return
        self.collect_data_for_write(write_data)
        self.collect_data_for_read(read_data)

    def send(self):
        """
        Send all collected operations via the "collect" methods.
        Afterwards clears the internal list of operations.

        Returns:
            bool: True if no errors occurred, otherwise False.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        In trial-and-error mode, LuxDataTransferError are ignored.
        """
        try:
            success = self._send_and_integrate(self._blocks_list)
        finally:
            self._blocks_list = []
        return success


# Holding methods #############################################################

    @classproperty
    def holdings(cls):
        """Return the list containing all available holding definitions."""
        return HOLDINGS_DEFINITIONS

    def get_holdings(self, full_not_filtered=False):
        """
        Return all holding definitions or the version-filtered list.

        Args:
            full_not_filtered (bool): If True, return all definitions without version filtering.

        Returns:
            LuxtronikDefinitionsList: List of definitions.
        """
        if full_not_filtered:
            return self.holdings
        else:
            return self._filtered_holdings

    def create_holding(self, def_name_or_idx):
        """
        Create a holding field if the related definition matches the stored version.

        Args:
            def_name_or_idx (LuxtronikDefinition | Base | str | int):
                Definition, field, name, or register index.

        Returns:
            Base | None: On success the created field, otherwise None.

        """
        _, field = get_check_and_create_def_field_pair(
            def_name_or_idx,
            HOLDINGS_DEFINITIONS,
            self.__version
        )
        return field

    def create_holdings(self, safe=SAFE):
        """
        Create a holdings data vector only with fields that match the stored version.

        Args:
            safe (bool): If true, prevent holding fields marked as
                not secure from being written to.

        Returns:
            DataVectorSmartHome: The created data vector.
        """
        return Holdings(self.__version, safe)

    def create_empty_holdings(self, safe=SAFE):
        """
        Create an empty holdings data vector for the stored version.

        Args:
            safe (bool): If true, prevent holding fields marked as
                not secure from being written to.

        Returns:
            DataVectorSmartHome: The created data vector.
        """
        return Holdings.empty(self.__version, safe)

    def read_holding(self, def_field_name_or_idx):
        """
        Read the data of a single field.

        The field may correspond to multiple registers and can be specified by
        name (str), register index (int), or directly as a field or definition object.
        The field must match the configured version. When version filtering is
        ignored, a numeric index or parseable unknown-field name can be probed.
        The required offset is added automatically.

        Args:
            def_field_name_or_idx (LuxtronikDefinition | Base | str | int):
                Field name, register index, field object or definition object.

        Returns:
            Base | None: The field object containing the read data,
                or None if the field cannot be collected or the read failed.
        """
        field = self.collect_holding_for_read(def_field_name_or_idx)
        success = self.send()
        return field if success else None

    def read_holdings(self, holdings=None):
        """
        Read holdings fields valid for the configured version in the supplied
        or newly created data vector.

        Args:
            holdings (Holdings | None): Optional existing holdings object.
                If None is provided, a new instance is created.

        Returns:
            Holdings: The passed / created holdings data vector.
        """
        if not isinstance(holdings, Holdings):
            holdings = self.create_holdings(SAFE)

        self.collect_holdings_for_read(holdings)
        self.send()
        return holdings

    def write_holding(self, def_field_name_or_idx, value=None, safe=True):
        """
        Write the provided value, or the field's pending data if no value is supplied.

        The field may correspond to multiple registers and can be specified by
        name (str), register index (int), or directly as a field or definition object.
        The field must match the configured version. When version filtering is
        ignored, a numeric index or parseable unknown-field name can be probed.
        The required offset is added automatically.

        Args:
            def_field_name_or_idx (LuxtronikDefinition | Base | str | int):
                Field name, register index, field object or definition object.
            value (any): Optional value to assign to the field before writing.
            safe (bool): If True, aborts when the field is marked as non-writable.

        Returns:
            bool: True if the write was successful, False otherwise.
        """
        self.collect_holding_for_write(def_field_name_or_idx, value, safe)
        return self.send()

    def write_holdings(self, holdings):
        """
        Write pending data for writable holdings fields valid for the configured version.

        Args:
            holdings (Holdings): The holdings object containing field data.
                If None is provided, the write is aborted.

        Returns:
            bool: True if no errors occurred, otherwise False.
        """
        if not isinstance(holdings, Holdings):
            LOGGER.warning(self.__info.get_debug(
                "Abort write! No data to write provided."))
            return False

        self.collect_holdings_for_write(holdings)
        return self.send()

    def write_and_read_holdings(self, write_holdings, read_holdings=None):
        """
        Write pending data for writable holdings fields valid for the configured
        version, then read valid holdings fields.

        Args:
            write_holdings (Holdings): The holdings object containing field data to write.
            read_holdings (Holdings | None): The holdings object containing field data to read.

        Returns:
            Holdings: The provided or newly created holdings object.
        """
        if not isinstance(read_holdings, Holdings):
            read_holdings = self.create_holdings(SAFE)

        if not isinstance(write_holdings, Holdings):
            LOGGER.warning(self.__info.get_debug(
                "Abort write and read! No data to write provided."
            ))
            return read_holdings

        self.collect_holdings_for_write(write_holdings)
        self.collect_holdings_for_read(read_holdings)
        self.send()
        return read_holdings


# Input methods ###############################################################

    @classproperty
    def inputs(cls):
        """Return the list containing all available input definitions."""
        return INPUTS_DEFINITIONS

    def get_inputs(self, full_not_filtered=False):
        """
        Return all input definitions or the version-filtered list.

        Args:
            full_not_filtered (bool): If True, return all definitions without version filtering.

        Returns:
            LuxtronikDefinitionsList: List of definitions.
        """
        if full_not_filtered:
            return self.inputs
        else:
            return self._filtered_inputs

    def create_input(self, def_name_or_idx):
        """
        Create an input field if the related definition matches the stored version.

        Args:
            def_name_or_idx (LuxtronikDefinition | Base | str | int):
                Definition, field, name, or register index.

        Returns:
            Base | None: On success the created field, otherwise None.

        """
        _, field = get_check_and_create_def_field_pair(
            def_name_or_idx,
            INPUTS_DEFINITIONS,
            self.__version
        )
        return field

    def create_inputs(self):
        """
        Create an inputs data vector only with fields that match the stored version.

        Returns:
            DataVectorSmartHome: The created data vector.
        """
        return Inputs(self.__version, SAFE)

    def create_empty_inputs(self):
        """
        Create an empty inputs data vector for the stored version.

        Returns:
            DataVectorSmartHome: The created data vector.
        """
        return Inputs.empty(self.__version, SAFE)

    def read_input(self, def_field_name_or_idx):
        """
        Read the data of a single field.

        The field may correspond to multiple registers and can be specified by
        name (str), register index (int), or directly as a field or definition object.
        The field must match the configured version. When version filtering is
        ignored, a numeric index or parseable unknown-field name can be probed.
        The required offset is added automatically.

        Args:
            def_field_name_or_idx (LuxtronikDefinition | Base | str | int):
                Field name, register index, field object or definition object.

        Returns:
            Base | None: The field object containing the read data,
                or None if the field cannot be collected or the read failed.
        """
        field = self.collect_input(def_field_name_or_idx)
        success = self.send()
        return field if success else None

    def read_inputs(self, inputs=None):
        """
        Read input fields valid for the configured version in the supplied or
        newly created data vector.

        Args:
            inputs (Inputs | None): Optional existing inputs object.
                If None is provided, a new instance is created.

        Returns:
            Inputs: The passed / created inputs data vector.
        """
        if not isinstance(inputs, Inputs):
            inputs = self.create_inputs()

        self.collect_inputs(inputs)
        self.send()
        return inputs


# Data methods ################################################################

    def create_data(self, safe=SAFE):
        """
        Create a data vector collection only with fields that match the stored version.

        Args:
            safe (bool): If true, prevent holding fields marked as
                not secure from being written to.

        Returns:
            LuxtronikSmartHomeData: The created data vector collection.
        """
        return LuxtronikSmartHomeData(None, None, self.__version, safe)

    def create_empty_data(self, safe=SAFE):
        """
        Create an empty data vector collection for the stored version.

        Args:
            safe (bool): If true, prevent holding fields marked as
                not secure from being written to.

        Returns:
            LuxtronikSmartHomeData: The created data vector collection.
        """
        return LuxtronikSmartHomeData.empty(self.__version, safe)

    def read_data(self, read_data=None):
        """
        Read fields valid for the configured version in the supplied or newly
        created data vector collection.

        Args:
            read_data (LuxtronikSmartHomeData | None): Optional existing data vector collection.
                If None is provided, a new instance is created.

        Returns:
            LuxtronikSmartHomeData: The passed / created data vector collection.
        """
        if not isinstance(read_data, LuxtronikSmartHomeData):
            read_data = LuxtronikSmartHomeData(None, None, self.__version, SAFE)

        self.collect_data_for_read(read_data)
        self.send()
        return read_data

    def write_data(self, write_data):
        """
        Write pending data for writable holdings fields valid for the configured
        version in the data vector collection.

        Args:
            write_data (LuxtronikSmartHomeData): The data vector collection containing field data.
                If None is provided, the write is aborted.

        Returns:
            bool: True if no errors occurred, otherwise False.
        """
        if not isinstance(write_data, LuxtronikSmartHomeData):
            LOGGER.warning(self.__info.get_debug(
                "Abort write! No data to write provided."))
            return False

        self.collect_data_for_write(write_data)
        return self.send()

    def write_and_read_data(self, write_data, read_data=None):
        """
        Write pending data for writable holdings fields valid for the configured
        version, then read valid holdings and inputs in the data vector collection.

        Args:
            write_data (LuxtronikSmartHomeData): The data vector collection containing field data.
                If None is provided, the write is aborted.
            read_data (LuxtronikSmartHomeData | None): Optional existing data vector collection.
                If None is provided, a new instance is created.

        Returns:
            LuxtronikSmartHomeData: The provided or newly created data vector collection.
        """
        if not isinstance(read_data, LuxtronikSmartHomeData):
            read_data = LuxtronikSmartHomeData(None, None, self.__version, SAFE)

        if not isinstance(write_data, LuxtronikSmartHomeData):
            LOGGER.warning(self.__info.get_debug(
                "Abort write and read! No data to write provided."
            ))
            return read_data

        self.collect_data_for_write(write_data)
        self.collect_data_for_read(read_data)
        self.send()
        return read_data


# Debug methods ###############################################################

    def read_holding_raw(self, index, count=1):
        """
        Read a specified number of registers starting at the given index,
        without performing version consistency checks.
        Mainly for debugging purposes.

        The required offset is added automatically.

        Args:
            index (int): The starting register index.
            count (int): Number of registers to read (Defaults to 1).

        Returns:
            list[int]: The list of read register values.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        In trial-and-error mode, LuxDataTransferError are ignored.
        """
        telegram = LuxtronikSmartHomeReadHoldingsTelegram(index + HOLDINGS_DEFINITIONS.offset, count)
        self._send_telegrams(telegram)
        return telegram.data

    def write_holding_raw(self, index, data_arr):
        """
        Write all provided data to registers at the specified index,
        without performing version consistency checks.
        Mainly for debugging purposes.

        The required offset is added automatically.

        Args:
            index (int): Starting register index.
            data_arr (list[int]): Values to be written to the registers.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        In trial-and-error mode, LuxDataTransferError are ignored.
        """
        telegram = LuxtronikSmartHomeWriteHoldingsTelegram(index + HOLDINGS_DEFINITIONS.offset, data_arr)
        self._send_telegrams(telegram)

    def read_input_raw(self, index, count=1):
        """
        Read a specified number of registers starting at the given index,
        without performing version consistency checks.
        Mainly for debugging purposes.

        The required offset is added automatically.

        Args:
            index (int): The starting register index.
            count (int): Number of registers to read (Defaults to 1).

        Returns:
            list[int]: The list of read register values.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        In trial-and-error mode, LuxDataTransferError are ignored.
        """
        telegram = LuxtronikSmartHomeReadInputsTelegram(index + self.inputs.offset, count)
        self._send_telegrams(telegram)
        return telegram.data


# Standard methods ############################################################
# Be careful with method names!
# Identical named methods could be overridden in a derived class.

    def read(self, read_data=None):
        """
        Calls `read_data()`. Please check its documentation.
        Exists mainly to standardize the various interfaces.
        """ # noqa: DOC201
        return self.read_data(read_data)

    def write(self, write_data):
        """
        Calls `write_data()`. Please check its documentation.
        Exists mainly to standardize the various interfaces.
        """ # noqa: DOC201
        return self.write_data(write_data)

    def write_and_read(self, write_data, read_data=None):
        """
        Calls `write_and_read_data()`. Please check its documentation.
        Exists mainly to standardize the various interfaces.
        """ # noqa: DOC201
        return self.write_and_read_data(write_data, read_data)
