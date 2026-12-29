"""Test suite for datatypes module."""

# pylint: disable=too-few-public-methods,invalid-name,too-many-lines

import datetime

import pytest

from luxtronik.datatypes import (
    Base,
    BitMaskBase,
    SelectionBase,
    ScalingBase,
    Celsius,
    Bool,
    Frequency,
    Seconds,
    IPv4Address,
    Timestamp,
    Errorcode,
    Kelvin,
    Pressure,
    Percent,
    Percent2,
    Speed,
    Power,
    PowerKW,
    Energy,
    Energy2,
    Voltage,
    Voltage2,
    Hours,
    HoursUInt32,
    Hours2,
    Minutes,
    Flow,
    Level,
    Count,
    Character,
    MajorMinorVersion,
    FullVersion,
    Icon,
    HeatingMode,
    CoolingMode,
    HotWaterMode,
    PoolMode,
    MixedCircuitMode,
    SolarMode,
    VentilationMode,
    HeatpumpCode,
    BivalenceLevel,
    OperationMode,
    SwitchoffFile,
    MainMenuStatusLine1,
    MainMenuStatusLine2,
    SecOperationMode,
    AccessLevel,
    Unknown,
    TimerProgram,
    TimeOfDay,
    TimeOfDay2,
    Version,
)


def check_pair(datatype, raw_value, value):
    """Checks whether a pair of values are converted to each other."""
    assert datatype.from_heatpump(raw_value) == value
    assert datatype.to_heatpump(value) == raw_value


def check_round_trip(datatype, val):
    """Check whether a raw value is persistent under a round-trip."""
    assert datatype.to_heatpump(datatype.from_heatpump(val)) == val


class TestBase:
    """Test suite for Base data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Base("base")
        assert a.name == "base"
        assert a.writeable is False
        assert a.unit is None

        b = Base("base", writeable=True)
        assert b.name == "base"
        assert b.writeable is True

        c = Base("base", True)
        assert c.name == "base"
        assert c.writeable is True

    def test_from_heatpump(self):
        """Test cases for from_heatpump function."""

        assert Base.from_heatpump(23) == 23
        assert Base.from_heatpump(None) is None

    def test_to_heatpump(self):
        """Test cases for to_heatpump function."""

        assert Base.to_heatpump(42) == 42
        assert Base.to_heatpump(None) is None

    def test_name(self):
        """Test cases for name property."""
        base = Base(["foo", "bar"])

        assert base.name == "foo"

    @pytest.mark.parametrize(
        "names, expected",
        [
            ("foo", ("foo",)),
            (["foo", "bar"], ("foo", "bar")),
            (("foo", "bar"), ("foo", "bar")),
        ],
    )
    def test_names_are_stored_as_tuple(self, names, expected):
        base = Base(names)

        assert base._names == expected

    def test_empty_name(self):
        """Test cases for name property."""
        with pytest.raises(ValueError):
            Base("")
        with pytest.raises(ValueError):
            Base([])
        with pytest.raises(ValueError):
            Base(None)

    def test_value_property(self):
        """Test case for value property."""

        a = Base("base")
        a._raw = 19
        assert a.value == 19

    def test_value_setter(self):
        """Test case for the value setter."""

        a = Base("base")
        a.value = 33
        assert a._raw == 33

    def test_raw_property(self):
        """Test case for raw property."""

        a = Base("base")
        a._raw = 45
        assert a.raw == 45

    def test_raw_setter(self):
        """Test case for the raw setter."""

        a = Base("base")
        a.raw = 6699
        assert a._raw == 6699

    def test_repr(self):
        """Test cases for __repr__ function."""

        a = Base("base")
        a.value = 123
        a.raw = 123

        assert a.__repr__() == "Base (name: base, writeable: False, value: 123, raw: 123, write_pending: False, class: None, unit: None)"

    def test_str(self):
        """Test cases for __str__ function."""

        a = Base("base")
        a.value = 99
        assert a.__str__() == "99"

        b = Base("base")
        b.value = None
        assert b.__str__() == "None"

    def test_eq(self):
        """Test cases for __eq__ function."""

        a = Base("base")
        b = Base("base")
        assert a == b

        c = Base("base")
        d = Bool("bool")
        assert c != d

        assert a != "b"

    def test_lt(self):
        """Test cases for __lt__ function."""

        a = Base("base")
        a.value = 1
        b = Base("base")
        b.value = 2
        assert a < b
        assert not (b < a)

    def test_lt_uninitialized_values(self):
        a = Base("base")
        b = Base("base")
        other_type = Bool("bool")
        other_type.value = 2

        assert not a < b
        assert a <= b
        assert a >= b
        with pytest.raises(TypeError):
            a < other_type
        with pytest.raises(TypeError):
            a <= other_type
        with pytest.raises(TypeError):
            a > other_type
        with pytest.raises(TypeError):
            a >= other_type

    def test_comparisons_with_non_base_return_not_implemented(self):
        value = Base("base")

        for method_name in ("__lt__", "__le__", "__gt__", "__ge__"):
            assert getattr(value, method_name)(object()) is NotImplemented

    def test_comparison_operators_with_values(self):
        lower = Base("base")
        lower.raw = 1
        higher = Base("base")
        higher.raw = 2

        assert lower <= higher
        assert higher > lower
        assert higher >= lower
        assert not lower > higher
        assert not higher <= lower
        assert not lower >= higher
        assert not lower > Base("empty")
        assert not Base("empty") > lower

    def test_clear_without_preserving_raw_value(self):
        value = Base("base")
        value.raw = 42

        value.clear(preserve_raw_value=False)

        assert value.raw is None
        assert not value.write_pending

    # TODO: Test stability of converting back and forth, i.e.
    # luxtronik.datatypes.Celsius("").from_heatpump(luxtronik.datatypes.Celsius("").to_heatpump(0.11))


class TestMeasurementType:
    """Test suite for legacy measurement types."""

    def test_measurement_type(self):
        expected_types = {
            Base: None,
            BitMaskBase: None,
            SelectionBase: None,
            ScalingBase: None,
            Celsius: "celsius",
            Bool: "boolean",
            Frequency: "Hz",
            Seconds: "seconds",
            IPv4Address: "ipaddress",
            Timestamp: "timestamp",
            Errorcode: "errorcode",
            Kelvin: "kelvin",
            Pressure: "bar",
            Percent: "percent",
            Percent2: "percent",
            Speed: "rpm",
            Power: "W",
            PowerKW: "kW",
            Energy: "energy",
            Energy2: "energy",
            Voltage: "voltage",
            Voltage2: "voltage",
            Hours: "hours",
            HoursUInt32: "hours",
            Hours2: "hours",
            Minutes: "minutes",
            Flow: "flow",
            Level: "level",
            Count: "count",
            Character: "character",
            Version: "version",
            MajorMinorVersion: "version",
            FullVersion: "version",
            Icon: "icon",
            HeatingMode: "selection",
            CoolingMode: "selection",
            HotWaterMode: "selection",
            PoolMode: "selection",
            MixedCircuitMode: "selection",
            SolarMode: "selection",
            VentilationMode: "selection",
            HeatpumpCode: "selection",
            BivalenceLevel: "selection",
            OperationMode: "selection",
            SwitchoffFile: "selection",
            MainMenuStatusLine1: "selection",
            MainMenuStatusLine2: "selection",
            SecOperationMode: "selection",
            AccessLevel: "selection",
            TimerProgram: "selection",
            TimeOfDay: "timeofday",
            TimeOfDay2: "timeofday2",
            Unknown: None,
        }
        for datatype, expected_type in expected_types.items():
            assert datatype.measurement_type == expected_type

    def test_measurement_type_is_available_on_instances(self):
        assert Celsius("celsius").measurement_type == "celsius"


class TestSelectionBase:
    """Test suite for SelectionBase data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = SelectionBase("selection_base")
        assert a.name == "selection_base"
        assert not a.codes
        assert len(a.codes) == 0
        assert a.unit is None

    def test_options(self):
        """Test cases for options property."""

        a = SelectionBase("selection")
        assert len(a.options()) == 0
        assert a.options() == list(a.codes.values())

    def test_from_heatpump(self):
        """Test cases for from_heatpump function."""

        a = SelectionBase("selection")
        assert a.from_heatpump(0) == 'Unknown_0'
        assert a.from_heatpump(238) == 'Unknown_238'
        assert a.from_heatpump(None) is None

    def test_to_heatpump(self):
        """Test cases for to_heatpump function."""

        a = SelectionBase("selection")
        assert a.to_heatpump(None) is None
        assert a.to_heatpump("") is None
        assert a.to_heatpump("a") is None
        assert a.to_heatpump("Unknown_214") == 214
        assert a.to_heatpump("unknown_215") == 215
        assert a.to_heatpump("Unknown_-1") is None
        assert a.to_heatpump("Unknown_x") is None
        assert a.to_heatpump("Unknown") is None
        assert a.to_heatpump(0) == 0
        assert a.to_heatpump("1") == 1
        assert a.to_heatpump(2.3) == 2
        assert a.to_heatpump("3.1") is None


class SelectionBaseChild(SelectionBase):
    """Child class of SelectionBase containing codes to test it in the context of TestSelectionBaseChild."""

    codes = {
        0: "a",
        1: "B",
        2: "c_d",
    }


class TestSelectionBaseChild:
    """Test suite for SelectionBase data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = SelectionBaseChild("selection_base_child")
        assert a.name == "selection_base_child"
        assert a.codes
        assert len(a.codes) == 3
        assert a.unit is None

    def test_options(self):
        """Test cases for options property."""

        a = SelectionBaseChild("selection_base_child")
        assert len(a.options()) == 3
        assert a.options() == list(a.codes.values())

    def test_from_heatpump(self):
        """Test cases for from_heatpump function."""

        a = SelectionBaseChild("selection_base_child")
        assert a.from_heatpump(0) == "a"
        assert a.from_heatpump(1) == "B"
        assert a.from_heatpump(2) == "c_d"
        assert a.from_heatpump(3) == "Unknown_3"
        assert a.from_heatpump(None) is None

    def test_to_heatpump(self):
        """Test cases for to_heatpump function."""

        a = SelectionBaseChild("selection_base_child")
        assert a.to_heatpump(" a") == 0
        assert a.to_heatpump("b ") == 1
        assert a.to_heatpump("c-D ") == 2
        assert a.to_heatpump("d") is None
        assert a.to_heatpump(None) is None
        assert a.to_heatpump(2) == 2
        assert a.to_heatpump("3") == 3


class TestBitMaskBase:
    """Test suite for BitMaskBase data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = BitMaskBase("bitmask_base")
        assert a.name == "bitmask_base"
        assert not a.bit_values
        assert len(a.bit_values) == 0
        assert a.unit is None

    def test_bits(self):
        """Test cases for bits property."""

        a = BitMaskBase("bitmask_base")
        assert len(a.bits()) == 0
        assert a.bits() == list(a.bit_values.values())

    def test_from_heatpump(self):
        """Test cases for from_heatpump function."""

        a = BitMaskBase("bitmask_base")
        assert a.from_heatpump(0) == a.value_zero
        assert a.from_heatpump(16) == "Unknown_4"
        assert a.from_heatpump(5) == "Unknown_0, Unknown_2"
        assert a.from_heatpump(None) is None

    def test_to_heatpump(self):
        """Test cases for to_heatpump function."""

        a = BitMaskBase("bitmask_base")
        assert a.to_heatpump(None) is None
        assert a.to_heatpump("") is None
        assert a.to_heatpump("a") is None
        assert a.to_heatpump(1) is None
        assert a.to_heatpump(None) is None
        assert a.to_heatpump("Unknown_3") == 8
        assert a.to_heatpump("Unknown_0, Unknown_2") == 5
        assert a.to_heatpump("Unknown_0, 2") is None


class BitMaskBaseChild(BitMaskBase):
    """Child class of BitMaskBase containing codes to test it in the context of TestBitMaskBaseChild."""

    bit_values = {
        0: "a",
        2: "b",
        4: "c",
    }
    value_zero = "empty"
    value_delim = "-"
    values_postfix = "-z"


class TestBitMaskBaseChild:
    """Test suite for BitMaskBase data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = BitMaskBaseChild("bitmask_base_child")
        assert a.name == "bitmask_base_child"
        assert a.bit_values
        assert len(a.bit_values) == 3

    def test_bits(self):
        """Test cases for bits property."""

        a = BitMaskBaseChild("bitmask_base_child")
        assert len(a.bits()) == 3
        assert a.bits() == list(a.bit_values.values())

    def test_from_heatpump(self):
        """Test cases for from_heatpump function."""

        a = BitMaskBaseChild("bitmask_base_child")
        assert a.from_heatpump(0) == "empty"
        assert a.from_heatpump(1) == "a-z"
        assert a.from_heatpump(2) == "Unknown_1-z"
        assert a.from_heatpump(3) == "a-Unknown_1-z"
        assert a.from_heatpump(4) == "b-z"
        assert a.from_heatpump(5) == "a-b-z"
        assert a.from_heatpump(None) is None

    def test_to_heatpump(self):
        """Test cases for to_heatpump function."""

        a = BitMaskBaseChild("bitmask_base_child")
        assert a.to_heatpump("empty") == 0
        assert a.to_heatpump("empty-z") == 0
        assert a.to_heatpump("a") == 1
        assert a.to_heatpump("b-z") == 4
        assert a.to_heatpump("a-c-z") == 17
        assert a.to_heatpump("Unknown_1-b-z") == 6
        assert a.to_heatpump(1) is None
        assert a.to_heatpump(None) is None


class ScalingBaseTest(ScalingBase):
    """Class to test ScalingBase. Required because of __init_subclass__."""
    pass


class TestScalingBase:
    """Test suite for ScalingBase data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = ScalingBaseTest("scaling_base")
        assert a.name == "scaling_base"
        assert a.scaling_factor == 1

    def test_from_heatpump(self):
        """Test cases for from_heatpump function."""

        a = ScalingBaseTest("scaling_base")
        assert a.from_heatpump(1) == 1
        assert a.from_heatpump(42) == 42
        assert a.from_heatpump(None) is None

    def test_to_heatpump(self):
        """Test cases for to_heatpump function."""

        a = ScalingBaseTest("scaling_base")
        assert a.to_heatpump(1) == 1
        assert a.to_heatpump(42) == 42
        assert a.to_heatpump(12.0) == 12
        assert a.to_heatpump(None) is None


class ScalingBaseChild(ScalingBase):
    """Child class of ScalingBase containing a scaling_factor to test it in the context of TestScalingBaseChild."""

    scaling_factor = 13


class TestScalingBaseChild:
    """Test suite for ScalingBase data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = ScalingBaseChild("scaling_base_child")
        assert a.name == "scaling_base_child"
        assert a.scaling_factor == 13

    def test_from_heatpump(self):
        """Test cases for from_heatpump function."""

        a = ScalingBaseChild("scaling_base_child")
        assert a.from_heatpump(0) == 0
        assert a.from_heatpump(1) == 13
        assert a.from_heatpump(2) == 26
        assert a.from_heatpump(-4) == -52
        assert a.from_heatpump(None) is None

    def test_to_heatpump(self):
        """Test cases for to_heatpump function."""

        a = ScalingBaseChild("scaling_base_child")
        assert a.to_heatpump(0) == 0
        assert a.to_heatpump(26) == 2
        assert a.to_heatpump(40) == 3
        assert a.to_heatpump(-100) == -8
        assert a.to_heatpump(None) is None


class ScalingBaseInt4Child(ScalingBase):
    """Child class of ScalingBase containing a scaling_factor to test it in the context of TestScalingBaseChild."""

    data_width = 4 # bits


class TestScalingBaseInt4Child:
    """Test suite for 16-bit ScalingBase data type."""

    def test_from_heatpump(self):
        """Test cases for from_heatpump function."""

        a = ScalingBaseInt4Child("scaling_base_int4_child")
        assert a.from_heatpump(None) is None
        assert a.from_heatpump(0) == 0
        assert a.from_heatpump(1) == 1
        assert a.from_heatpump(8) == -8
        assert a.from_heatpump(10) == -6
        assert a.from_heatpump(15) == -1
        assert a.from_heatpump(17) == 1

    def test_to_heatpump(self):
        """Test cases for to_heatpump function."""

        a = ScalingBaseInt4Child("scaling_base_int4_child")
        assert a.to_heatpump(None) is None
        assert a.to_heatpump(0) == 0
        assert a.to_heatpump(26) == 26
        assert a.to_heatpump(40) == 40
        assert a.to_heatpump(-100) == -100


class TestCelsius:
    """Test suite for Celsius data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Celsius("celsius")
        assert a.name == "celsius"
        assert a.datatype_class == "temperature"
        assert a.datatype_unit == "°C"
        assert a.unit == "°C"

    def test_from_heatpump(self):
        """Test cases for from_heatpump function."""

        assert Celsius.from_heatpump(None) is None

        assert Celsius.from_heatpump(10) == 1
        assert Celsius.from_heatpump(11) == 1.1

        assert Celsius.from_heatpump(-10) == -1
        assert Celsius.from_heatpump(-11) == -1.1

    def test_to_heatpump(self):
        """Test cases for to_heatpump function."""

        assert Celsius.to_heatpump(1) == 10
        assert Celsius.to_heatpump(1.1) == 11

        assert Celsius.to_heatpump(-1) == -10
        assert Celsius.to_heatpump(-1.1) == -11

        assert Celsius.to_heatpump(None) is None


class TestBool:
    """Test suite for Bool data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Bool("bool")
        assert a.name == "bool"
        assert a.datatype_class == "boolean"
        assert a.datatype_unit is None
        assert a.unit is None

    def test_from_heatpump(self):
        """Test cases for from_heatpump function."""

        assert Bool.from_heatpump(0) is False
        assert Bool.from_heatpump(1) is True
        assert Bool.from_heatpump(None) is None

    def test_to_heatpump(self):
        """Test cases for to_heatpump function."""

        class BoolExcept:
            def __bool__(self):
                return "x"

        assert Bool.to_heatpump(False) == 0
        assert Bool.to_heatpump(True) == 1
        assert Bool.to_heatpump(None) == 0
        assert Bool.to_heatpump("1") == 1
        assert Bool.to_heatpump("abc") == 1
        assert Bool.to_heatpump(BoolExcept()) is None


class TestFrequency:
    """Test suite for Frequency data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Frequency("frequency")
        assert a.name == "frequency"
        assert a.datatype_class == "frequency"
        assert a.datatype_unit == "Hz"
        assert a.unit == "Hz"


class TestSeconds:
    """Test suite for Seconds data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Seconds("seconds")
        assert a.name == "seconds"
        assert a.datatype_class == "timespan"
        assert a.datatype_unit == "s"
        assert a.unit == "s"


class TestIPv4Address:
    """Test suite for IPv4Address data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = IPv4Address("ipv4_address")
        assert a.name == "ipv4_address"
        assert a.datatype_class == "ipv4_address"
        assert a.datatype_unit is None
        assert a.unit is None

    def test_from_heatpump(self):
        """Test cases for from_heatpump function."""

        assert IPv4Address.from_heatpump(0) == "0.0.0.0"
        assert IPv4Address.from_heatpump(16909060) == "1.2.3.4"
        assert IPv4Address.from_heatpump(-1062731775) == "192.168.0.1"
        assert IPv4Address.from_heatpump(-256) == "255.255.255.0"
        assert IPv4Address.from_heatpump(-1) == "255.255.255.255"
        assert IPv4Address.from_heatpump(None) is None

    def test_to_heatpump(self):
        """Test cases for to_heatpump function."""

        assert IPv4Address.to_heatpump("0.0.0.0") == 0
        assert IPv4Address.to_heatpump("1.2.3.4") == 16909060
        assert IPv4Address.to_heatpump("192.168.0.1") == -1062731775
        assert IPv4Address.to_heatpump("255.255.255.0") == -256
        assert IPv4Address.to_heatpump("255.255.255.255") == -1
        assert IPv4Address.to_heatpump("bad") is None
        assert IPv4Address.to_heatpump("999.999.999.999") is None
        assert IPv4Address.to_heatpump(1) is None
        assert IPv4Address.to_heatpump(None) is None


class TestTimestamp:
    """Test suite for Timestamp data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Timestamp("timestamp")
        assert a.name == "timestamp"
        assert a.datatype_class == "timestamp"
        assert a.datatype_unit is None
        assert a.unit is None

    def test_from_heatpump(self):
        """Test cases for from_heatpump function."""

        a = Timestamp("timestamp")
        assert a.from_heatpump(None) is None

        assert a.from_heatpump(-1) == datetime.datetime.fromtimestamp(0)
        assert a.from_heatpump(0) == datetime.datetime.fromtimestamp(0)
        assert a.from_heatpump(1) == datetime.datetime.fromtimestamp(1)
        # pylint: disable=fixme
        # TODO Consider to drop microseconds when dealing with this data type?
        b = datetime.datetime.now()
        assert a.from_heatpump(datetime.datetime.timestamp(b)) is None
        assert a.from_heatpump(None) is None

    def test_to_heatpump(self):
        """Test cases for to_heatpump function."""

        a = Timestamp("timestamp")
        assert a.to_heatpump(None) is None
        assert a.to_heatpump("a") is None
        assert a.to_heatpump(1) == 1
        assert a.to_heatpump(1.5) == 1.5
        assert a.to_heatpump(datetime.datetime.fromtimestamp(0)) == 0
        assert a.to_heatpump(datetime.datetime.fromtimestamp(1)) == 1
        # pylint: disable=fixme
        # TODO Consider to drop microseconds when dealing with this data type?
        b = datetime.datetime.now()
        assert a.to_heatpump(b) == datetime.datetime.timestamp(b)


class TestErrorcode:
    """Test suite for Errorcode data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Errorcode("errorcode")
        assert a.name == "errorcode"
        assert a.datatype_class == "errorcode"
        assert a.datatype_unit is None


class TestKelvin:
    """Test suite for Kelvin data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Kelvin("kelvin")
        assert a.name == "kelvin"
        assert a.datatype_class == "temperature"
        assert a.datatype_unit == "K"

    def test_from_heatpump(self):
        """Test cases for from_heatpump function."""

        assert Kelvin.from_heatpump(None) is None

        assert Kelvin.from_heatpump(10) == 1
        assert Kelvin.from_heatpump(11) == 1.1

    def test_to_heatpump(self):
        """Test cases for to_heatpump function."""

        assert Kelvin.to_heatpump(1) == 10
        assert Kelvin.to_heatpump(1.1) == 11
        assert Kelvin.to_heatpump(None) is None
        assert Kelvin.to_heatpump("0") == 0
        assert Kelvin.to_heatpump("b") is None


class TestPressure:
    """Test suite for Pressure data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Pressure("pressure")
        assert a.name == "pressure"
        assert a.datatype_class == "pressure"
        assert a.datatype_unit == "bar"

    def test_from_heatpump(self):
        """Test cases for from_heatpump function."""

        assert Pressure.from_heatpump(None) is None

        assert Pressure.from_heatpump(100) == 1
        assert Pressure.from_heatpump(101) == 1.01

    def test_to_heatpump(self):
        """Test cases for to_heatpump function."""

        assert Pressure.to_heatpump(1) == 100
        assert Pressure.to_heatpump(1.01) == 101
        assert Pressure.to_heatpump(None) is None
        assert Pressure.to_heatpump("1") == 100
        assert Pressure.to_heatpump("c") is None


class TestPercent:
    """Test suite for Percent data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Percent("percent")
        assert a.name == "percent"
        assert a.datatype_class == "percent"
        assert a.datatype_unit == "%"

    def test_percent_from_heatpump(self):
        """Test cases for from_heatpump function."""

        assert Percent.from_heatpump(None) is None

        assert Percent.from_heatpump(10) == 1
        assert Percent.from_heatpump(11) == 1.1

    def test_percent_to_heatpump(self):
        """Test cases for to_heatpump function."""

        assert Percent.to_heatpump(1) == 10
        assert Percent.to_heatpump(1.1) == 11

        assert Percent.to_heatpump(None) is None
        assert Percent.to_heatpump("2") == 20
        assert Percent.to_heatpump("d") is None


class TestPercent2:
    """Test suite for Percent2 data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Percent2("percent2")
        assert a.name == "percent2"
        assert a.datatype_class == "percent"
        assert a.datatype_unit == "%"

    def test_from_heatpump(self):
        """Test cases for from_heatpump function."""

        assert Percent2.from_heatpump(10) == 10
        assert Percent2.from_heatpump(11) == 11

    def test_to_heatpump(self):
        """Test cases for to_heatpump function."""

        assert Percent2.to_heatpump(10) == 10
        assert Percent2.to_heatpump(11) == 11

        assert Percent2.to_heatpump(None) is None
        assert Percent2.to_heatpump("3") is None
        assert Percent2.to_heatpump("e") is None


class TestSpeed:
    """Test suite for Speed data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Speed("speed")
        assert a.name == "speed"
        assert a.datatype_class == "speed"
        assert a.datatype_unit == "rpm"


class TestPower:
    """Test suite for Power data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Power("power")
        assert a.name == "power"
        assert a.datatype_class == "power"
        assert a.datatype_unit == "W"

class TestPowerKW:
    """Test suite for PowerKW data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = PowerKW("power_kW")
        assert a.name == "power_kW"
        assert a.datatype_class == "power"
        assert a.datatype_unit == "kW"

    def test_from_heatpump(self):
        """Test cases for from_heatpump function."""

        a = PowerKW("power_kW")
        assert a.from_heatpump(15) == 1.5
        assert a.from_heatpump(525) == 52.5
        assert a.from_heatpump(None) is None

    def test_to_heatpump(self):
        """Test cases for to_heatpump function."""

        a = PowerKW("power_kW")
        assert a.to_heatpump(1.5) == 15
        assert a.to_heatpump(5.6) == 56

        assert a.to_heatpump(None) is None
        assert a.to_heatpump("4") == 40
        assert a.to_heatpump("f") is None


class TestEnergy:
    """Test suite for Energy data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Energy("energy")
        assert a.name == "energy"
        assert a.datatype_class == "energy"
        assert a.datatype_unit == "kWh"

    def test_energy_from_heatpump(self):
        """Test cases for from_heatpump function."""

        assert Energy.from_heatpump(None) is None

        assert Energy.from_heatpump(10) == 1
        assert Energy.from_heatpump(11) == 1.1

    def test_energy_to_heatpump(self):
        """Test cases for to_heatpump function."""

        assert Energy.to_heatpump(1) == 10
        assert Energy.to_heatpump(1.1) == 11

        assert Energy.to_heatpump(None) is None
        assert Energy.to_heatpump("5") == 50
        assert Energy.to_heatpump("g") is None


class TestEnergy2:
    """Test suite for Energy data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Energy2("energy")
        assert a.name == "energy"
        assert a.datatype_class == "energy"
        assert a.datatype_unit == "kWh"

    def test_energy_from_heatpump(self):
        """Test cases for from_heatpump function."""

        assert Energy2.from_heatpump(None) is None

        assert Energy2.from_heatpump(10) == 0.1
        assert Energy2.from_heatpump(11) == 0.11

    def test_energy_to_heatpump(self):
        """Test cases for to_heatpump function."""

        assert Energy2.to_heatpump(1) == 100
        assert Energy2.to_heatpump(1.1) == 110

        assert Energy2.to_heatpump(None) is None
        assert Energy2.to_heatpump("5") == 500
        assert Energy2.to_heatpump("g") is None


class TestVoltage:
    """Test suite for Voltage data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Voltage("voltage")
        assert a.name == "voltage"
        assert a.datatype_class == "voltage"
        assert a.datatype_unit == "V"

    def test_voltage_from_heatpump(self):
        """Test cases for from_heatpump function."""

        assert Voltage.from_heatpump(None) is None

        assert Voltage.from_heatpump(10) == 1
        assert Voltage.from_heatpump(11) == 1.1

    def test_voltage_to_heatpump(self):
        """Test cases for to_heatpump function."""

        assert Voltage.to_heatpump(1) == 10
        assert Voltage.to_heatpump(1.1) == 11

        assert Voltage.to_heatpump(None) is None
        assert Voltage.to_heatpump("6") == 60
        assert Voltage.to_heatpump("h") is None


class TestVoltage2:
    """Test suite for Voltage2 data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Voltage2("voltage")
        assert a.name == "voltage"
        assert a.datatype_class == "voltage"
        assert a.datatype_unit == "V"

    def test_voltage_from_heatpump(self):
        """Test cases for from_heatpump function."""

        assert Voltage2.from_heatpump(None) is None

        assert Voltage2.from_heatpump(10) == 0.1
        assert Voltage2.from_heatpump(11) == 0.11

    def test_voltage_to_heatpump(self):
        """Test cases for to_heatpump function."""

        assert Voltage2.to_heatpump(1) == 100
        assert Voltage2.to_heatpump(1.1) == 110

        assert Voltage2.to_heatpump(None) is None
        assert Voltage2.to_heatpump("6") == 600
        assert Voltage2.to_heatpump("h") is None


class TestHours:
    """Test suite for Hours data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Hours("hours")
        assert a.name == "hours"
        assert a.datatype_class == "timespan"
        assert a.datatype_unit == "h"

    def test_hours_from_heatpump(self):
        """Test cases for from_heatpump function."""

        assert Hours.from_heatpump(None) is None

        assert Hours.from_heatpump(10) == 1
        assert Hours.from_heatpump(11) == 1.1

    def test_hours_to_heatpump(self):
        """Test cases for to_heatpump function."""

        assert Hours.to_heatpump(1) == 10
        assert Hours.to_heatpump(1.1) == 11

        assert Hours.to_heatpump(None) is None
        assert Hours.to_heatpump("7") == 70
        assert Hours.to_heatpump("i") is None


class TestHoursUInt32:
    """Test suite for HoursUInt32 data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = HoursUInt32("hours")
        assert a.name == "hours"
        assert a.datatype_class == "timespan"
        assert a.datatype_unit == "h"

    def test_hours_from_heatpump(self):
        """Test cases for from_heatpump function."""

        assert HoursUInt32.from_heatpump(None) is None

        assert HoursUInt32.from_heatpump(0) == 0
        assert HoursUInt32.from_heatpump(1234) == 1234
        # unsigned: values above the signed 32-bit range stay positive
        assert HoursUInt32.from_heatpump(0x80000000) == 0x80000000

    def test_hours_to_heatpump(self):
        """Test cases for to_heatpump function."""

        assert HoursUInt32.to_heatpump(1234) == 1234

        assert HoursUInt32.to_heatpump(None) is None
        assert HoursUInt32.to_heatpump("7") == 7
        assert HoursUInt32.to_heatpump("i") is None


class TestHours2:
    """Test suite for Hours2 data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Hours2("hours2")
        assert a.name == "hours2"
        assert a.datatype_class == "timespan"
        assert a.datatype_unit == "h"

    def test_hours2_from_heatpump(self):
        """Test cases for from_heatpump function."""

        assert Hours2.from_heatpump(None) is None

        assert Hours2.from_heatpump(2) == 2
        assert Hours2.from_heatpump(8) == 5

    def test_hours2_to_heatpump(self):
        """Test cases for to_heatpump function."""

        assert Hours2.to_heatpump(2) == 2
        assert Hours2.to_heatpump(5) == 8

        assert Hours2.to_heatpump(None) is None
        assert Hours2.to_heatpump("8") is None
        assert Hours2.to_heatpump("i") is None


class TestMinutes:
    """Test suite for Minutes data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Minutes("minutes")
        assert a.name == "minutes"
        assert a.datatype_class == "timespan"
        assert a.datatype_unit == "min"


class TestFlow:
    """Test suite for Flow data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Flow("flow")
        assert a.name == "flow"
        assert a.datatype_class == "flow"
        assert a.datatype_unit == "l/h"


class TestLevel:
    """Test suite for Level data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Level("level")
        assert a.name == "level"
        assert a.datatype_class == "level"
        assert a.datatype_unit is None


class TestCount:
    """Test suite for Count data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Count("count")
        assert a.name == "count"
        assert a.datatype_class == "count"
        assert a.datatype_unit is None


class TestVersion:
    """Test suite for Version data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Version("ver")
        assert a.name == "ver"
        assert a.datatype_class == "version"
        assert a.datatype_unit is None

    def test_from_heatpump(self):

        assert Version.from_heatpump([3, 1, 4]) == '\x03\x01\x04'
        assert Version.from_heatpump(None) is None
        assert Version.from_heatpump("a") is None

    def test_version_str(self):
        a = Version("ver")
        a.raw = [0x56, 0x33, 0x2e, 0x39, 0x32, 0x2e, 0x32]
        assert a.get_version_str() == '3.92.2'


class TestCharacter:
    """Test suite for Character data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Character("my_name")
        assert a.name == "my_name"
        assert a.datatype_class == "character"
        assert a.datatype_unit is None

    def test_from_heatpump(self):
        """Test cases for from_heatpump function."""

        assert Character.from_heatpump(0) == ""
        assert Character.from_heatpump(51) == "3"
        assert Character.from_heatpump(46) == "."
        assert Character.from_heatpump(56) == "8"
        assert Character.from_heatpump(48) == "0"

        assert Character.from_heatpump(None) is None


class TestMajorMinorVersion:
    """Test suite for MajorMinorVersion data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = MajorMinorVersion("numeric_version")
        assert a.name == "numeric_version"
        assert a.datatype_class == "version"
        assert a.datatype_unit is None

    def test_from_heatpump(self):
        """Test cases for from_heatpump function."""

        # Reported value from https://github.com/Bouni/python-luxtronik/issues/99
        assert MajorMinorVersion.from_heatpump(112) == "1.12"

        # Reported value when RBE is not installed
        assert MajorMinorVersion.from_heatpump(0) == "0"

        # Other values (not seen in the wild yet)
        assert MajorMinorVersion.from_heatpump(12) == "0.12"
        assert MajorMinorVersion.from_heatpump(-1) == "0"

        assert MajorMinorVersion.from_heatpump(None) is None

    def test_version_str(self):
        a = MajorMinorVersion("numeric_version")
        a.raw = 112
        assert a.get_version_str() == '1.12'

class TestFullVersion:
    """Test suite for FullVersion data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = FullVersion("full_version")
        assert a.name == "full_version"
        assert a.datatype_class == "version"
        assert a.datatype_unit is None

    def test_from_heatpump(self):
        """Test cases for from_heatpump function."""

        assert FullVersion.from_heatpump(None) is None
        assert FullVersion.from_heatpump(112) is None
        assert FullVersion.from_heatpump(0) is None
        assert FullVersion.from_heatpump([0, 12]) is None
        assert FullVersion.from_heatpump([0, 12, 3]) == "0.12.3"

    def test_version_str(self):
        a = FullVersion("full_version")
        a.raw = [0, 12, 3]
        assert a.get_version_str() == '0.12.3'

class TestIcon:
    """Test suite for Icon data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Icon("icon")
        assert a.name == "icon"
        assert a.datatype_class == "icon"
        assert a.datatype_unit is None


class TestHeatingMode:
    """Test suite for HeatingMode data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = HeatingMode("heating_mode")
        assert a.name == "heating_mode"
        assert a.datatype_class == "selection"
        assert a.datatype_unit is None
        assert len(a.codes) == 5

    def test_options(self):
        """Test cases for options property."""

        a = HeatingMode("heating_mode")
        assert len(a.options()) == 5
        assert a.options() == list(a.codes.values())


class TestCoolingMode:
    """Test suite for CoolingMode data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = CoolingMode("cooling_mode")
        assert a.name == "cooling_mode"
        assert a.datatype_class == "selection"
        assert a.datatype_unit is None
        assert len(a.codes) == 2

    def test_options(self):
        """Test cases for options property."""

        a = CoolingMode("cooling_mode")
        assert len(a.options()) == 2


class TestHotWaterMode:
    """Test suite for HotWaterMode data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = HotWaterMode("hot_water_mode")
        assert a.name == "hot_water_mode"
        assert a.datatype_class == "selection"
        assert a.datatype_unit is None
        assert len(a.codes) == 5

    def test_options(self):
        """Test cases for options property."""

        a = HotWaterMode("hot_water_mode")
        assert len(a.options()) == 5
        assert a.options() == list(a.codes.values())


class TestPoolMode:
    """Test suite for PoolMode data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = PoolMode("pool_mode")
        assert a.name == "pool_mode"
        assert a.datatype_class == "selection"
        assert a.datatype_unit is None
        assert len(a.codes) == 4

    def test_options(self):
        """Test cases for options property."""

        a = PoolMode("pool_mode")
        assert len(a.options()) == 4
        assert a.options() == list(a.codes.values())


class TestMixedCircuitMode:
    """Test suite for MixedCircuitMode data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = MixedCircuitMode("mixed_circuit_mode")
        assert a.name == "mixed_circuit_mode"
        assert a.datatype_class == "selection"
        assert a.datatype_unit is None
        assert len(a.codes) == 4

    def test_options(self):
        """Test cases for options property."""

        a = MixedCircuitMode("mixed_circuit_mode")
        assert len(a.options()) == 4
        assert a.options() == list(a.codes.values())


class TestSolarMode:
    """Test suite for SolarMode data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = SolarMode("solar_mode")
        assert a.name == "solar_mode"
        assert a.datatype_class == "selection"
        assert a.datatype_unit is None
        assert len(a.codes) == 5

    def test_options(self):
        """Test cases for options property."""

        a = SolarMode("solar_mode")
        assert len(a.options()) == 5
        assert a.options() == list(a.codes.values())


class TestVentilationMode:
    """Test suite for VentilationMode data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = VentilationMode("ventilation_mode")
        assert a.name == "ventilation_mode"
        assert a.datatype_class == "selection"
        assert a.datatype_unit is None
        assert len(a.codes) == 4

    def test_options(self):
        """Test cases for options property."""

        a = VentilationMode("ventilation_mode")
        assert len(a.options()) == 4
        assert a.options() == list(a.codes.values())


class TestHeatpumpCode:
    """Test suite for HeatpumpCode data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = HeatpumpCode("heatpump_code")
        assert a.name == "heatpump_code"
        assert a.datatype_class == "selection"
        assert a.datatype_unit is None
        assert len(a.codes) == 89

    def test_options(self):
        """Test cases for options property."""

        a = HeatpumpCode("heatpump_code")
        assert len(a.options()) == 89
        assert a.options() == list(a.codes.values())


class TestBivalenceLevel:
    """Test suite for BivalenceLevel data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = BivalenceLevel("bivalence_level")
        assert a.name == "bivalence_level"
        assert a.datatype_class == "selection"
        assert a.datatype_unit is None
        assert len(a.codes) == 3

    def test_options(self):
        """Test cases for options property."""

        a = BivalenceLevel("bivalence_level")
        assert len(a.options()) == 3
        assert a.options() == list(a.codes.values())


class TestOperationMode:
    """Test suite for OperationMode data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = OperationMode("operation_mode")
        assert a.name == "operation_mode"
        assert a.datatype_class == "selection"
        assert a.datatype_unit is None
        assert len(a.codes) == 8

    def test_options(self):
        """Test cases for options property."""

        a = OperationMode("operation_mode")
        assert len(a.options()) == 8
        assert a.options() == list(a.codes.values())


class TestSwitchoffFile:
    """Test suite for SwitchoffFile data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = SwitchoffFile("switchoff_file")
        assert a.name == "switchoff_file"
        assert a.datatype_class == "selection"
        assert a.datatype_unit is None
        assert len(a.codes) == 25

    def test_options(self):
        """Test cases for options property."""

        a = SwitchoffFile("switchoff_file")
        assert len(a.options()) == 25
        assert a.options() == list(a.codes.values())


class TestMainMenuStatusLine1:
    """Test suite for MainMenuStatusLine1 data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = MainMenuStatusLine1("main_menu_status_line1")
        assert a.name == "main_menu_status_line1"
        assert a.datatype_class == "selection"
        assert a.datatype_unit is None
        assert len(a.codes) == 8

    def test_options(self):
        """Test cases for options property."""

        a = MainMenuStatusLine1("main_menu_status_line1")
        assert len(a.options()) == 8
        assert a.options() == list(a.codes.values())


class TestMainMenuStatusLine2:
    """Test suite for MainMenuStatusLine2 data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = MainMenuStatusLine2("main_menu_status_line2")
        assert a.name == "main_menu_status_line2"
        assert a.datatype_class == "selection"
        assert a.datatype_unit is None
        assert len(a.codes) == 2

    def test_options(self):
        """Test cases for options property."""

        a = MainMenuStatusLine2("main_menu_status_line2")
        assert len(a.options()) == 2
        assert a.options() == list(a.codes.values())


class TestSecOperationMode:
    """Test suite for SecOperationMode data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = SecOperationMode("sec_operation_mode")
        assert a.name == "sec_operation_mode"
        assert a.datatype_class == "selection"
        assert a.datatype_unit is None
        assert len(a.codes) == 13

    def test_options(self):
        """Test cases for options property."""

        a = SecOperationMode("sec_operation_mode")
        assert len(a.options()) == 13
        assert a.options() == list(a.codes.values())


class TestAccessLevel:
    """Test suite for AccessLevel data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = AccessLevel("access_level")
        assert a.name == "access_level"
        assert a.datatype_class == "selection"
        assert a.datatype_unit is None
        assert len(a.codes) == 4

    def test_options(self):
        """Test cases for options property."""

        a = AccessLevel("access_level")
        assert len(a.options()) == 4
        assert a.options() == list(a.codes.values())


class TestUnknown:
    """Test suite for Unknown data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = Unknown("unknown")
        assert a.name == "unknown"
        assert a.datatype_class is None
        assert a.datatype_unit is None


class TestTimerProgram:
    """Test suite for TimerProgram data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = TimerProgram("timer_program")
        assert a.name == "timer_program"
        assert a.datatype_class == "selection"
        assert a.datatype_unit is None
        assert len(a.codes) == 3

    def test_options(self):
        """Test cases for options property."""

        a = TimerProgram("timer_program")
        assert len(a.options()) == 3
        assert a.options() == list(a.codes.values())


class TestTimeOfDay:
    """Test suite for TimeOfDay data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = TimeOfDay("timeofday")
        assert a.name == "timeofday"
        assert a.datatype_class == "timeofday"
        assert a.datatype_unit is None

    def test_timeofday_conversion(self):
        """Test cases for from_heatpump function."""

        assert TimeOfDay.from_heatpump(None) is None
        assert TimeOfDay.to_heatpump(None) is None
        assert TimeOfDay.to_heatpump(1) is None

        check_pair(TimeOfDay, 7 * 3600 + 30 * 60, "7:30")
        check_pair(TimeOfDay, 7 * 3600 + 30 * 60 + 50, "7:30:50")
        check_pair(TimeOfDay, 19 * 3600 + 30 * 60 + 50, "19:30:50")

        for val in [12495, 34099, 82148]:
            check_round_trip(TimeOfDay, val)


class TestTimeOfDay2:
    """Test suite for TimeOfDay2 data type."""

    def test_init(self):
        """Test cases for initialization."""

        a = TimeOfDay2("timeofday2")
        assert a.name == "timeofday2"
        assert a.datatype_class == "timeofday2"
        assert a.datatype_unit is None

    def test_timeofday_conversion(self):
        """Test cases for from_heatpump function."""

        assert TimeOfDay2.from_heatpump(None) is None
        assert TimeOfDay2.to_heatpump(None) is None
        assert TimeOfDay2.to_heatpump(1) is None

        check_pair(TimeOfDay2, ((19 * 60) << 16) + 7 * 60 + 30, "7:30-19:00")
        check_pair(TimeOfDay2, ((19 * 60 + 30) << 16) + 5 * 60 + 23, "5:23-19:30")

        for val in [0x02520143, 0x04160318, 0x05120445]:
            check_round_trip(TimeOfDay2, val)
