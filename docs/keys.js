window.KEYS = {
  "index": {
      "key": "index",
      "requirement": "mandatory",
      "default_value": "-1",
      "description": "The underlying numerical index or offset of the data field in the Luxtronik data stream."
  },
  "count": {
      "key": "count",
      "requirement": "optional",
      "default_value": "1",
      "description": "The number of elements associated with this entry (currently 16 bits per element in inputs/holdings and 32 bits per element in calculations/parameters/visibilities), or the number of data points."
  },
  "type": {
      "key": "type",
      "requirement": "optional",
      "default_value": "<class 'luxtronik.datatypes.Unknown'>",
      "description": "The data type to be used to interpret the corresponding raw value."
  },
  "writeable": {
      "key": "writeable",
      "requirement": "optional",
      "default_value": "False",
      "description": "Boolean flag indicating whether the field can be modified (True) or is read-only (False)."
  },
  "names": {
      "key": "names",
      "requirement": "optional",
      "default_value": "None",
      "description": "A list or tuple of human-readable names. The first name is preferred. The other names are also accepted, but using one triggers a warning. A single string can be used instead of a list/tuple."
  },
  "successor": {
      "key": "successor",
      "requirement": "optional",
      "default_value": "None",
      "description": "Reference to a newer definition for this entry. Set this to the preferred name of another field to trigger a warning when this entry is used."
  },
  "since": {
      "key": "since",
      "requirement": "optional",
      "default_value": "",
      "description": "The minimum firmware version (>=) required to support this field (deprecated). Use VERSION instead. This requirement is combined using logical AND with the VERSION and UNTIL requirements. Example: 1.5"
  },
  "until": {
      "key": "until",
      "requirement": "optional",
      "default_value": "",
      "description": "The last firmware version (<=) that supports this field before it is removed (deprecated). Use VERSION instead. This requirement is combined using logical AND with the VERSION and SINCE requirements. Example: 2.0"
  },
  "version": {
      "key": "version",
      "requirement": "optional",
      "default_value": "",
      "description": "The firmware version requirements to support this field. Multiple requirements can be separated by commas or semicolons. They are combined using logical AND with the SINCE and UNTIL requirements. Example: >=1.5,<2.0"
  },
  "datatype": {
      "key": "datatype",
      "requirement": "optional",
      "default_value": "",
      "description": "The raw data type used to decode the register value. It determines signed or unsigned interpretation and the register width. Example: UINT32, INT16"
  },
  "bit_offset": {
      "key": "bit_offset",
      "requirement": "optional",
      "default_value": "None",
      "description": "The bit offset indicating the position at which this field's data begins. Primarily used for elements that consist of multiple fields, such as the running-status bits grouped together in a single element."
  },
  "bit_count": {
      "key": "bit_count",
      "requirement": "optional",
      "default_value": "None",
      "description": "The number of bits that make up the data for this field. Primarily used for elements that consist of multiple fields, such as the running-status bits grouped together in a single element."
  },
  "unit": {
      "key": "unit",
      "requirement": "information",
      "default_value": "",
      "description": "For informational purposes only: The physical unit of measurement (e.g., °C, bar, kW, l/h) for the value."
  },
  "default": {
      "key": "default",
      "requirement": "information",
      "default_value": "",
      "description": "For informational purposes only: The fallback or default value used when no specific configuration is retrieved."
  },
  "range": {
      "key": "range",
      "requirement": "information",
      "default_value": "",
      "description": "For informational purposes only: The allowed range of values, represented as a dictionary with the keys MIN and MAX."
  },
  "min": {
      "key": "min",
      "requirement": "information",
      "default_value": "",
      "description": "For informational purposes only: This key is defined for the RANGE dictionary. The lower bound or minimum valid numeric value for the raw value."
  },
  "max": {
      "key": "max",
      "requirement": "information",
      "default_value": "",
      "description": "For informational purposes only: This key is defined for the RANGE dictionary. The upper bound or maximum valid numeric value for the raw value."
  },
  "description": {
      "key": "description",
      "requirement": "information",
      "default_value": "",
      "description": "For informational purposes only: A descriptive string explaining the purpose of this field."
  }
};
