"""Information about all available keys for the definition entries."""

from enum import Enum
from luxtronik.datatypes import Unknown


class Keys(str, Enum):
    """
    Enum that holds all available definition keys and their descriptions.

    Use e.g. Keys.IDX to access the index value within a dictionary
    or Keys.IDX.description to query the description of the related key.
    """

    # KEY = (
    #    key_value
    #    requirement
    #    default_value
    #    description
    # )

    IDX = (
        "index",
        "mandatory",
        -1,
        "The underlying numerical index or offset of the data field in the Luxtronik data stream."
    )

    COUNT = (
        "count",
        "optional",
        1,
        "The number of elements associated with this entry "
        "(currently 16 bits per element in inputs/holdings and 32 bits "
        "per element in calculations/parameters/visibilities), or the number of data points."
    )

    TYPE = (
        "type",
        "optional",
        Unknown,
        "The data type to be used to interpret the corresponding raw value.")

    WRT = (
        "writeable",
        "optional",
        False,
        "Boolean flag indicating whether the field can be modified (True) or is read-only (False)."
    )

    NAMES = (
        "names",
        "optional",
        None,
        "A list or tuple of human-readable names. The first name is preferred. "
        "The other names are also accepted, but using one triggers a warning. "
        "A single string can be used instead of a list/tuple."
    )

    SUCCESSOR = (
        "successor",
        "optional",
        None,
        "Reference to a newer definition for this entry. Set this to the preferred name "
        "of another field to trigger a warning when this entry is used."
    )

    SINCE = (
        "since",
        "optional",
        "",
        "The minimum firmware version (>=) required to support this field (deprecated). "
        "Use VERSION instead. This requirement is combined using logical AND with the "
        "VERSION and UNTIL requirements. "
        "Example: 1.5"
    )

    UNTIL = (
        "until",
        "optional",
        "",
        "The last firmware version (<=) that supports this field before it is removed (deprecated). "
        "Use VERSION instead. This requirement is combined using logical AND with the "
        "VERSION and SINCE requirements. "
        "Example: 2.0"
    )

    VERSION = (
        "version",
        "optional",
        "",
        "The firmware version requirements to support this field. "
        "Multiple requirements can be separated by commas or semicolons. "
        "They are combined using logical AND with the SINCE and UNTIL requirements. "
        "Example: >=1.5,<2.0"
    )

    DATATYPE = (
        "datatype",
        "optional",
        "",
        "The raw data type used to decode the register value. "
        "It determines signed or unsigned interpretation and the register width. "
        "Example: UINT32, INT16"
    )

    BIT_OFFS = (
        "bit_offset",
        "optional",
        None,
        "The bit offset indicating the position at which this field's data begins. "
        "Primarily used for elements that consist of multiple fields, such as the running-status "
        "bits grouped together in a single element."
    )

    BIT_CNT = (
        "bit_count",
        "optional",
        None,
        "The number of bits that make up the data for this field. "
        "Primarily used for elements that consist of multiple fields, such as the running-status "
        "bits grouped together in a single element."
    )

    UNIT = (
        "unit",
        "information",
        "",
        "For informational purposes only: "
        "The physical unit of measurement (e.g., °C, bar, kW, l/h) for the value."
    )

    DEFAULT = (
        "default",
        "information",
        "",
        "For informational purposes only: "
        "The fallback or default value used when no specific configuration is retrieved."
    )

    RANGE = (
        "range",
        "information",
        "",
        "For informational purposes only: "
        "The allowed range of values, represented as a dictionary with the keys MIN and MAX."
    )

    MIN = (
        "min",
        "information",
        "",
        "For informational purposes only: "
        "This key is defined for the RANGE dictionary. "
        "The lower bound or minimum valid numeric value for the raw value."
    )

    MAX = (
        "max",
        "information",
        "",
        "For informational purposes only: "
        "This key is defined for the RANGE dictionary. "
        "The upper bound or maximum valid numeric value for the raw value."
    )

    DESC = (
        "description",
        "information",
        "",
        "For informational purposes only: "
        "A descriptive string explaining the purpose of this field."
    )


    def __new__(cls, key_value: str, requirement: str, default_value, description: str):
        """Create a string enum member and attach its definition metadata."""
        # Create a string object to provide a keys.XXX access to key_value
        obj = str.__new__(cls, key_value)
        obj._value_ = key_value

        # Afterwards add all properties
        obj.key_value = key_value
        obj.requirement = requirement
        obj.default_value = default_value
        obj.description = description
        return obj
