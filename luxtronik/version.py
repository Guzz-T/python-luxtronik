"""Methods and classes for supporting different firmware versions."""

from dataclasses import dataclass
import operator
from typing import Callable, Optional

from luxtronik.constants import (
    LUXTRONIK_VERSION_DETECT,
    LUXTRONIK_VERSION_LATEST,
    LUXTRONIK_VERSION_IGNORE,
    LUXTRONIK_LATEST_VERSION,
)

# List of valid operators.
# The longer operators (2 characters) must come BEFORE the shorter ones (1 character)
VALID_OPERATORS = (">=", "<=", "==", "!=", ">", "<")

# Mapping from string to python operator
OPERATORS = {
    ">": operator.gt,
    "<": operator.lt,
    ">=": operator.ge,
    "<=": operator.le,
    "==": operator.eq,
    "!=": operator.ne,
}
OPERATOR_TO_STR = {func: string for string, func in OPERATORS.items()}
VERSION_DELIMITER = "."
REQUIREMENT_DELIMITERS = [";", ","]

class CustomStrMeta(type):
    """Meta class to display the class name for log messages and similar."""
    def __str__(cls):
        """Return the class name as string."""
        return f"{cls.__name__}"

# Object to define that all version requirements are ignored
# Note: "None" acts like VER_IGNORE
class VER_IGNORE(metaclass=CustomStrMeta):
    """Sentinel indicating that version requirements should be ignored."""

# Object to define that no version requirement will match
class VER_NONE(metaclass=CustomStrMeta):
    """Sentinel indicating that no version requirement should match."""

###############################################################################
# Version methods
###############################################################################

def _normalize_version_tuple(version):
    """Expand or truncate a tuple of integers to exactly four components."""
    if not isinstance(version, tuple) or not all(type(part) is int for part in version):
        return None
    return (version + (0, 0, 0, 0))[:4]


def parse_version(version):
    """
    Parse a version string into a tuple with exactly 4 integers.
    The individual numbers correspond to `major.minor.patch.build`.
    A given tuple of integers is expanded or reduced to 4 integers.

    Examples:
        "1"         -> (1, 0, 0, 0)
        "2.1"       -> (2, 1, 0, 0)
        "3.2.1"     -> (3, 2, 1, 0)
        "1.2.3.4"   -> (1, 2, 3, 4)
        "1.2.3.4.5" -> (1, 2, 3, 4)   # extra parts are ignored
        "a.b"       -> None

    Args:
        version (str | tuple[int, ...]): Version string or version as tuple.

    Returns:
        tuple[int, int, int, int] | None: Parsed version tuple, or None if invalid.
    """
    if isinstance(version, tuple):
        return _normalize_version_tuple(version)
    elif isinstance(version, str):
        version = version.replace('v', '').replace('V', '')
        parts = version.strip().split(VERSION_DELIMITER)
        if not parts or any(not p.isdigit() for p in parts):
            return None
        return _normalize_version_tuple(tuple(int(part) for part in parts))
    else:
        return None


def parse_version_requirement(requirement_str):
    """
    Parse a version requirement string into an operator and a tuple
    with exactly 4 integers (see parse_version()).

    Args:
        requirement_str (str): Version requirement as string (e.g. ">= 1.1").

    Returns:
        tuple[Callable | None, tuple[int, int, int, int] | None]:
            The parsed operator and version. If the operator is unrecognized,
            both values are None; if the version is invalid, the version is None.
    """
    if not isinstance(requirement_str, str):
        return None, None

    requirement_str = requirement_str.strip()
    op_func = None
    for op in VALID_OPERATORS:
        if requirement_str.startswith(op):
            requirement_str = requirement_str[len(op):].strip()
            op_func = OPERATORS[op]

            version_requirement = parse_version(requirement_str)
            return op_func, version_requirement
    return None, None


def version_fulfill_requirement(current_version, op_func, version_requirement):
    """
    Check whether a version fulfills a version requirement.
    If the current version, operator, or required version is None, that check
    is skipped. `VER_NONE` never matches.

    Args:
        current_version (tuple[int, ...] | None | VER_IGNORE | VER_NONE):
            The version to check. If None or `VER_IGNORE`, returns True;
            `VER_NONE` always returns False.
        op_func (Callable | None): The operator function related to the version requirement.
            If None, returns True.
        version_requirement (tuple[int, ...] | None): The version requirement to fulfill.
            If None, returns True.

    Returns:
        bool: True if the version fulfills the given requirement, otherwise False.
    """
    if current_version is VER_NONE:
        return False
    if current_version is None or current_version is VER_IGNORE \
            or op_func is None or version_requirement is None:
        return True
    return op_func(current_version, version_requirement)


def version_in_range(version, since=None, until=None):
    """
    Check whether a version is within the specified range of `[since..until]`.
    If an argument is None, the corresponding check is skipped.

    Args:
        version (tuple[int, ...] | None | VER_IGNORE | VER_NONE): The version to check.
            If None or `VER_IGNORE`, returns True; `VER_NONE` returns False.
        since (tuple[int, ...] | None): Lower bound (inclusive).
            If None, no lower bound is applied.
        until (tuple[int, ...] | None): Upper bound (inclusive).
            If None, no upper bound is applied.

    Returns:
        bool: True if version is within the range, False otherwise.
    """
    return (version_fulfill_requirement(version, operator.ge, since)
        and version_fulfill_requirement(version, operator.le, until))


def get_version_str(version_tuple):
    """Format a version tuple or version sentinel as a string."""
    if version_tuple is VER_IGNORE or version_tuple is VER_NONE:
        return str(version_tuple)
    return VERSION_DELIMITER.join(map(str, version_tuple))


def get_op_func_str(op):
    """Return the version operator's string representation, with a trailing space."""
    op_str = OPERATOR_TO_STR.get(op)
    return op_str + " " if op_str is not None else ""


def get_since_requirement_str(version_str):
    """Format a lower-bound requirement for the given version string."""
    return get_op_func_str(operator.ge) + version_str


def get_until_requirement_str(version_str):
    """Format an upper-bound requirement for the given version string."""
    return get_op_func_str(operator.le) + version_str


def _normalize_requirement_list(requirements_list):
    """Convert string, iterable or None input into a list of requirement strings."""
    if isinstance(requirements_list, str):
        for delimiter in REQUIREMENT_DELIMITERS:
            requirements_list = requirements_list.replace(delimiter, "#")
        return [requirement for requirement in requirements_list.split("#") if requirement]
    if requirements_list is None:
        return []
    if isinstance(requirements_list, list):
        return requirements_list.copy()
    try:
        return list(requirements_list)
    except TypeError:
        return []


@dataclass(frozen=True)
class VersionRequirement:
    """One parsed comparison between a controller version and a required version."""

    ver_str: str
    op_func: Optional[Callable]
    version_requirement: Optional[tuple[int, ...]]

    @classmethod
    def from_string(cls, requirement_str):
        """
        Create a version requirement object from a version requirement string.

        Args:
            requirement_str (str): Version requirement string (e.g. ">= 1.1")

        Returns:
            VersionRequirement: The created requirement object
        """
        op_func, version_requirement = parse_version_requirement(requirement_str)
        return cls(requirement_str, op_func, version_requirement)

    def matches(self, current_version):
        """
        Check if a version fulfills the requirement represented by this object.
        Calls version_fulfill_requirement(); `VER_IGNORE` matches and `VER_NONE`
        does not.

        Args:
            current_version (tuple[int, ...] | None | VER_IGNORE | VER_NONE):
                The version to check.

        Returns:
            bool: True if version fulfills this requirement.
        """
        if not self.is_valid:
            return False
        return version_fulfill_requirement(current_version, self.op_func, self.version_requirement)

    @property
    def is_valid(self):
        """Return true if the op and the version requirement is not None."""
        return self.op_func is not None and self.version_requirement is not None

    def __str__(self):
        """Return this requirement in operator-and-version form."""
        if not self.is_valid:
            if self.ver_str is None:
                return "invalid"
            return f"invalid ({self.ver_str})"
        return get_op_func_str(self.op_func) + get_version_str(self.version_requirement)

    def __repr__(self):
        """Return the string representation of this requirement."""
        return str(self)

    def __eq__(self, other):
        """Return whether another requirement has the same operator and version."""
        return self.op_func == other.op_func and self.version_requirement == other.version_requirement


@dataclass(frozen=True)
class VersionRequirements:
    """A collection of version requirements that must all match."""

    requirements: list[VersionRequirement]

    @classmethod
    def from_list(cls, requirements_list, since=None, until=None):
        """
        Create a version requirements list from a version requirements string or list.

        Args:
            requirements_list (str | list[str] | None): Version requirements
                    string or list of requirement strings
                (e.g. ">= 1.1,< 2.0" or [">= 1.1", "< 2.0"])
            since (str | None): Optional inclusive lower-bound version.
            until (str | None): Optional inclusive upper-bound version.

        Returns:
            VersionRequirements: The created requirements object

        Note:
            When `requirements_list` is a list and `since` or `until` is provided,
            the corresponding requirement is appended to that list.
        """
        requirements_list = _normalize_requirement_list(requirements_list)
        if isinstance(since, str) and since:
            requirements_list += [get_since_requirement_str(since)]
        if isinstance(until, str) and until:
            requirements_list += [get_until_requirement_str(until)]

        requirements_list = [r for r in requirements_list if r]
        requirements = [VersionRequirement.from_string(r) for r in requirements_list]
        return cls(requirements)

    @property
    def is_valid(self):
        """Return true if all the ops and the version requirements are not None."""
        return all(req.is_valid for req in self.requirements)

    def matches(self, current_version):
        """Return whether every requirement matches; `VER_IGNORE` matches and `VER_NONE` does not."""
        if current_version is VER_NONE:
            return False
        # True if requirements is empty
        return all(req.matches(current_version) for req in self.requirements)

    def __str__(self):
        """Return the requirements joined by the configured delimiter."""
        return REQUIREMENT_DELIMITERS[0].join(map(str, self.requirements))

    def __repr__(self):
        """Return the string representation of these requirements."""
        return str(self)

    def __eq__(self, other):
        """Return whether another collection contains the same requirements."""
        len_this = len(self.requirements)
        len_other = len(other.requirements)
        return len_this == len_other and all(self.requirements[i] == other.requirements[i] for i in range(len_this))


def resolve_version_input(version_input=LUXTRONIK_VERSION_DETECT):
    """
    Resolve the version input.

    Args:
        version_input (tuple[int, ...] | str | None): This parameter defines what is returned:
            - LUXTRONIK_VERSION_DETECT sets the auto-detect-flag to True
            - LUXTRONIK_VERSION_LATEST returns the version tuple of the latest supported version
            - LUXTRONIK_VERSION_IGNORE returns the VER_IGNORE sentinel
            - a str is parsed into a version tuple
            - a tuple is parsed into a version tuple
            - None behaves like LUXTRONIK_VERSION_IGNORE
            - Invalid values also behave like LUXTRONIK_VERSION_IGNORE

    Returns:
        tuple[tuple[int, ...] | type, bool]: The resolved controller version
            (or a VER_IGNORE/VER_NONE sentinel) and a flag indicating whether
            automatic detection is required.
    """
    if version_input is None:
        return VER_IGNORE, False
    if version_input is VER_IGNORE:
        return VER_IGNORE, False
    if version_input is VER_NONE:
        return VER_NONE, False
    elif isinstance(version_input, str):
        version_lower = version_input.strip().lower()
        if version_lower == LUXTRONIK_VERSION_DETECT:
            # Set the second output parameter to True to start auto-detect
            return VER_NONE, True
        if version_lower == LUXTRONIK_VERSION_IGNORE:
            # Set the first output parameter to None to ignore the version
            return VER_IGNORE, False
        elif version_lower == LUXTRONIK_VERSION_LATEST:
            return LUXTRONIK_LATEST_VERSION, False

    resolved_version = parse_version(version_input)
    if resolved_version is None:
        # return VER_IGNORE in case of an error -> trial-and-error mode
        return VER_IGNORE, False
    return resolved_version, False
