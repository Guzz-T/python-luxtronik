"""Commonly used collection objects."""

import logging

from luxtronik.common import TrackedDict
from luxtronik.constants import (
    LUXTRONIK_16BIT_FUNCTION_NOT_AVAILABLE,
    LUXTRONIK_32BIT_FUNCTION_NOT_AVAILABLE,
)
from luxtronik.datatypes import Base
from luxtronik.definitions import LuxtronikDefinition, LuxtronikDefinitionsDictionary
from luxtronik.version import VER_IGNORE


LOGGER = logging.getLogger(__name__)


###############################################################################
# Common methods
###############################################################################

def pack_values(values, num_bits_per_chunk, reverse=True):
    """
    Packs a list of data chunks into one integer.

    Args:
        values (list[int]): raw data; distributed across multiple registers.
        num_bits_per_chunk (int): Number of bits per chunk.
        reverse (bool): Use big-endian/MSB-first if true,
            otherwise use little-endian/LSB-first order.

    Returns:
        int: Packed raw data as a single integer value.

    Note:
        The smart home interface uses a chunk size of 16 bits.
    """
    count = len(values)
    mask = (1 << num_bits_per_chunk) - 1

    result = 0
    for idx, value in enumerate(values):
        # normal: idx = 0..n-1
        # reversed index: highest chunk first
        bit_index = (count - 1 - idx) if reverse else idx

        result |= (value & mask) << (num_bits_per_chunk * bit_index)

    return result

def unpack_values(packed, count, num_bits_per_chunk, reverse=True):
    """
    Unpacks 'count' chunks from a packed integer.

    Args:
        packed (int): Packed raw data as a single integer value.
        count (int): Number of chunks to unpack.
        num_bits_per_chunk (int): Number of bits per chunk.
        reverse (bool): Use big-endian/MSB-first if true,
            otherwise use little-endian/LSB-first order.

    Returns:
        list[int]: List of unpacked raw data values.

    Note:
        The smart home interface uses a chunk size of 16 bits.
    """
    values = []
    mask = (1 << num_bits_per_chunk) - 1

    for idx in range(count):
        # normal: idx = 0..n-1
        # reversed: highest chunk first
        bit_index = (count - 1 - idx) if reverse else idx

        chunk = (packed >> (num_bits_per_chunk * bit_index)) & mask
        values.append(chunk)

    return values

def get_raw_arr(definition, field_class, data, num_bits_per_register):
    """
    Normalize the data to a list of the correct size.

    Args:
        definition (LuxtronikDefinition): Meta-data of the field.
        field_class (type Base): Field class containing the data to retrieve.
        data (int | list[int]): Data to convert into the correct size.
        num_bits_per_register (int): Number of bits per register.

    Returns:
        list[int] | None: List of length `definition.count`,
            or None if the raw data is missing or its size does not match.
    """
    # Currently, no read-modify-write function is implemented.
    # For this reason, we cannot write (and retrieve the data to write)
    # from a field with a bit_offset.
    # -> no additional code here like in `integrate_data`
    should_unpack = field_class.concatenate_multiple_data_chunks \
        and definition.count > 1
    if should_unpack and isinstance(data, int):
        # Usually big-endian (reverse=True) is used
        data = unpack_values(data, definition.count, num_bits_per_register)
    if not isinstance(data, list):
        data = [data]
    if not all(isinstance(d, int) for d in data):
        return None
    return data if len(data) == definition.count else None


def get_data_arr(definition, field, num_bits_per_register):
    """
    Normalize the field's data to a list of the correct size.

    Args:
        definition (LuxtronikDefinition): Meta-data of the field.
        field (Base): Field object containing the data to retrieve.
        num_bits_per_register (int): Number of bits per register.

    Returns:
        list[int] | None: List of length `definition.count`,
            or None if the raw data is missing or its size does not match.
    """
    data = field.raw
    return get_raw_arr(definition, field, data, num_bits_per_register)


def _extract_raw_data(definition, field_class, raw_data, num_bits_per_register, data_offset):
    """Extract the definition's register range and combine chunks if needed."""
    # Use data_offset if provided, otherwise the index
    if not isinstance(data_offset, int) or data_offset < 0:
        data_offset = definition.index

    if (data_offset + definition.count - 1) >= len(raw_data):
        # Not enough data
        return None
    if definition.count == 1:
        if not isinstance(raw_data[data_offset], int):
            return None
        return raw_data[data_offset]

    raw = raw_data[data_offset : data_offset + definition.count]
    if not all(isinstance(r, int) for r in raw):
        return None
    if len(raw) != definition.count:
        # Data lengths are not as expected
        return None
    if field_class.concatenate_multiple_data_chunks:
        # Usually big-endian (reverse=True) is used
        return pack_values(raw, num_bits_per_register)
    return raw


def _apply_bit_operations(definition, raw):
    """Apply bit offset and mask operations to the raw data."""
    if definition.bit_offset is not None and definition.num_bits is not None and raw is not None:
        if isinstance(raw, int):
            raw = (raw >> definition.bit_offset) & ((1 << definition.num_bits) - 1)
        else:
            raise ValueError("Bit operations cannot be applied to other than an integer.")
    return raw


def _is_unavailable_marker(definition, raw):
    """
    Check whether the raw value is a recognized unavailable marker.

    Args:
        definition (LuxtronikDefinition): Definition with metadata for the raw value.
        raw (int): Raw-value to check.

    Returns:
        bool: Whether the raw value is a recognized unavailable marker.
    """
    # TODO: Check if there are other magic values
    if isinstance(raw, int):
        if definition._data_type in ['INT16', 'UINT16']:
            return raw == LUXTRONIK_16BIT_FUNCTION_NOT_AVAILABLE
        if definition._data_type in ['INT32', 'UINT32']:
            return raw == LUXTRONIK_32BIT_FUNCTION_NOT_AVAILABLE
    return False


def extract_raw_value(definition, field_class, raw_data, num_bits_per_register, data_offset):
    """
    Extract the definition's register range and combine chunks if needed.
    Handle unavailable markers and apply bit operations.

    Args:
        definition (LuxtronikDefinition): Meta-data of the field.
        field_class (type Base): Field class where to integrate the data.
        raw_data (list): Source array of register values.
        num_bits_per_register (int): Number of bits per register.
        data_offset (int): Optional offset. Defaults to `definition.index`.

    Returns:
        list[int] | int | None: The raw data for the field, or None if failed.
    """
    raw = _extract_raw_data(definition, field_class, raw_data, num_bits_per_register, data_offset)
    if _is_unavailable_marker(definition, raw):
        return None
    return _apply_bit_operations(definition, raw)


def integrate_data(definition, field, raw_data, num_bits_per_register, data_offset=None):
    """
    Integrate the related parts of the `raw_data` into the field.

    Args:
        definition (LuxtronikDefinition): Meta-data of the field.
        field (Base): Field object where to integrate the data.
        raw_data (list): Source array of register values.
        num_bits_per_register (int): Number of bits per register.
        data_offset (int): Optional offset. Defaults to `definition.index`.
    """
    field.raw = extract_raw_value(definition, field, raw_data, num_bits_per_register, data_offset)

###############################################################################
# Definition / field pair
###############################################################################

def get_and_check_def(def_name_or_idx, definitions, version=VER_IGNORE):
    """
    Retrieve a definition by name or index that is supported by the controller version.
    Return the given definition only, if it is contained in the definitions.

    Args:
        def_name_or_idx (LuxtronikDefinition | str | int):
            Name, register index or the definition of the field.
        definitions (LuxtronikDefinitionsDictionary | LuxtronikDefinitionsList):
            A dictionary or list that supports definition lookup by name or index.
        version (tuple[int, ...] | None | VER_IGNORE): Version of the controller.
            The version check is not performed if this is `VER_IGNORE` or `None`.

    Returns:
        LuxtronikDefinition | None: The supplied or matching definition, or None
            if lookup fails or the definition does not support the version.
    """
    if isinstance(def_name_or_idx, LuxtronikDefinition):
        if def_name_or_idx not in definitions:
            return None
        definition = def_name_or_idx
    else:
        name_or_idx = def_name_or_idx
        definition = definitions.get(name_or_idx)
    if definition is None:
        return None
    if not definition.version.matches(version):
        LOGGER.debug(f"Field {definition.name} not valid for {version}")
        return None
    return definition

def get_and_check_def_field_pair(def_field_name_or_idx, definitions, version=VER_IGNORE):
    """
    Look up a definition by name, index, field instance, or definition object
    that is supported by the controller version.

    If `def_field_name_or_idx`
    - is a definition -> use the given definition, if it is contained in the definitions
    - is a field -> lookup the definition by the field's name
    - is a name -> lookup the definition by name
    - is an index -> lookup the definition by index

    Args:
        def_field_name_or_idx (LuxtronikDefinition | Base | str | int):
            Definition object, field object, field name or register index.
        definitions (LuxtronikDefinitionsDictionary | LuxtronikDefinitionsList):
            A dictionary or list that supports definition lookup by name or index.
        version (tuple[int, ...] | None | VER_IGNORE): Version of the controller.
            The version check is not performed if this is `VER_IGNORE` or `None`.

    Returns:
        tuple[LuxtronikDefinition | None, Base | None]:
            A definition-field-pair tuple:
            Index 0: The found or supplied definition, or None.
            Index 1: The supplied field, or None.
    """
    if isinstance(def_field_name_or_idx, Base):
        # In case we got a field, search for the definition by the field name
        field = def_field_name_or_idx
        definition = get_and_check_def(field.name, definitions, version)
    else:
        def_name_or_idx = def_field_name_or_idx
        definition = get_and_check_def(def_name_or_idx, definitions, version)
        field = None
    return definition, field

def get_check_and_create_def_field_pair(def_field_name_or_idx, definitions, version=VER_IGNORE):
    """
    Resolve a definition and its field for the given input and controller version.

    A supplied field is passed through. Otherwise, a field is created when a
    valid matching definition is found.

    Args:
        def_field_name_or_idx (LuxtronikDefinition | Base | str | int):
            Definition, field, name, or register index to resolve.
        definitions (LuxtronikDefinitionsDictionary | LuxtronikDefinitionsList):
            Definitions to search by name or index.
        version (tuple[int, ...] | None | VER_IGNORE):
            Controller version. Version requirements are ignored for `VER_IGNORE`
            and `None`.

    Returns:
        tuple[LuxtronikDefinition | None, Base | None]:
            The matching definition and field, or None for either missing value.
    """
    definition, field = get_and_check_def_field_pair(def_field_name_or_idx, definitions, version)
    if definition is None or field is not None or not definition.valid:
        return definition, field
    field = definition.create_field()
    return definition, field


class LuxtronikDefFieldPair:
    """Combines a definition and a field into a single iterable object."""

    def __init__(self, definition, field):
        """
        Initialize a definition-field-pair.

        Args:
            field (Base): The field object.
            definition (LuxtronikDefinition): The definition for this field.
        """
        self.field = field
        self.definition = definition

    def __iter__(self):
        """Yield the definition and the field to unpack the object like `d, f = pair`."""
        yield self.definition
        yield self.field

    @property
    def index(self):
        """
        Forward the `LuxtronikDefinition.index` property.
        Please check its documentation.
        """
        return self.definition.index

    @property
    def addr(self):
        """
        Forward the `LuxtronikDefinition.addr` property.
        Please check its documentation.
        """
        return self.definition.addr

    @property
    def count(self):
        """
        Forward the `LuxtronikDefinition.count` property.
        Please check its documentation.
        """
        return self.definition.count

    def get_data_arr(self, num_bits):
        """Forward the `get_data_arr` method with the stored objects. Please check its documentation."""
        return get_data_arr(self.definition, self.field, num_bits)

    def integrate_data(self, raw_data, num_bits, data_offset=-1):
        """
        Forward the `integrate_data` method with the stored objects.
        Please check its documentation.
        """
        integrate_data(self.definition, self.field, raw_data, num_bits, data_offset)

###############################################################################
# Field dictionary for data vectors
###############################################################################

class LuxtronikFieldsDictionary:
    """Dictionary that maps definitions, names or indices to added fields."""

    def __init__(self):
        """Initialize empty definition, field, and pair collections."""
        # Several names may point to the same definition and field. To save
        # memory, map names and indices to definitions, then definitions to fields.
        self._def_lookup = LuxtronikDefinitionsDictionary()
        self._field_lookup = TrackedDict({})
        # Furthermore stores the definition-to-field-lookup separate from the
        # field-definition pairs to keep the index-sorted order when adding new entries
        self._pairs = [] # list of LuxtronikDefFieldPair

    def __getitem__(self, def_field_name_or_idx):
        """Array-style access to method `get`. Please check its documentation."""
        return self.get(def_field_name_or_idx)

    def __len__(self):
        """Return the number of added fields."""
        return len(self._pairs)

    def __iter__(self):
        """Return the iterator over all definitions related to the added fields."""
        return iter([d for d, _ in self._pairs])

    def __contains__(self, def_field_name_or_idx):
        """
        Check whether the data vector contains a name, index,
        or definition matching an added field, or the field itself.

        If `def_field_name_or_idx`
        - is a definition -> check whether a field with this definition has been added
        - is a field -> check whether this field has been added
        - is a name -> check whether a field with this name has been added
        - is an index -> check whether a field with this index has been added

        Args:
            def_field_name_or_idx (LuxtronikDefinition | Base | str | int):
                Definition object, field object, field name or register index.

        Returns:
            True if the searched element was found, otherwise False.
        """
        if isinstance(def_field_name_or_idx, Base):
            return any(def_field_name_or_idx is field for field in self._field_lookup.values())
        elif isinstance(def_field_name_or_idx, LuxtronikDefinition):
            # Speed up lookup by searching directly the field dictionary.
            return def_field_name_or_idx in self._field_lookup
        else:
            return def_field_name_or_idx in self._def_lookup

    @property
    def hash(self):
        """Return the hash of the internal look-up dictionary."""
        return self._field_lookup.hash

    def values(self):
        """Return the iterator over all added fields."""
        return iter([f for _, f in self._pairs])

    def items(self):
        """Return the iterator over all added definition-field-pairs."""
        return iter(self._pairs)

    @property
    def pairs(self):
        """Return all definition-field-pairs contained herein."""
        return self._pairs

    @property
    def def_dict(self):
        """
        Return the internal definition dictionary,
        containing all definitions related to the added fields.
        """
        return self._def_lookup

    @property
    def field_dict(self):
        """
        Return the internal field dictionary,
        containing all added fields.
        """
        return self._field_lookup

    def add(self, definition, field):
        """
        Add a definition-field-pair to the internal dictionaries.

        Args:
            definition (LuxtronikDefinition): Definition related to the field.
            field (Base): Field to add.

        Note: Only use this method if the definitions order is already correct.
        """
        if definition.valid:
            self._def_lookup.add(definition)
            self._field_lookup[definition] = field
            self._pairs.append(LuxtronikDefFieldPair(definition, field))

    def add_sorted(self, definition, field):
        """
        Behaves like the normal `add` but then sorts the pairs.

        Args:
            definition (LuxtronikDefinition): Definition related to the field.
            field (Base): Field to add.
        """
        if definition.valid:
            self.add(definition, field)
            # sort _pairs by definition.index
            self._pairs.sort(key=lambda pair: pair.definition.index)

    def get(self, def_field_name_or_idx, default=None):
        """
        Retrieve an added field by definition, name or register index, or the field itself.

        If `def_field_name_or_idx`
        - is a definition -> look up the field by the definition
        - is a field -> look up the field by the field's name
        - is a name -> look up the field by the name
        - is an index -> look up the field by the index

        Args:
            def_field_name_or_idx (LuxtronikDefinition | Base | str | int):
                Definition, field, name, or register index to be used to search for the field.
            default (object): Value to return if no field is found.

        Returns:
            Base | any: The field found, or the provided default if not found.

        Note:
            If multiple fields have been added for the same index/name,
            the last added takes precedence.
        """
        definition, _ = get_and_check_def_field_pair(def_field_name_or_idx, self._def_lookup, VER_IGNORE)
        if definition is not None:
            return self._field_lookup.get(definition, default)
        return default
