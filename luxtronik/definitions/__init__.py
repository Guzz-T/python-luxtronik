"""
The metadata (`index`, `count`, ...) for a field (`Base`, `SelectionBase`)
is stored as a definition object. For ease of use, all definitions
of one type (`input`, `holding`, ...) are provided as a sorted list of objects.
This usually contains only predefined definitions (generated from
`HOLDINGS_DEFINITIONS_LIST`, `INPUTS_DEFINITIONS_LIST`, ...),
but can be expanded by the user.
"""

import logging

from luxtronik.constants import (
    LUXTRONIK_VERSION_IGNORE
)
from luxtronik.definitions.keys import Keys
from luxtronik.version import (
    VER_IGNORE,
    VersionRequirements,
    resolve_version_input
)
from luxtronik.datatypes import (
    Base,
    FullVersion,
    Version,
    MajorMinorVersion,
    _normalize_name_sequence,
)


LOGGER = logging.getLogger(__name__)


###############################################################################
# LuxtronikDefinition
###############################################################################

class LuxtronikDefinition:
    """
    Metadata container for a Luxtronik data field.

    Also provides a method to create a related field object.
    """

    DEFAULT_DATA = {
        k.key_value: k.default_value for k in Keys
    }

    # It is permissible not to specify a data type.
    # In this case, all functions based on it will be disabled.
    VALID_DATA_TYPES = ("", "UINT16", "UINT32", "UINT64", "INT16", "INT32", "INT64")

    INVALID_NAME = "_invalid_"

    @classmethod
    def _get_data_dict(cls, data_dict):
        if not isinstance(data_dict, dict):
            return cls.DEFAULT_DATA
        return cls.DEFAULT_DATA | data_dict

    @classmethod
    def _normalize_names(cls, names):
        """Return cleaned names as a tuple, using a fallback if none are provided."""
        names = _normalize_name_sequence(names)
        normalized_names = tuple(str(name).strip() for name in names if str(name).strip())
        return normalized_names or (cls.INVALID_NAME,)

    @classmethod
    def _resolve_data_type(cls, configured_type, default_type):
        """Return the configured data type or the supplied default."""
        if configured_type not in cls.VALID_DATA_TYPES or configured_type == "":
            return default_type
        return str(configured_type)

    @staticmethod
    def _get_num_bits(data_type, bit_count):
        """Return an explicit bit count or derive it from the data type."""
        if bit_count:
            return bit_count
        if data_type:
            return int(data_type.replace('U', '').replace('INT', ''))
        return 0

    def _assign_fields_from_dict(self, data_dict):
        """
        Assign all fields from a data dictionary.

        Args:
            data_dict (dict): Definition values.
        """
        index = int(data_dict[Keys.IDX]) # int
        self._valid &= index >= 0
        self._index = index if self._valid else 0
        self._count = int(data_dict[Keys.COUNT]) # int
        self._valid &= self._count > 0
        self._field_type = data_dict[Keys.TYPE] # Base
        self._valid &= issubclass(self._field_type, Base)
        self._writeable = bool(data_dict[Keys.WRT]) # Boolean
        self._names = self._normalize_names(data_dict[Keys.NAMES]) # str, list[str], tuple[str, ...], or None
        successor = data_dict[Keys.SUCCESSOR] # str or None
        self._successor = str(successor) if successor is not None else None
        since = str(data_dict[Keys.SINCE]) # str or None
        until = str(data_dict[Keys.UNTIL]) # str or None
        version = str(data_dict[Keys.VERSION]) # str or None
        self._version = VersionRequirements.from_list(version, since, until)
        self._valid &= self._version.is_valid
        self._description = str(data_dict[Keys.DESC]) # str
        self._data_type = str(data_dict[Keys.DATATYPE]) # str
        bit_offset = data_dict[Keys.BIT_OFFS] # int or None
        self._bit_offset = int(bit_offset) if bit_offset is not None else None
        self._num_bits = data_dict[Keys.BIT_CNT] # int or None

    def __init__(self, data_dict, type_name, offset, data_type=""):
        """
        Initialize a definition from a data dictionary.

        Args:
            data_dict (dict): Definition values. Missing keys are filled with defaults.
            type_name (str): Type name (e.g., 'parameter', 'holding', or 'input').
            offset (int): Address offset from the specified index.
            data_type (str): Data type of the field (see VALID_DATA_TYPES).

        Notes:
            - Only 'index' is strictly required within the `data_dict`.
            - Definition dictionaries are expected to be validated by the test suite.
        """
        self.report_successor = True
        self.report_outdated_name = True
        self._valid = True
        # initialize all fields with default values, then override with the provided data_dict
        self._assign_fields_from_dict(self.DEFAULT_DATA)
        self._valid = True
        try:
            data_dict = self._get_data_dict(data_dict)
            self._assign_fields_from_dict(data_dict)
        except Exception as e:
            self._valid = False
            self._index = 0
            LOGGER.error(f"Failed to create LuxtronikDefinition: '{e}' with {data_dict}")

        self._type_name = type_name.lower()
        self._valid &= len(self._type_name) > 0

        self._offset = int(offset)
        self._addr = self._offset + self._index

        self._data_type = self._resolve_data_type(self._data_type, data_type)
        self._num_bits = self._get_num_bits(self._data_type, self._num_bits)

    @classmethod
    def unknown(cls, index, type_name, offset, data_type=""):
        """
        Create an "unknown" definition.

        Args:
            index (int): The register index of the "unknown" definition.
            type_name (str): Type name (e.g., 'holding' or 'input').
            offset (int): Address offset from the specified index.
            data_type (str): Data type of the field (see VALID_DATA_TYPES).

        Returns:
            LuxtronikDefinition: A definition marked as unknown.
        """
        return cls({
            Keys.IDX: index,
            Keys.NAMES: [f"unknown_{type_name.lower()}_{index}"],
            Keys.DATATYPE: data_type,
        }, type_name, offset)

    def __bool__(self):
        """Return True if the definition is valid."""
        return self._valid

    def __repr__(self):
        """Return a concise representation of this definition."""
        return f"(name={self.name}, field_type={self.field_type}," \
            + f" index={self.index}, count={self.count})"

    @property
    def valid(self):
        """Return whether this definition contains valid data."""
        return self._valid

    @property
    def type_name(self):
        """Return the definition category, such as parameter, holding, or input."""
        return self._type_name

    @property
    def index(self):
        """Return the register index before applying the address offset."""
        return self._index

    @property
    def offset(self):
        """Return the address offset applied to the register index."""
        return self._offset

    @property
    def addr(self):
        """Return the absolute register address."""
        return self._addr

    @property
    def count(self):
        """Return the number of registers assigned to this field."""
        return self._count

    @property
    def field_type(self):
        """Return the class used to create fields for this definition."""
        return self._field_type

    @property
    def writeable(self):
        """Return whether this field is marked as writable."""
        return self._writeable

    @property
    def data_type(self):
        """Return the raw register data type."""
        return self._data_type

    @property
    def bit_offset(self):
        """Return the bit offset of this field within its register value."""
        return self._bit_offset

    @property
    def num_bits(self):
        """Return the number of bits used by this field."""
        return self._num_bits

    @property
    def names(self):
        """Return all accepted names, with the preferred name first."""
        return self._names

    @property
    def successor(self):
        """Return the preferred name of a newer definition, if specified."""
        return self._successor

    @property
    def name(self):
        """Return the preferred name."""
        return self._names[0]

    @property
    def version(self):
        """Return the firmware version requirements for this definition."""
        return self._version

    @property
    def description(self):
        """Return the human-readable description stored in the definition."""
        return self._description

    def create_field(self):
        """
        Create a data field instance from this definition.

        Returns:
            Base | None: Field instance or None if invalid.
        """
        return self.field_type(self.names, self.writeable) if self.valid else None

###############################################################################
# Helper methods
###############################################################################

def resolve_name_or_idx_input(name_or_idx):
    """
    Normalize an input for definition lookup. Integers and strings are accepted;
    strings containing an integer are converted to integers.

    Args:
        name_or_idx (str | int): Definition name or register index.

    Returns:
        int | str: The input as integer or string. Returns an empty
            string, if the input is not valid
    """
    if isinstance(name_or_idx, int):
        return name_or_idx
    if isinstance(name_or_idx, str):
        try:
            return int(name_or_idx)
        except ValueError:
            return name_or_idx
    return '' # an empty string should not match any definition

###############################################################################
# LuxtronikDefinitionsDictionary
###############################################################################

class LuxtronikDefinitionsDictionary:
    """
    Dictionary of definitions that can be searched by index or name.

    This class is intended to speed up the lookup of definitions.
    Dictionaries are used instead of searching through a list of definitions
    one by one to find the one you are looking for.
    """

    def __init__(self):
        """Initialize empty index and name lookup tables."""
        self._index_dict = {}
        self._name_dict = {}

    def __getitem__(self, name_or_idx):
        """Return a definition by name or index."""
        return self.get(name_or_idx)

    def __contains__(self, def_name_or_idx):
        """Return whether a definition is present under the given key."""
        if isinstance(def_name_or_idx, LuxtronikDefinition):
            return any(def_name_or_idx is d for d in self._name_dict.values())
        return self._get(def_name_or_idx) is not None

    @staticmethod
    def _report_successor(definition, name_or_idx):
        """Log an outdated-definition warning once when a successor is defined."""
        if not definition.report_successor \
                or definition.successor is None:
            return
        definition.report_successor = False
        LOGGER.warning(
            f"'{definition.type_name}' definition for '{name_or_idx}' is outdated "
            f"and will be removed soon! Please use '{definition.successor}' instead."
        )

    def add(self, definition):
        """
        Add a definition to internal lookup tables.
        Existing entries will be overwritten.

        Args:
            definition (LuxtronikDefinition): Definition to add.
        """
        # Add to indices-dictionary
        self._index_dict[definition.index] = definition

        # Add to name-dictionary
        # The test suite has already verified that names are unique.
        for name in definition.names:
            if name != LuxtronikDefinition.INVALID_NAME:
                self._name_dict[name.lower()] = definition

    def get(self, name_or_idx, default=None):
        """
        Retrieve a definition by name or index.

        Args:
            name_or_idx (str | int): Definition name or register index.
            default (object): Value to return if no definition is found.

        Returns:
            LuxtronikDefinition | object: The matching definition, or the supplied default
                if no definition is found.

        Note:
            If multiple definitions added for the same index/name, the last added takes precedence.
        """
        definition = self._get(name_or_idx)
        if definition is None:
            LOGGER.debug(f"Definition for '{name_or_idx}' not found")
            return default
        self._report_successor(definition, name_or_idx)
        return definition

    def _get(self, name_or_idx):
        """
        Retrieve a definition by name or index.

        Args:
            name_or_idx (str | int): Definition name or register index.

        Returns:
            LuxtronikDefinition | None: The matching definition, or None if not found.

        Note:
            If multiple definitions added for the same index/name, the last added takes precedence.
        """
        name_or_idx = resolve_name_or_idx_input(name_or_idx)
        if isinstance(name_or_idx, int):
            return self._get_definition_by_idx(name_or_idx)
        if isinstance(name_or_idx, str):
            return self._get_definition_by_name(name_or_idx)
        return None

    def _get_definition_by_idx(self, idx):
        """
        Retrieve a definition by its index.

        Args:
            idx (int): Register index.

        Returns:
            LuxtronikDefinition | None: The matching definition, or None if not found.

        Note:
            If multiple definitions added for the same index, the last added takes precedence.
        """
        return self._index_dict.get(idx, None)

    @staticmethod
    def _report_outdated_name(definition, name):
        """Log an outdated-name warning once when used."""
        if not definition.report_outdated_name \
                or name.lower() == definition.name.lower():
            return
        definition.report_outdated_name = False
        LOGGER.warning(f"'{definition.type_name}' name '{name}' is outdated! " \
            + f"Use '{definition.name}' instead.")

    def _get_definition_by_name(self, name):
        """
        Retrieve a definition by its name (case-insensitive).

        Args:
            name (str): Definition name.

        Returns:
            LuxtronikDefinition | None: The matching definition, or None if not found.

        Note:
            If multiple definitions added for the same name, the last added takes precedence.
        """
        definition = self._name_dict.get(name.lower(), None)
        if definition is None or not definition.valid:
            return None
        self._report_outdated_name(definition, name)
        return definition


###############################################################################
# LuxtronikDefinitionsList
###############################################################################

class LuxtronikDefinitionsList:
    """
    Container for Luxtronik definitions.

    Provides lookup by index or name.
    """

    def _init_instance(self, name, offset, default_data_type, version):
        """Re-usable method to initialize all instance variables."""
        self._name = name
        self._offset = offset
        self._default_data_type = default_data_type
        self._version = version
        # sorted list of all definitions
        self._definitions = []
        self._lookup = LuxtronikDefinitionsDictionary()

    def __init__(self, definitions_list, name, offset, default_data_type):
        """
        Initialize the (by index sorted) definitions list.

        Args:
            definitions_list (list[dict]): Raw definition entries as list of data-dictionaries.
            name (str): Name related to this type of definitions (e.g. "calculation", "holding", etc.)
            offset (int): Offset applied to register indices.
            default_data_type (str): Data type used when a definition does not specify one.

        Notes on the definitions_list:
            - Must be sorted by ascending index
            - Only one entry per register index should apply to a given version.
            - If multiple definitions share an index, the last one takes precedence
              in lookups by index or name.
            - The value of count must always be greater than or equal to 1
            - All names should be unique
        """
        self._init_instance(name, offset, default_data_type, VER_IGNORE)

        # Add definition objects only for valid items.
        # The test suite verifies that definitions are sorted correctly.
        for item in definitions_list:
            d = LuxtronikDefinition(item, name, offset, default_data_type)
            if d.valid:
                self._add(d)

    @classmethod
    def filtered(cls, definitions, version):
        """
        Filter an existing definitions list by the given version
        and return the new (by index sorted) definitions list.

        Args:
            definitions (LuxtronikDefinitionsList): List of definitions to filter.
            version (tuple[int, ...] | None | VER_IGNORE | VER_NONE):
                Only definitions that match this version are added to the list.
                If None or `VER_IGNORE` is passed, all definitions are added;
                `VER_NONE` excludes all definitions.

        Returns:
            LuxtronikDefinitionsList: The newly created definitions list.
        """
        obj = cls.__new__(cls) # This bypasses __init__().
        obj._init_instance(definitions.name, definitions.offset, definitions._default_data_type, version)

        for d in definitions:
            if d.valid and d.version.matches(obj._version):
                obj._add(d)

        return obj

    def __getitem__(self, name_or_idx):
        """Return a definition by name or index."""
        return self.get(name_or_idx)

    def __contains__(self, def_name_or_idx):
        """Return whether a matching definition is present."""
        return def_name_or_idx in self._lookup

    def __len__(self):
        """Return the number of definitions in the list."""
        return len(self._definitions)

    def __iter__(self):
        """Iterate over definitions in index order."""
        return iter(self._definitions)

    def __repr__(self):
        """Return a concise representation of the definitions list."""
        defs = [repr(d) for d in self._definitions]
        return f"({self.name}, {self.offset}, {' ,'.join(defs)})"

    def create_unknown_definition(self, index):
        """
        Create an "unknown" definition.

        Args:
            index (int): The register index of the "unknown" definition.

        Returns:
            LuxtronikDefinition: A definition marked as unknown.
        """
        return LuxtronikDefinition.unknown(index, self._name, self._offset, self._default_data_type)

    @property
    def name(self):
        """Return the definition category, such as parameter, holding, or input."""
        return self._name

    @property
    def offset(self):
        """Return the address offset used by this definitions list."""
        return self._offset

    def get(self, name_or_idx, default=None):
        """
        Retrieve a definition by name or index.

        Args:
            name_or_idx (str | int): Definition name or register index.
            default (any): Value to return if no definition is found.

        Returns:
            LuxtronikDefinition | any: The matching definition, or the supplied default
                if no definition is found.

        Note:
            If multiple definitions have been added for the same index/name,
            the last added takes precedence.
        """
        return self._lookup.get(name_or_idx, default)

    def _add(self, definition):
        """
        Add a valid definition to the internal dictionaries.

        Args:
            definition (LuxtronikDefinition): Definition to add.
        """
        self._definitions.append(definition)
        self._lookup.add(definition)

    def add(self, data_dict):
        """
        Add a custom valid definition.

        If the index or a name already exists, the new definition takes
        precedence in lookups, while both definitions remain in the list.

        Args:
            data_dict (dict): Data for the definition to add.

        Returns:
            LuxtronikDefinition | None: The created definition, or None if invalid.

        Note:
            If multiple definitions have been added for the same index/name,
            the last added takes precedence.
        """
        definition = LuxtronikDefinition(
            data_dict,
            self._name,
            self._offset,
            self._default_data_type
        )
        if not definition.valid:
            return None
        self._add(definition)
        self._definitions.sort(key=lambda item: item.index)
        return definition

    def get_version_definitions(self, version=LUXTRONIK_VERSION_IGNORE):
        """
        Retrieve all definitions that represent version fields.

        Args:
            version (tuple[int, ...] | str | None): Controller version to match against
                the version requirements of the definitions.

        Returns:
            list[LuxtronikDefinition]: List of definitions whose field_type
                is either FullVersion, Version or MajorMinorVersion.
                Sorted by priority, with the first item as the preferred choice.
                Note: All of them must implement the get_version_str() method.
        """
        version, _ = resolve_version_input(version)
        # Define all data types to be searched for.
        # The order determines the priority.
        types_to_search = (FullVersion, Version, MajorMinorVersion)
        num_types = len(types_to_search)

        version_definitions_sorted = [[] for _ in range(num_types)]
        for d in self._definitions:
            for i in range(num_types):
                if d.field_type is types_to_search[i] and d.version.matches(version):
                    version_definitions_sorted[i].append(d)

        version_definitions = [elem for arr in version_definitions_sorted for elem in arr]
        return version_definitions
