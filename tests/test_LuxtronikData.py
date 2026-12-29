"""Test suite for LuxtronikConfigData."""

import pytest

from luxtronik import (
    LuxtronikConfigData,
    LuxtronikAllData,
    Parameters,
    Calculations,
    Visibilities
)
from luxtronik.shi import (
    Inputs,
    Holdings
)


class TestLuxtronikConfigData:
    """Test suite for LuxtronikConfigData datatype."""

    def test_init(self):
        """Test cases for __init__."""

        a = LuxtronikConfigData()
        assert a.parameters.safe

        b = LuxtronikConfigData(safe=False)
        assert not b.parameters.safe

        para = Parameters()
        c = LuxtronikConfigData(para)
        assert c.parameters == para
        assert a.parameters != para

        calc = Calculations()
        visi = Visibilities()
        d = LuxtronikConfigData(calculations=calc, visibilities=visi)
        assert d.calculations == calc
        assert d.visibilities == visi
        assert c.calculations != calc
        assert c.visibilities != visi

    def test_get_firmware_version(self):
        """Test cases for get_firmware_version()."""

        a = LuxtronikConfigData()
        for i in range(81, 91):
            a.calculations.get(i).raw = 0
        assert a.get_firmware_version() == ""

        a.calculations.get(81).raw = ord("V")
        assert a.get_firmware_version() == "V"

        a.calculations.get(82).raw = ord("3")
        assert a.get_firmware_version() == "V3"

        a.calculations.get(83).raw = ord(".")
        assert a.get_firmware_version() == "V3."

        a.calculations.get(84).raw = ord("1")
        assert a.get_firmware_version() == "V3.1"

        # Test of downward compatibility with outdated entry name
        a.calculations.get("ID_WEB_SoftStand").raw = [ord("V"), ord("3"), ord("."), ord("1"), 0x00]
        assert a.calculations.get("ID_WEB_SoftStand").value == "V3.1"


    @pytest.mark.parametrize("vector, index, names", [
        ("para", 1106, ["ID_Einst_SilenceTimer_13"]),
        ("para", 1109, ["ID_Einst_SilenceTimer_16"]),
        ("calc", 232, ["Vapourisation_Temperature"]),
        ("calc", 241, ["HUP_PWM", "Circulation_Pump"]),
        ("visi", 182, ["ID_Visi_Heizung_Zeitschaltprogramm", "ID_Visi_Heizung_Zeitschlaltprogramm"]),
        ("visi", 326, ["Unknown_Visibility_326"]),
    ])
    def test_obsolete(self, vector, index, names):
        """Test data access with outdated names."""

        data = LuxtronikConfigData()

        if vector == "para":
            vector = data.parameters
        elif vector == "calc":
            vector = data.calculations
        elif vector == "visi":
            vector = data.visibilities

        field_i = vector.get(index)
        for idx, name in enumerate(names):
            try:
                # field should be found for index 0
                field_n = vector.get(name)
                assert idx == 0
                assert field_n == field_i
                assert field_n.name == names[0]
                assert field_n._names == tuple(names)
            except Exception:
                # KeyError should be thrown for all other indices
                assert idx > 0


class TestLuxtronikAllData:
    """Test suite for LuxtronikAllData datatype."""

    def test_init(self):
        """Test cases for __init__."""

        a = LuxtronikAllData()
        assert a.parameters.safe

        b = LuxtronikAllData(safe=False)
        assert not b.parameters.safe

        para = Parameters()
        hold = Holdings()
        c = LuxtronikAllData(para, holdings=hold)
        assert c.parameters == para
        assert c.holdings == hold
        assert a.parameters != para
        assert a.holdings != hold

        calc = Calculations()
        visi = Visibilities()
        inpu = Inputs()
        d = LuxtronikAllData(calculations=calc, visibilities=visi, inputs=inpu)
        assert d.calculations == calc
        assert d.visibilities == visi
        assert d.inputs == inpu
        assert c.calculations != calc
        assert c.visibilities != visi
        assert c.inputs != inpu

    def test_empty(self):
        data = LuxtronikAllData.empty((1, 2, 3, 4), safe=False)

        assert len(data.parameters) == 0
        assert len(data.calculations) == 0
        assert len(data.visibilities) == 0
        assert len(data.holdings) == 0
        assert len(data.inputs) == 0
        assert data.parameters.version == (1, 2, 3, 4)
        assert data.holdings.version == (1, 2, 3, 4)
        assert not data.parameters.safe
        assert not data.holdings.safe
        assert data.inputs.safe

    def test_get_firmware_version(self):
        data = LuxtronikAllData()

        assert data.get_firmware_version() == data.calculations.get_firmware_version()
