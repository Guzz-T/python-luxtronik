import pytest
from types import SimpleNamespace

from luxtronik.common import TrackedDict
from luxtronik.collections import (
    _apply_bit_operations,
    get_data_arr,
    integrate_data,
    pack_values,
    unpack_values,
    get_and_check_def,
    get_and_check_def_field_pair,
    get_check_and_create_def_field_pair,
    LuxtronikDefFieldPair,
    LuxtronikFieldsDictionary,
)
from luxtronik.definitions import Keys, LuxtronikDefinition, LuxtronikDefinitionsDictionary
from luxtronik.datatypes import (
    Base,
    Unknown,
)
from luxtronik.constants import LUXTRONIK_16BIT_FUNCTION_NOT_AVAILABLE
from luxtronik.version import VER_IGNORE


###############################################################################
# Tests
###############################################################################


def test_apply_bit_operations_rejects_non_integer_raw():
    definition = SimpleNamespace(bit_offset=2, num_bits=4)

    with pytest.raises(ValueError, match="cannot be applied"):
        _apply_bit_operations(definition, "not-an-integer")

def_13 = LuxtronikDefinition({
    'index': 13,
    'count': 1,
    'names': ['bar'],
    'version': '>1.0'
}, 'test', 100)
def_17 = LuxtronikDefinition({
    'index': 17,
    'count': 1,
    'names': ['foo'],
    'version': '>=1.3'
}, 'test', 100)
def_19 = LuxtronikDefinition({
    'index': 19,
    'count': 1,
    'names': ['x'],
    'version': '<2.0'
}, 'test', 100)
field_17 = Base('foo')
defs = LuxtronikDefinitionsDictionary()
defs.add(def_13)
defs.add(def_17)
defs.add(def_19)


def test_pack_unpack_values_support_both_byte_orders():
    values = [0x12, 0x34]

    assert pack_values(values, 8) == 0x1234
    assert unpack_values(0x1234, 2, 8) == values
    assert pack_values(values, 8, reverse=False) == 0x3412
    assert unpack_values(0x3412, 2, 8, reverse=False) == values


@pytest.mark.parametrize(
    "def_name_or_idx, version, definition",
    [
        (17,       VER_IGNORE, def_17),
        ('13',     VER_IGNORE, def_13),
        ('foo',    VER_IGNORE, def_17),
        (None,     VER_IGNORE, None),
        (7.3,      VER_IGNORE, None),
        (def_17,   VER_IGNORE, def_17),
        (field_17, VER_IGNORE, None), # fields not supported here
        (17,       (3,0,0,0),  def_17),
        ('foo',    (1,0,0,0),  None),
        (def_17,   (1,0,0,0),  None),
        (field_17, (2,0,0,0),  None),
    ]
    )
def test_get_and_check_def(def_name_or_idx, version, definition):
    d = get_and_check_def(def_name_or_idx, defs, version)
    assert d == definition

@pytest.mark.parametrize(
    "def_field_name_or_idx, version, definition, field",
    [
        (17,       VER_IGNORE, def_17,   None),
        ('13',     VER_IGNORE, def_13,   None),
        ('foo',    VER_IGNORE, def_17,   None),
        (None,     VER_IGNORE, None,     None),
        (7.3,      VER_IGNORE, None,     None),
        (def_17,   VER_IGNORE, def_17,   None),
        (field_17, VER_IGNORE, def_17,   field_17),
        (17,       (3,0,0,0),  def_17,   None),
        ('foo',    (1,0,0,0),  None,     None),
        (def_17,   (1,0,0,0),  None,     None),
        (field_17, (1,0,0,0),  None,     field_17), # at least the given field is returned
    ]
    )
def test_get_and_check_def_field_pair(def_field_name_or_idx, version, definition, field):
    d, f = get_and_check_def_field_pair(def_field_name_or_idx, defs, version)
    assert d == definition
    assert f == field


@pytest.mark.parametrize(
    "def_field_name_or_idx, version, definition, field",
    [
        (17,       VER_IGNORE, def_17,   def_17.name),
        ('13',     VER_IGNORE, def_13,   def_13.name),
        ('foo',    VER_IGNORE, def_17,   def_17.name),
        (None,     VER_IGNORE, None,     None),
        (7.3,      VER_IGNORE, None,     None),
        (def_17,   VER_IGNORE, def_17,   def_17.name),
        (field_17, VER_IGNORE, def_17,   field_17),
        (17,       (3,0,0,0),  def_17,   def_17.name),
        ('foo',    (1,0,0,0),  None,     None),
        (def_17,   (1,0,0,0),  None,     None),
        (field_17, (1,0,0,0),  None,     field_17), # at least the given field is returned
    ]
    )
def test_get_check_and_create_def_field_pair(def_field_name_or_idx, version, definition, field):
    d, f = get_check_and_create_def_field_pair(def_field_name_or_idx, defs, version)
    assert d == definition
    if isinstance(field, str):
        assert isinstance(f, d.field_type)
        assert f.name == field
    else:
        assert f == field


class TestDefinitionFieldPair:

    def test_init(self):
        definition = LuxtronikDefinition.unknown(2, 'Foo', 30)
        field = definition.create_field()
        pair = LuxtronikDefFieldPair(definition, field)

        assert pair.definition is definition
        assert pair.field is field
        d, f = pair
        assert d is definition
        assert f is field

    def test_integrate_applies_zero_bit_offset(self):
        definition = LuxtronikDefinition.unknown(0, 'Foo', 0)
        definition._bit_offset = 0
        definition._num_bits = 1
        field = definition.create_field()

        integrate_data(definition, field, [0b10], 16)

        assert field.raw == 0

    def test_data_arr(self):
        definition = LuxtronikDefinition.unknown(2, 'Foo', 30)
        field = definition.create_field()
        pair = LuxtronikDefFieldPair(definition, field)

        field.concatenate_multiple_data_chunks = False
        assert get_data_arr(definition, field, 16) is None

        # get from value
        definition._count = 1
        field.raw = 5
        arr = get_data_arr(definition, field, 32)
        assert arr == [5]
        assert arr == pair.get_data_arr(32)

        # get from value
        definition._count = 1
        field.raw = 5
        arr = get_data_arr(definition, field, 16)
        assert arr == [5]
        assert arr == pair.get_data_arr(16)

        # get from array
        definition._count = 2
        field.raw = [7, 3]
        arr = get_data_arr(definition, field, 32)
        assert arr == [7, 3]
        assert arr == pair.get_data_arr(32)

        # get from array
        definition._count = 2
        field.raw = [7, 3]
        arr = get_data_arr(definition, field, 16)
        assert arr == [7, 3]
        assert arr == pair.get_data_arr(16)

        # too much data
        definition._count = 2
        field.raw = [4, 8, 1]
        arr = get_data_arr(definition, field, 16)
        assert arr is None
        assert arr == pair.get_data_arr(16)

        # insufficient data
        definition._count = 2
        field.raw = [9]
        arr = get_data_arr(definition, field, 16)
        assert arr is None
        assert arr == pair.get_data_arr(16)

        field.concatenate_multiple_data_chunks = True

        # get from array
        definition._count = 2
        field.raw = 0x00000007_00000003
        arr = get_data_arr(definition, field, 32)
        assert arr == [7, 3]
        assert arr == pair.get_data_arr(32)

        # get from array
        definition._count = 2
        field.raw = 0x0007_0003
        arr = get_data_arr(definition, field, 16)
        assert arr == [7, 3]
        assert arr == pair.get_data_arr(16)

        # too much data
        definition._count = 2
        field.raw = 0x0004_0008_0001
        arr = get_data_arr(definition, field, 16)
        assert arr == [8, 1]
        assert arr == pair.get_data_arr(16)

        # insufficient data
        definition._count = 2
        field.raw = 0x0009
        arr = get_data_arr(definition, field, 16)
        assert arr == [0, 9]
        assert arr == pair.get_data_arr(16)

    def test_integrate(self):
        definition = LuxtronikDefinition.unknown(2, 'Foo', 30)
        field = definition.create_field()
        pair = LuxtronikDefFieldPair(definition, field)
        data = [1, LUXTRONIK_16BIT_FUNCTION_NOT_AVAILABLE, 3, 4, 5, 6, 7]

        field.concatenate_multiple_data_chunks = False

        # set array
        definition._count = 2
        definition._data_type = 'INT64'
        integrate_data(definition, field, data, 32)
        assert field.raw == [3, 4]
        pair.integrate_data(data, 32, 4)
        assert field.raw == [5, 6]
        integrate_data(definition, field, data, 32, 7)
        assert field.raw == [5, 6] # insufficient data -> no update
        pair.integrate_data(data, 32, 0)
        assert field.raw == [1, LUXTRONIK_16BIT_FUNCTION_NOT_AVAILABLE]

        # set array
        definition._count = 2
        definition._data_type = 'INT32'
        integrate_data(definition, field, data, 16)
        assert field.raw == [3, 4]
        pair.integrate_data(data, 16, 4)
        assert field.raw == [5, 6]
        integrate_data(definition, field, data, 16, 7)
        assert field.raw == [5, 6] # insufficient data -> no update
        pair.integrate_data(data, 16, 0)
        assert field.raw == [1, LUXTRONIK_16BIT_FUNCTION_NOT_AVAILABLE]

        # set value
        definition._count = 1
        definition._data_type = 'INT32'
        integrate_data(definition, field, data, 32)
        assert field.raw == 3
        pair.integrate_data(data, 32, 5)
        assert field.raw == 6
        integrate_data(definition, field, data, 32, 9)
        assert field.raw == 6 # insufficient data -> no update
        pair.integrate_data(data, 32, 1)
        # Currently there is no magic "not available" value for 32 bit values -> not None
        # This applies also to similar lines below
        assert field.raw == LUXTRONIK_16BIT_FUNCTION_NOT_AVAILABLE

        # set value
        definition._count = 1
        definition._data_type = 'INT16'
        integrate_data(definition, field, data, 16)
        assert field.raw == 3
        pair.integrate_data(data, 16, 5)
        assert field.raw == 6
        integrate_data(definition, field, data, 16, 9)
        assert field.raw == 6 # insufficient data -> no update
        pair.integrate_data(data, 16, 1)
        assert field.raw == 6 # function not available -> no update

        field.concatenate_multiple_data_chunks = True

        # set array
        definition._count = 2
        definition._data_type = 'INT64'
        integrate_data(definition, field, data, 32)
        assert field.raw == 0x00000003_00000004
        pair.integrate_data(data, 32, 4)
        assert field.raw == 0x00000005_00000006
        integrate_data(definition, field, data, 32, 7)
        assert field.raw == 0x00000005_00000006 # insufficient data -> no update
        pair.integrate_data(data, 32, 0)
        assert field.raw == 0x00000001_00007FFF

        # set array
        definition._count = 2
        definition._data_type = 'INT32'
        integrate_data(definition, field, data, 16)
        assert field.raw == 0x0003_0004
        pair.integrate_data(data, 16, 4)
        assert field.raw == 0x0005_0006
        integrate_data(definition, field, data, 16, 7)
        assert field.raw == 0x0005_0006 # insufficient data -> no update
        pair.integrate_data(data, 16, 0)
        assert field.raw == 0x0001_7FFF

        # set value
        definition._count = 1
        definition._data_type = 'INT32'
        integrate_data(definition, field, data, 32)
        assert field.raw == 0x00000003
        pair.integrate_data(data, 32, 5)
        assert field.raw == 0x00000006
        integrate_data(definition, field, data, 32, 9)
        assert field.raw == 0x00000006 # insufficient data -> no update
        pair.integrate_data(data, 32, 1)
        assert field.raw == 0x00007FFF

        # set value
        definition._count = 1
        definition._data_type = 'INT16'
        integrate_data(definition, field, data, 16)
        assert field.raw == 0x0003
        pair.integrate_data(data, 16, 5)
        assert field.raw == 0x0006
        integrate_data(definition, field, data, 16, 9)
        assert field.raw == 0x0006 # insufficient data -> no update
        pair.integrate_data(data, 16, 1)
        assert field.raw == 0x0006 # function not available -> no update

        field.concatenate_multiple_data_chunks = False

    def test_integrate_rejects_negative_count(self):
        definition = LuxtronikDefinition.unknown(0, 'Foo', 0)
        definition._count = -1
        field = definition.create_field()

        integrate_data(definition, field, [1, 2], 16)

        assert field.raw is None

    def test_integrate_all_int(self):
        definition = LuxtronikDefinition.unknown(2, 'Foo', 30)
        field = definition.create_field()
        pair = LuxtronikDefFieldPair(definition, field)
        data = [1, 3, 4, 'foo', 5, 6, 7]

        field.concatenate_multiple_data_chunks = False

        # set array
        definition._count = 2
        definition._data_type = 'INT32'
        integrate_data(definition, field, data, 32)
        assert field.raw is None
        pair.integrate_data(data, 32, 3)
        assert field.raw is None
        integrate_data(definition, field, data, 32, 2)
        assert field.raw is None


class TestLuxtronikFieldsDictionary:

    def test_init(self):
        d = LuxtronikFieldsDictionary()

        assert type(d._def_lookup) is LuxtronikDefinitionsDictionary
        assert d.def_dict is d._def_lookup
        assert type(d._field_lookup) is TrackedDict
        assert d.field_dict is d._field_lookup
        assert type(d._pairs) is list
        assert d.pairs is d._pairs
        assert len(d.field_dict) == 0
        assert len(d.pairs) == 0

    def test_add(self):
        d = LuxtronikFieldsDictionary()
        assert len(d) == 0
        assert len(d.pairs) == 0

        u = LuxtronikDefinition.unknown(1, "test", 0)
        f = u.create_field()
        d.add(u, f)
        assert len(d) == 1
        assert len(d.pairs) == 1
        assert d.pairs[0].definition is u
        assert d.pairs[0].field is f

        u = LuxtronikDefinition.unknown(2, "test", 0)
        f = u.create_field()
        d.add(u, f)
        assert len(d) == 2
        assert len(d.pairs) == 2
        assert d.pairs[1].definition is u
        assert d.pairs[1].field is f

        u = LuxtronikDefinition.unknown(0, "test", 0)
        f = u.create_field()
        d.add_sorted(u, f)
        assert len(d) == 3
        assert len(d._pairs) == 3
        assert d.pairs[0].definition is u
        assert d.pairs[0].field is f

        invalid_definition = LuxtronikDefinition.unknown(-1, "test", 0)
        d.add(invalid_definition, None)
        d.add_sorted(invalid_definition, None)
        assert len(d) == 3

    def create_instance(self):
        d = LuxtronikFieldsDictionary()
        u = LuxtronikDefinition.unknown(1, "test", 0)
        d.add(u, u.create_field())
        u = LuxtronikDefinition.unknown(2, "test", 0)
        d.add(u, u.create_field())
        b = LuxtronikDefinition({
            Keys.IDX: 2,
            Keys.TYPE: Base,
            Keys.NAMES: ["base2"],
        }, "test", 0)
        f = b.create_field()
        d.add(b, f)
        b = LuxtronikDefinition({
            Keys.IDX: 3,
            Keys.TYPE: Base,
            Keys.NAMES: ["base3"],
        }, "test", 0)
        d.add(b, b.create_field())
        return d, u, f

    def test_len(self):
        d, _, _ = self.create_instance()
        # 3 different indices
        assert len(d) == 4
        assert len(d.pairs) == 4

    def test_get_contains(self):
        d, u, f = self.create_instance()
        assert "1" in d
        assert d["1"].name == "unknown_test_1"
        assert "unknown_test_1" in d
        assert d["unknown_test_1"].name == "unknown_test_1"
        assert 2 in d
        assert d[2].name == "base2"
        assert "unknown_test_2" in d
        assert d["unknown_test_2"].name == "unknown_test_2"
        assert "base2" in d
        assert d["base2"].name == "base2"
        assert "base3" in d
        assert d.get("base3").name == "base3"
        assert u in d
        assert d[u].name == "unknown_test_2"
        assert f in d
        assert d[f].name == "base2"

        same_name_definition = LuxtronikDefinition({
            Keys.IDX: 9,
            Keys.NAMES: ["base2"],
        }, "test", 0)
        assert same_name_definition not in d

    def test_default(self):
        d, u, f = self.create_instance()
        assert 4 not in d
        default = object()
        assert d.get(4, default) is default
        assert d.get(4) is None

    def test_iter(self):
        d, _, _ = self.create_instance()
        for idx, d in enumerate(d):
            if idx == 0:
                assert d.name == "unknown_test_1"
                assert d.index == 1
            if idx == 1:
                assert d.name == "unknown_test_2"
                assert d.index == 2
            if idx == 2:
                assert d.name == "base2"
                assert d.index == 2
            if idx == 3:
                assert d.name == "base3"
                assert d.index == 3

    def test_values(self):
        d, _, _ = self.create_instance()
        for idx, f in enumerate(d.values()):
            if idx == 0:
                assert type(f) is Unknown
                assert f.name == "unknown_test_1"
            if idx == 1:
                assert type(f) is Unknown
                assert f.name == "unknown_test_2"
            if idx == 2:
                assert type(f) is Base
                assert f.name == "base2"
            if idx == 3:
                assert type(f) is Base
                assert f.name == "base3"

    def test_items(self):
        d, _, _ = self.create_instance()
        for idx, (d, f) in enumerate(d.items()):
            if idx == 0:
                assert d.index == 1
                assert type(f) is Unknown
                assert f.name == "unknown_test_1"
            if idx == 1:
                assert d.index == 2
                assert type(f) is Unknown
                assert f.name == "unknown_test_2"
            if idx == 2:
                assert d.index == 2
                assert type(f) is Base
                assert f.name == "base2"
            if idx == 3:
                assert d.index == 3
                assert type(f) is Base
                assert f.name == "base3"

    class MyTestClass:
        pass


class TestTrackedDict:

    def test_init_and_read_operations(self):
        tracked = TrackedDict({"first": 1}, second=2)
        initial_hash = tracked.hash

        assert dict(tracked) == {"first": 1, "second": 2}
        assert tracked["first"] == 1
        assert list(tracked) == ["first", "second"]
        assert len(tracked) == 2
        assert isinstance(initial_hash, str)
        assert initial_hash
        assert tracked.hash == initial_hash
        assert repr(tracked).startswith("TrackedDict({")

    def test_item_assignment_and_deletion_update_hash(self):
        tracked = TrackedDict()
        initial_hash = tracked.hash

        tracked["key"] = "value"
        assigned_hash = tracked.hash
        assert assigned_hash != initial_hash
        assert tracked["key"] == "value"

        del tracked["key"]
        assert tracked.hash != assigned_hash
        assert len(tracked) == 0

    def test_mutable_mapping_methods_update_hash(self):
        tracked = TrackedDict()

        previous_hash = tracked.hash
        tracked.update({"first": 1})
        assert tracked.hash != previous_hash

        previous_hash = tracked.hash
        assert tracked.setdefault("second", 2) == 2
        assert tracked.hash != previous_hash

        previous_hash = tracked.hash
        assert tracked.setdefault("second", 3) == 2
        assert tracked.hash == previous_hash

        previous_hash = tracked.hash
        assert tracked.pop("first") == 1
        assert tracked.hash != previous_hash

        tracked["third"] = 3
        previous_hash = tracked.hash
        popped = tracked.popitem()
        assert popped in (("second", 2), ("third", 3))
        assert popped[0] not in tracked
        assert tracked.hash != previous_hash

        tracked["fourth"] = 4
        previous_hash = tracked.hash
        tracked.clear()
        assert tracked.hash != previous_hash
        assert len(tracked) == 0
