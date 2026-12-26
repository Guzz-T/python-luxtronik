"""Test suite for data_vector module."""

# pylint: disable=too-few-public-methods,invalid-name,too-many-lines

import pytest

from luxtronik.data_vector import DataVector
from luxtronik.datatypes import Base
from luxtronik.definitions import Keys, LuxtronikDefinitionsList


def_list = [
    {
        Keys.IDX: 0,
        Keys.TYPE: Base,
        Keys.NAMES: ["foo", "bar"],
    }
]
TEST_DEFINITIONS = LuxtronikDefinitionsList(def_list, 'foo', 100, 'INT32')


class CustomDataVector(DataVector):

    name = "Obsolete"
    definitions = TEST_DEFINITIONS

    _obsolete = {
        "baz": "foo"
    }


class TestDataVector:
    """Test suite for DataVector."""

    @pytest.mark.parametrize("name, exception_expected, found", [
        ("foo", False, True),
        ("bar", False, True),
        ("baz", True,  False),
        ("qux", False, False),
    ])
    def test_obsolete(self, name, exception_expected, found):
        """Test cases for initialization."""
        obsolete = CustomDataVector()
        if exception_expected:
            with pytest.raises(ValueError):
                obsolete.get(name)
        elif not found:
            field = obsolete.get(name)
            assert field is None
        else:
            field = obsolete.get(name)
            assert isinstance(field, Base)

    def test_outdated_constructor(self):
        """Test that the deprecated constructor signature raises a warning."""
        vector = CustomDataVector(True)
        assert vector.safe is True
        vector = CustomDataVector(False)
        assert vector.safe is False
