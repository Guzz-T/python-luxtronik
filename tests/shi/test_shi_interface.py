import pytest
from unittest.mock import patch

from luxtronik.constants import (
    LUXTRONIK_LATEST_VERSION,
    LUXTRONIK_16BIT_FUNCTION_NOT_AVAILABLE,
)
from luxtronik.collections import get_and_check_def, get_check_and_create_def_field_pair
from luxtronik.datatypes import Base, Unknown, FullVersion
from luxtronik.definitions import LuxtronikDefinition
from luxtronik.exceptions import LuxConnectionError, LuxDataTransferError
from luxtronik.fake import LuxtronikFake, LuxtronikFakeModbusInterface
from luxtronik.version import VER_IGNORE, VER_NONE

from luxtronik.shi.constants import LUXTRONIK_FIRST_VERSION_WITH_SHI

from luxtronik.shi.common import (
    LuxtronikSmartHomeReadHoldingsTelegram,
    LuxtronikSmartHomeReadInputsTelegram,
    LuxtronikSmartHomeWriteHoldingsTelegram,
)
from luxtronik.shi.contiguous import (
    ContiguousDataBlock,
    ContiguousDataBlockList,
)
from luxtronik.shi import (
    HOLDINGS_DEFINITIONS,
    Holdings,
    INPUTS_DEFINITIONS,
    Inputs,
    LuxtronikModbusInterface,
    LuxtronikSmartHomeData,
    LuxtronikSmartHomeInterface,
    create_shi_via_modbus,
)

IDX_BLK = 0 # index vor the block object
IDX_TLG = 1 # index for the telegram
IDX_RNW = 2 # index for the read-not-write-flag


class TestLuxtronikSmartHomeData:

    def test_init(self):
        data1 = LuxtronikSmartHomeData()
        assert data1.holdings is not None
        assert data1.holdings.version == VER_IGNORE
        assert data1.holdings.safe
        assert data1.inputs is not None
        assert data1.inputs.version == VER_IGNORE
        assert data1.inputs.safe

        data2 = LuxtronikSmartHomeData(data1.holdings)
        assert data2.holdings is data1.holdings
        assert data2.inputs is not data1.inputs

    def test_empty(self):
        data = LuxtronikSmartHomeData.empty((1, 2, 0, 0), False)
        assert data.holdings is not None
        assert not data.holdings.safe
        assert data.holdings.version == (1, 2, 0, 0)
        assert data.inputs is not None
        assert data.inputs.safe
        assert data.inputs.version == (1, 2, 0, 0)

    def test_get_firmware_version(self):
        a = LuxtronikSmartHomeData()

        first_version_field = a.inputs['version']
        first_version_field.raw = [0, 8, 15]
        assert a.get_firmware_version() == "V0.8.15"
        assert a.inputs.get_firmware_version() == "V0.8.15"

    def test_get_firmware_version_without_version_definition(self):
        assert Inputs(VER_NONE).get_firmware_version() == ""


class TestLuxtronikSmartHomeInterface:

    fake = LuxtronikFake.patch_global(pytest, "class")

    def test_init(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)

        assert isinstance(shi._LuxtronikSmartHomeInterface__interface, LuxtronikFakeModbusInterface)
        assert shi._blocks_list == []
        assert shi.lock is shi._LuxtronikSmartHomeInterface__interface._lock
        assert shi.info.host == shi._LuxtronikSmartHomeInterface__interface._host
        assert shi.version == LUXTRONIK_FIRST_VERSION_WITH_SHI
        assert len(shi._filtered_holdings) > 0
        assert len(shi._filtered_inputs) > 0

    def test_collect_data_rejects_invalid_read_data(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)
        write_data = shi.create_data()

        assert shi.collect_data(write_data, object()) is None
        assert shi._blocks_list == []

    def test_prepare_field_for_unknown_operation(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)
        assert shi._prepare_field_for_collection(None, None, None, True, None)

    def test_log_unknown_telegram_count(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)
        telegram = type("UnknownTelegram", (), {"count": 1})()
        with patch("luxtronik.shi.interface.LOGGER.info") as log_info:
            shi._log_telegram_counts([telegram])

        assert any("Write 1 unknowns?" in call.args[0] for call in log_info.call_args_list)

    def test_get(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)

        assert shi.holdings is HOLDINGS_DEFINITIONS
        assert shi.holdings is shi.get_holdings(True)
        assert shi.holdings is not shi.get_holdings(False)
        assert shi.inputs is INPUTS_DEFINITIONS
        assert shi.inputs is shi.get_inputs(True)
        assert shi.inputs is not shi.get_inputs(False)

        # via index
        definition = get_and_check_def(2, HOLDINGS_DEFINITIONS)
        assert definition is HOLDINGS_DEFINITIONS[2]

        # via name
        definition, field = get_check_and_create_def_field_pair("hot_water_mode", HOLDINGS_DEFINITIONS)
        assert definition is HOLDINGS_DEFINITIONS[5]
        assert isinstance(field, Base)
        assert field.name == definition.name

        # via definition
        definition = get_and_check_def(HOLDINGS_DEFINITIONS[6], HOLDINGS_DEFINITIONS)
        assert definition is HOLDINGS_DEFINITIONS[6]

        # via field
        field_52 = Base("lock_cooling", False)
        definition, field = get_check_and_create_def_field_pair(field_52, HOLDINGS_DEFINITIONS)
        assert definition is HOLDINGS_DEFINITIONS[52]
        assert field is field_52
        assert field.name == definition.name

        # unsupported via index
        definition, field = get_check_and_create_def_field_pair(109, INPUTS_DEFINITIONS, LUXTRONIK_FIRST_VERSION_WITH_SHI)
        assert definition is None
        assert field is None

        definition = shi.inputs.get(109)
        assert definition is INPUTS_DEFINITIONS[109]

        # unsupported via name
        definition = get_and_check_def("mc1_heat_level", HOLDINGS_DEFINITIONS, LUXTRONIK_FIRST_VERSION_WITH_SHI)
        assert definition is None

        definition = shi.holdings.get("mc1_heat_level")
        assert definition is HOLDINGS_DEFINITIONS["mc1_heat_level"]

        # unsupported via definition
        definition, field = get_check_and_create_def_field_pair(HOLDINGS_DEFINITIONS[23], HOLDINGS_DEFINITIONS, LUXTRONIK_FIRST_VERSION_WITH_SHI)
        assert definition is None
        assert field is None

        # unsupported via field
        field_500 = Base("unknown_input_500", False)
        definition, field = get_check_and_create_def_field_pair(field_500, INPUTS_DEFINITIONS, LUXTRONIK_FIRST_VERSION_WITH_SHI)
        assert definition is None
        assert field is field_500 # At least the passed field is returned

    @pytest.mark.parametrize(
        "name, index",
        [
            ("UNKNOWNINPUT",       None),
            ("UNKNOWN_INPUT",      None),
            ("UNKNOWN_INPUT_4",       4),
            ("UNKNOWN_INPUT_4_5",  None),
            ("UNKNOWN_INPUT_four", None),
            ("unknown_input_8",       8),
            ("foo_bar_2",             2),
        ]
    )
    def test_index_from_name(self, name, index):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)

        idx = shi._get_index_from_name(name)
        assert idx == index

    def test_try_create(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)

        # get unsupported via name
        definition = shi._try_create_definition("heating_level", HOLDINGS_DEFINITIONS)
        assert definition is HOLDINGS_DEFINITIONS["heating_level"]

        # get unsupported via definition
        definition = shi._try_create_definition(HOLDINGS_DEFINITIONS[8], HOLDINGS_DEFINITIONS)
        assert definition is HOLDINGS_DEFINITIONS[8]

        # create by name
        definition = shi._try_create_definition("unKnOWn_foo_4", HOLDINGS_DEFINITIONS)
        assert definition not in HOLDINGS_DEFINITIONS
        assert definition.name == "unknown_holding_4"
        assert definition.index == 4
        assert definition.count == 1
        assert not definition.writeable
        assert definition.field_type is Unknown

        # fail by name
        definition = shi._try_create_definition("unKnOWn_foo4", HOLDINGS_DEFINITIONS)
        assert definition is None

        definition = shi._try_create_definition("nKnOWn_foo_4", HOLDINGS_DEFINITIONS)
        assert definition is None

        # create by index
        definition = shi._try_create_definition(9, HOLDINGS_DEFINITIONS)
        assert definition not in HOLDINGS_DEFINITIONS
        assert definition.name == "unknown_holding_9"
        assert definition.index == 9
        assert definition.count == 1
        assert not definition.writeable
        assert definition.field_type is Unknown

        # fail by else
        definition = shi._try_create_definition(Base, HOLDINGS_DEFINITIONS)
        assert definition is None

        # create by index as name
        definition = shi._try_create_definition("14", HOLDINGS_DEFINITIONS)
        assert definition not in HOLDINGS_DEFINITIONS
        assert definition.name == "unknown_holding_14"
        assert definition.index == 14
        assert definition.count == 1
        assert not definition.writeable
        assert definition.field_type is Unknown

    def test_create_telegram(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)

        block = ContiguousDataBlock()
        field_1 = HOLDINGS_DEFINITIONS[10].create_field()
        block.add(HOLDINGS_DEFINITIONS[10], field_1)
        field_2 = HOLDINGS_DEFINITIONS[11].create_field()
        block.add(HOLDINGS_DEFINITIONS[11], field_2)
        addr = HOLDINGS_DEFINITIONS[10].addr
        count = HOLDINGS_DEFINITIONS[10].count + HOLDINGS_DEFINITIONS[11].count

        # read holdings
        telegram = shi._create_read_telegram(block, LuxtronikSmartHomeReadHoldingsTelegram)
        assert type(telegram) is LuxtronikSmartHomeReadHoldingsTelegram
        assert telegram.addr == addr
        assert telegram.count == count
        assert telegram.data == []

        telegram = shi._create_telegram(block, "holding", True)
        assert type(telegram) is LuxtronikSmartHomeReadHoldingsTelegram
        assert telegram.addr == addr
        assert telegram.count == count
        assert telegram.data == []

        # read inputs
        telegram = shi._create_read_telegram(block, LuxtronikSmartHomeReadInputsTelegram)
        assert type(telegram) is LuxtronikSmartHomeReadInputsTelegram
        assert telegram.addr == addr
        assert telegram.count == count
        assert telegram.data == []

        telegram = shi._create_telegram(block, "input", True)
        assert type(telegram) is LuxtronikSmartHomeReadInputsTelegram
        assert telegram.addr == addr
        assert telegram.count == count
        assert telegram.data == []

        # fail on create
        field_1.raw = 21
        telegram = shi._create_write_telegram(block, LuxtronikSmartHomeWriteHoldingsTelegram)
        assert telegram is None

        # write holdings
        field_2.raw = 5
        telegram = shi._create_write_telegram(block, LuxtronikSmartHomeWriteHoldingsTelegram)
        assert type(telegram) is LuxtronikSmartHomeWriteHoldingsTelegram
        assert telegram.addr == addr
        assert telegram.count == count
        assert telegram.data == [21, 5]

        telegram = shi._create_telegram(block, "holding", False)
        assert type(telegram) is LuxtronikSmartHomeWriteHoldingsTelegram
        assert telegram.addr == addr
        assert telegram.count == count
        assert telegram.data == [21, 5]

        # fail on create
        telegram = shi._create_telegram(block, "input", False)
        assert telegram is None

    def create_contiguous_block_list(self):
        block_list = []
        blocks = ContiguousDataBlockList("holding", True) # read holdings; 3 blocks

        # block 0.0; 2 fields / telegram_data 0
        block = ContiguousDataBlock()
        block.add(HOLDINGS_DEFINITIONS[10], HOLDINGS_DEFINITIONS[10].create_field())
        block.add(HOLDINGS_DEFINITIONS[11], HOLDINGS_DEFINITIONS[11].create_field())
        blocks.append(block)

        # block 0.1; 1 field / telegram_data 1
        blocks.append_single(HOLDINGS_DEFINITIONS[17], HOLDINGS_DEFINITIONS[17].create_field())

        # block 0.2; 1 field / telegram_data 2
        blocks.append_single(HOLDINGS_DEFINITIONS[10], HOLDINGS_DEFINITIONS[10].create_field())

        block_list.append(blocks)

        blocks = ContiguousDataBlockList("holding", False) # write holdings; 2 blocks

        # block 1.0; 1 field  / invalid data
        blocks.append_single(HOLDINGS_DEFINITIONS[12], HOLDINGS_DEFINITIONS[12].create_field())

        # block 1.1; 1 field / telegram_data 3
        field3 = HOLDINGS_DEFINITIONS[17].create_field()
        field3.raw = 17
        blocks.append_single(HOLDINGS_DEFINITIONS[17], field3)

        block_list.append(blocks)

        assert len(block_list) == 2
        assert len(block_list[0]) == 3
        assert len(block_list[0][0]) == 2
        assert len(block_list[0][1]) == 1
        assert len(block_list[0][2]) == 1
        assert len(block_list[1]) == 2
        assert len(block_list[1][0]) == 1
        assert len(block_list[1][1]) == 1

        return block_list

    def test_create_telegrams(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)

        block_list = self.create_contiguous_block_list()

        telegram_data = shi._create_telegrams(block_list)
        assert len(telegram_data) == 4

        # Note: telegram_data[block index][tuple index]
        # Note: telegram_data[block index][IDX_BLK][part index]

        # blocks
        assert len(telegram_data[0][IDX_BLK]) == 2
        assert telegram_data[0][IDX_BLK].first_index == 10
        assert telegram_data[0][IDX_BLK].overall_count == 2
        assert len(telegram_data[1][IDX_BLK]) == 1
        assert telegram_data[1][IDX_BLK].first_index == 17
        assert telegram_data[1][IDX_BLK].overall_count == 1
        assert len(telegram_data[2][IDX_BLK]) == 1
        assert telegram_data[2][IDX_BLK].first_index == 10
        assert telegram_data[2][IDX_BLK].overall_count == 1
        assert len(telegram_data[3][IDX_BLK]) == 1
        assert telegram_data[3][IDX_BLK].first_index == 17
        assert telegram_data[3][IDX_BLK].overall_count == 1
        # telegrams
        assert telegram_data[0][IDX_TLG].count == 2
        assert telegram_data[1][IDX_TLG].count == 1
        assert telegram_data[2][IDX_TLG].count == 1
        assert telegram_data[3][IDX_TLG].count == 1
        # read not write
        assert telegram_data[0][IDX_RNW]
        assert telegram_data[1][IDX_RNW]
        assert telegram_data[2][IDX_RNW]
        assert not telegram_data[3][IDX_RNW]

    def test_reset_write_pending_flags(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)

        block_list = self.create_contiguous_block_list()
        telegram_data = shi._create_telegrams(block_list)

        telegram_data[0][IDX_BLK][0].field.write_pending = True # read
        telegram_data[0][IDX_BLK][1].field.write_pending = True # read
        telegram_data[1][IDX_BLK][0].field.write_pending = True # read
        telegram_data[2][IDX_BLK][0].field.write_pending = True # read
        telegram_data[3][IDX_BLK][0].field.write_pending = True # write
        shi._reset_write_pending_flags(telegram_data)
        # [index data, index for blocks, index for part]
        assert telegram_data[0][IDX_BLK][0].field.write_pending is True # read fields are not modified
        assert telegram_data[0][IDX_BLK][1].field.write_pending is True # read fields are not modified
        assert telegram_data[1][IDX_BLK][0].field.write_pending is True # read fields are not modified
        assert telegram_data[2][IDX_BLK][0].field.write_pending is True # read fields are not modified
        assert telegram_data[3][IDX_BLK][0].field.write_pending is False

    def test_integrate_data_resets_write_pending_flags_on_read_telegrams(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)

        block_list = self.create_contiguous_block_list()
        telegram_data = shi._create_telegrams(block_list)

        telegram_data[0][IDX_TLG].data = [18, 4]
        telegram_data[0][IDX_BLK][0].field.write_pending = True # read
        telegram_data[0][IDX_BLK][1].field.write_pending = True # read
        telegram_data[1][IDX_TLG].data = [9]
        telegram_data[1][IDX_BLK][0].field.write_pending = True # read
        telegram_data[2][IDX_TLG].data = [27]
        telegram_data[2][IDX_BLK][0].field.write_pending = True # read
        telegram_data[3][IDX_BLK][0].field.write_pending = True # write
        shi._integrate_data(telegram_data)
        # [index data, index for blocks, index for part]
        assert telegram_data[0][IDX_BLK][0].field.write_pending is False
        assert telegram_data[0][IDX_BLK][1].field.write_pending is False
        assert telegram_data[1][IDX_BLK][0].field.write_pending is False
        assert telegram_data[2][IDX_BLK][0].field.write_pending is False
        assert telegram_data[3][IDX_BLK][0].field.write_pending is True # write fields are not modified

    def test_failed_integrate_data_do_not_resets_write_pending_flags(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)

        block_list = self.create_contiguous_block_list()
        telegram_data = shi._create_telegrams(block_list)

        telegram_data[0][IDX_BLK][0].field.write_pending = True # read
        telegram_data[0][IDX_BLK][1].field.write_pending = True # read
        telegram_data[1][IDX_BLK][0].field.write_pending = True # read
        telegram_data[2][IDX_BLK][0].field.write_pending = True # read
        telegram_data[3][IDX_BLK][0].field.write_pending = True # write
        shi._integrate_data(telegram_data)
        # [index data, index for blocks, index for part]
        assert telegram_data[0][IDX_BLK][0].field.write_pending is True
        assert telegram_data[0][IDX_BLK][1].field.write_pending is True
        assert telegram_data[1][IDX_BLK][0].field.write_pending is True
        assert telegram_data[2][IDX_BLK][0].field.write_pending is True
        assert telegram_data[3][IDX_BLK][0].field.write_pending is True

    def test_integrate_data(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)

        block_list = self.create_contiguous_block_list()
        telegram_data = shi._create_telegrams(block_list)

        # integrate
        telegram_data[0][IDX_TLG].data = [18, 4]
        telegram_data[1][IDX_TLG].data = [9]
        telegram_data[2][IDX_TLG].data = [27]
        valid = shi._integrate_data(telegram_data)
        assert valid
        # [index data, index for blocks, index for part]
        assert telegram_data[0][IDX_BLK][0].field.raw == 18
        assert telegram_data[0][IDX_BLK][1].field.raw == 4
        assert telegram_data[1][IDX_BLK][0].field.raw == 9
        assert telegram_data[2][IDX_BLK][0].field.raw == 27
        assert telegram_data[3][IDX_BLK][0].field.raw == 17 # no update

        # integrate not available / None -> no error
        telegram_data[0][IDX_TLG].data = [19, 5]
        telegram_data[1][IDX_TLG].data = [LUXTRONIK_16BIT_FUNCTION_NOT_AVAILABLE]
        telegram_data[2][IDX_TLG].data = [None]
        valid = shi._integrate_data(telegram_data)
        assert valid
        # [index data, index for blocks, index for part]
        assert telegram_data[0][IDX_BLK][0].field.raw == 19
        assert telegram_data[0][IDX_BLK][1].field.raw == 5
        assert telegram_data[1][IDX_BLK][0].field.raw == 9  # function not available -> no update
        assert telegram_data[2][IDX_BLK][0].field.raw == 27 # invalid data -> no update
        assert telegram_data[3][IDX_BLK][0].field.raw == 17 # no update

        # integrate too less -> error
        telegram_data[0][IDX_TLG].data = [18]
        telegram_data[1][IDX_TLG].data = [2]
        telegram_data[2][IDX_TLG].data = [None]
        valid = shi._integrate_data(telegram_data)
        assert not valid
        # [index data, index for blocks, index for part]
        assert telegram_data[0][IDX_BLK][0].field.raw == 19 # to less data -> no update
        assert telegram_data[0][IDX_BLK][1].field.raw == 5  # to less data -> no update
        assert telegram_data[1][IDX_BLK][0].field.raw == 2
        assert telegram_data[2][IDX_BLK][0].field.raw == 27 # invalid data -> no update
        assert telegram_data[3][IDX_BLK][0].field.raw == 17 # to less data -> no update

    def test_prepare(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)

        definition = HOLDINGS_DEFINITIONS[2]
        field = definition.create_field()
        field.raw = 2

        # supported valid read
        valid = shi._prepare_read_field(definition, field)
        assert valid
        assert field.raw == 2

        # supported valid write
        field.raw = 5
        field.write_pending = True
        valid = shi._prepare_write_field(definition, field, False, None)
        assert valid
        assert field.raw == 5

        # supported invalid write via safe
        field.raw = 6
        field.write_pending = True
        field.writeable = False
        valid = shi._prepare_write_field(definition, field, True, None)
        assert not valid
        assert field.raw == 6
        field.writeable = True

        # supported invalid write via write_pending
        field.raw = 7
        field.write_pending = False
        valid = shi._prepare_write_field(definition, field, False, None)
        assert not valid
        assert field.raw == 7
        assert field.write_pending is False

        # supported valid write with data
        field.raw = 8
        field.write_pending = False
        valid = shi._prepare_write_field(definition, field, False, 9)
        assert valid
        assert field.value == 9
        assert field.write_pending is True

        # supported invalid write via data
        field.raw = []
        field.write_pending = True
        valid = shi._prepare_write_field(definition, field, False, None)
        assert not valid
        assert field.raw == []
        assert field.write_pending is True

        # supported valid write with list
        field.raw = [10]
        field.write_pending = True
        valid = shi._prepare_write_field(definition, field, False, None)
        assert valid
        assert field.raw == [10]
        assert field.write_pending is True

        # insufficient data
        definition._count = 2
        field.raw = [10]
        field.write_pending = True
        valid = shi._prepare_write_field(definition, field, False, None)
        assert not valid
        assert field.raw == [10]
        assert field.write_pending is True
        definition._count = 1

        definition = HOLDINGS_DEFINITIONS[3]
        field = definition.create_field()
        field.raw = 1

        # not supported read
        valid = shi._prepare_read_field(definition, field)
        assert not valid
        assert field.raw == 1 # not supported -> no update

        # not supported write
        field.raw = 1
        valid = shi._prepare_write_field(definition, field, False, None)
        assert not valid
        assert field.raw == 1

    def test_collect_field(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)
        fake_heatpump = self.fake.get_clean("foo")
        blocks_list = []

        # could not collect via None
        field = shi._collect_field(blocks_list, None, HOLDINGS_DEFINITIONS, True, True, None)
        assert field is None
        assert len(blocks_list) == 0

        # could not collect via string
        field = shi._collect_field(blocks_list, 'foo', HOLDINGS_DEFINITIONS, True, True, None)
        assert field is None
        assert len(blocks_list) == 0

        # could not collect, not supported read
        field = shi._collect_field(blocks_list, 3, HOLDINGS_DEFINITIONS, True, True, None)
        assert field is None
        assert len(blocks_list) == 0

        # could not collect, safe
        field = shi._collect_field(blocks_list, 0, INPUTS_DEFINITIONS, False, True, None)
        assert field is None
        assert len(blocks_list) == 0

        # collected read
        field = shi._collect_field(blocks_list, 2, HOLDINGS_DEFINITIONS, True, True, None)
        assert field is not None
        assert field.name == "heating_offset"
        assert len(blocks_list) == 1
        # blocks
        assert blocks_list[0].type_name == "holding"
        assert blocks_list[0].read_not_write
        assert len(blocks_list[0]) == 1
        # block
        assert blocks_list[0][0].first_index == 2
        assert blocks_list[0][0].overall_count == 1
        assert len(blocks_list[0][0]) == 1
        # part
        assert blocks_list[0][0][0].definition.index == 2
        assert blocks_list[0][0][0].field is field

        # could not collect, not supported write
        field = shi._collect_field(blocks_list, 3, HOLDINGS_DEFINITIONS, False, True, None)
        assert field is None
        assert len(blocks_list) == 1

        # collected write
        field = shi._collect_field(blocks_list, 1, HOLDINGS_DEFINITIONS, False, True, 20)
        assert field is not None
        assert field.name == "heating_setpoint"
        assert field.value == 20
        assert len(blocks_list) == 2
        # blocks
        assert blocks_list[1].type_name == "holding"
        assert not blocks_list[1].read_not_write
        assert len(blocks_list[1]) == 1
        # block
        assert blocks_list[1][0].first_index == 1
        assert blocks_list[1][0].overall_count == 1
        assert len(blocks_list[1][0]) == 1
        # part
        assert blocks_list[1][0][0].definition.index == 1
        assert blocks_list[1][0][0].field is field

        valid = shi._send_and_integrate(blocks_list)
        assert valid
        assert len(fake_heatpump.fake_transmissions.modbus) == 2
        assert fake_heatpump.fake_transmissions.modbus[0].is_read_holdings
        assert fake_heatpump.fake_transmissions.modbus[0].addr == 10000 + 2
        assert fake_heatpump.fake_transmissions.modbus[0].count == 1
        assert fake_heatpump.fake_transmissions.modbus[1].is_write_holdings
        assert fake_heatpump.fake_transmissions.modbus[1].addr == 10000 + 1
        assert fake_heatpump.fake_transmissions.modbus[1].count == 1

    def test_collect_fields(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)
        fake_heatpump = self.fake.get_clean("foo")
        blocks_list = []

        # could not collect via None
        shi._collect_fields(blocks_list, None, HOLDINGS_DEFINITIONS, True)
        assert len(blocks_list) == 0

        data_vector = Holdings.empty(LUXTRONIK_FIRST_VERSION_WITH_SHI)
        data_vector.add(0)
        data_vector.add(2)
        data_vector.add(3) # not supported
        data_vector.add(4) # does not exist
        data_vector.add(5)
        data_vector.add(6)
        data_vector.add(7)
        data_vector.update_read_blocks()

        # collect read
        shi._collect_fields(blocks_list, data_vector, HOLDINGS_DEFINITIONS, True)
        assert len(blocks_list) == 1
        # blocks
        assert blocks_list[0].type_name == "holding"
        assert blocks_list[0].read_not_write
        assert len(blocks_list[0]) == 3
        # block
        assert blocks_list[0][0].first_index == 0
        assert blocks_list[0][0].overall_count == 1
        assert blocks_list[0][1].first_index == 2
        assert blocks_list[0][1].overall_count == 1
        assert blocks_list[0][2].first_index == 5
        assert blocks_list[0][2].overall_count == 3
        assert len(blocks_list[0][2]) == 3
        # part
        assert blocks_list[0][2][0].definition.index == 5
        assert blocks_list[0][2][1].definition.index == 6
        assert blocks_list[0][2][2].definition.index == 7

        data_vector[0].value = 'Setpoint'
        data_vector[1] = 20 # not added
        data_vector.set(5, 'Setpoint')
        data_vector[6] = 40

        # collect write
        shi._collect_fields(blocks_list, data_vector, HOLDINGS_DEFINITIONS, False)
        assert len(blocks_list) == 2
        # blocks
        assert blocks_list[1].type_name == "holding"
        assert not blocks_list[1].read_not_write
        assert len(blocks_list[1]) == 2
        # block
        assert blocks_list[1][0].first_index == 0
        assert blocks_list[1][0].overall_count == 1
        assert blocks_list[1][1].first_index == 5
        assert blocks_list[1][1].overall_count == 2
        assert len(blocks_list[1][1]) == 2
        # part
        assert blocks_list[1][1][0].field.value == 'Setpoint'
        assert blocks_list[1][1][1].field.value == 40

        valid = shi._send_and_integrate(blocks_list)
        assert valid is True
        assert len(fake_heatpump.fake_transmissions.modbus) == 5
        assert fake_heatpump.fake_transmissions.modbus[0].is_read_holdings
        assert fake_heatpump.fake_transmissions.modbus[0].addr == 10000 + 0
        assert fake_heatpump.fake_transmissions.modbus[0].count == 1
        assert fake_heatpump.fake_transmissions.modbus[1].is_read_holdings
        assert fake_heatpump.fake_transmissions.modbus[1].addr == 10000 + 2
        assert fake_heatpump.fake_transmissions.modbus[1].count == 1
        assert fake_heatpump.fake_transmissions.modbus[2].is_read_holdings
        assert fake_heatpump.fake_transmissions.modbus[2].addr == 10000 + 5
        assert fake_heatpump.fake_transmissions.modbus[2].count == 3
        assert fake_heatpump.fake_transmissions.modbus[3].is_write_holdings
        assert fake_heatpump.fake_transmissions.modbus[3].addr == 10000 + 0
        assert fake_heatpump.fake_transmissions.modbus[3].count == 1
        assert fake_heatpump.fake_transmissions.modbus[4].is_write_holdings
        assert fake_heatpump.fake_transmissions.modbus[4].addr == 10000 + 5
        assert fake_heatpump.fake_transmissions.modbus[4].count == 2

    def test_collect_fields_filters_unsupported_read_fields(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)
        data_vector = Holdings.empty(None) # allows unsupported fields
        supported_field = data_vector.add(2)
        data_vector.add(3) # not supported, shi.version does not match
        blocks_list = []

        shi._collect_fields(blocks_list, data_vector, HOLDINGS_DEFINITIONS, True)

        assert len(blocks_list) == 1
        assert len(blocks_list[0]) == 1
        assert len(blocks_list[0][0]) == 1
        assert blocks_list[0][0][0].field is supported_field

    def test_send_empty_operation_list(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)
        fake_heatpump = self.fake.get_clean("foo")
        assert shi.send()
        assert fake_heatpump.fake_transmissions.modbus == []

    def test_collect_field2(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)
        shi._blocks_list = []

        h2 = shi.holdings.get(2).create_field()
        h3 = shi.holdings.get(3).create_field()
        i105 = shi.inputs.get(105).create_field()
        i109 = shi.inputs.get(109).create_field()

        # collect supported
        h2.raw = 2
        field = shi.collect_holding_for_read(h2)
        assert len(shi._blocks_list) == 1
        assert shi._blocks_list[0].type_name == "holding"
        assert shi._blocks_list[0].read_not_write
        assert field == h2
        assert field.raw == 2

        h2.raw = 2
        h2.write_pending = True
        field = shi.collect_holding_for_write(h2)
        assert len(shi._blocks_list) == 2
        assert shi._blocks_list[1].type_name == "holding"
        assert not shi._blocks_list[1].read_not_write
        assert field == h2
        assert field.raw == 2
        assert field.write_pending

        h2.raw = 2
        h2.write_pending = True
        field = shi.collect_holding(h2)
        assert len(shi._blocks_list) == 4
        assert shi._blocks_list[2].type_name == "holding"
        assert not shi._blocks_list[2].read_not_write
        assert shi._blocks_list[3].type_name == "holding"
        assert shi._blocks_list[3].read_not_write
        assert field == h2
        assert field.raw == 2
        assert field.write_pending

        i105.raw = 105
        field = shi.collect_input(i105)
        assert len(shi._blocks_list) == 5
        assert shi._blocks_list[4].type_name == "input"
        assert shi._blocks_list[4].read_not_write
        assert field == i105
        assert field.raw == 105

        # not collect not supported
        h3.raw = 3
        field = shi.collect_holding_for_read(h3)
        assert len(shi._blocks_list) == 5
        assert field is None
        assert h3.raw == 3 # not supported -> no update

        h3.raw = 3
        h3.write_pending = True
        field = shi.collect_holding_for_write(h3)
        assert len(shi._blocks_list) == 5
        assert field is None
        assert h3.raw == 3
        assert h3.write_pending

        h3.raw = 3
        h3.write_pending = True
        field = shi.collect_holding(h3)
        assert len(shi._blocks_list) == 5
        assert field is None
        assert h3.raw == 3
        assert h3.write_pending

        i109.raw = 109
        field = shi.collect_input(i109)
        assert len(shi._blocks_list) == 5
        assert field is None
        assert i109.raw == 109 # not read -> no update

        # not collect not existing
        field = shi.collect_holding_for_read(4)
        assert len(shi._blocks_list) == 5
        assert field is None

        field = shi.collect_holding_for_write(4)
        assert len(shi._blocks_list) == 5
        assert field is None

        field = shi.collect_holding(4)
        assert len(shi._blocks_list) == 5
        assert field is None

        field = shi.collect_input(115)
        assert len(shi._blocks_list) == 5
        assert field is None

        shi.send()
        assert len(shi._blocks_list) == 0

    def test_collect_fields2(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)
        shi._blocks_list = []

        h = shi.create_holdings()
        shi.collect_holdings_for_read(h)
        assert len(shi._blocks_list) == 1
        assert shi._blocks_list[0].type_name == "holding"
        assert shi._blocks_list[0].read_not_write

        shi.collect_holdings_for_read(h[0])
        assert len(shi._blocks_list) == 1

        # nothing to write
        shi.collect_holdings_for_write(shi.create_holdings())
        assert len(shi._blocks_list) == 1

        shi.collect_holdings_for_write(h[0])
        assert len(shi._blocks_list) == 1

        h[0] = 'Setpoint'
        shi.collect_holdings(h)
        assert len(shi._blocks_list) == 3
        assert shi._blocks_list[1].type_name == "holding"
        assert not shi._blocks_list[1].read_not_write
        assert shi._blocks_list[2].type_name == "holding"
        assert shi._blocks_list[2].read_not_write

        shi.collect_holdings(h[0])
        assert len(shi._blocks_list) == 3

        i = shi.create_inputs()
        shi.collect_inputs(i)
        assert len(shi._blocks_list) == 4
        assert shi._blocks_list[3].type_name == "input"
        assert shi._blocks_list[3].read_not_write

        shi.collect_inputs(i[0])
        assert len(shi._blocks_list) == 4

        d = shi.create_data()
        shi.collect_data_for_read(d)
        assert len(shi._blocks_list) == 6
        assert shi._blocks_list[4].type_name == "holding"
        assert shi._blocks_list[4].read_not_write
        assert shi._blocks_list[5].type_name == "input"
        assert shi._blocks_list[5].read_not_write

        shi.collect_data_for_read(i)
        assert len(shi._blocks_list) == 6

        d.holdings[0] = 'Setpoint'
        shi.collect_data_for_write(d)
        assert len(shi._blocks_list) == 7
        assert shi._blocks_list[6].type_name == "holding"
        assert not shi._blocks_list[6].read_not_write

        shi.collect_data_for_write(h)
        assert len(shi._blocks_list) == 7

        shi.collect_data(d, d)
        assert len(shi._blocks_list) == 10
        assert shi._blocks_list[7].type_name == "holding"
        assert not shi._blocks_list[7].read_not_write
        assert shi._blocks_list[8].type_name == "holding"
        assert shi._blocks_list[8].read_not_write
        assert shi._blocks_list[9].type_name == "input"
        assert shi._blocks_list[9].read_not_write

        shi.collect_data(None, None)
        assert len(shi._blocks_list) == 10

        shi.send()
        assert len(shi._blocks_list) == 0

    def test_create_holding(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)

        # supported
        def_2 = shi.holdings.get(2)
        field_2 = shi.create_holding(2)
        assert isinstance(def_2, LuxtronikDefinition)
        assert isinstance(field_2, Base)
        assert def_2.name == field_2.name

        # not supported
        def_3 = shi.holdings.get(3)
        field_3 = shi.create_holding(3)
        assert isinstance(def_3, LuxtronikDefinition)
        assert field_3 is None

        # not existing
        def_4 = shi.holdings.get(4)
        field_4 = shi.create_holding(4)
        assert def_4 is None
        assert field_4 is None

        vector = shi.create_holdings(False)
        assert not vector.safe
        # supported
        field = vector[2]
        assert isinstance(field, Base)
        assert field_2.name == field.name
        # not supported
        field = vector[3]
        assert field is None

        vector = shi.create_holdings(True)
        assert vector.safe
        # not existing
        field = vector[4]
        assert field is None

        vector = shi.create_empty_holdings(False)
        assert not vector.safe
        assert len(vector) == 0
        # supported but not added
        field = vector[2]
        assert field is None

    def test_read_holding(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)
        fake_heatpump = self.fake.get_clean("foo")

        fake_heatpump.fake_errors.modbus.read_error = True

        # read field with error
        with pytest.raises(LuxDataTransferError):
            shi.read_holding(2)

        # read vector with error
        with pytest.raises(LuxDataTransferError):
            vector = shi.read_holdings()

        vector = shi.create_holdings()
        with pytest.raises(LuxDataTransferError):
            shi.read_holdings(vector)

        # read empty vector
        vector = shi.create_empty_holdings(False)
        r = shi.read_holdings(vector)
        assert r is vector
        assert not vector.safe
        assert vector[2] is None

        fake_heatpump.reset()
        fake_heatpump.fake_data.holdings.set_raw(2, 122)

        # read field
        field = shi.read_holding(2)
        assert field is not None
        assert field.raw == 122

        # read vector
        vector = shi.read_holdings()
        assert vector.safe
        assert vector[2].raw == 122

        # read empty vector
        vector = shi.create_empty_holdings(False)
        r = shi.read_holdings(vector)
        assert r is vector
        assert not vector.safe
        assert vector[2] is None

    def test_write_holding(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)
        fake_heatpump = self.fake.get_clean("foo")

        # prepare
        vector = shi.create_empty_holdings(True)
        field_2 = vector.add(2)
        assert len(vector) == 1

        fake_heatpump.fake_errors.modbus.write_error = True

        # write field with error
        with pytest.raises(LuxDataTransferError):
            shi.write_holding(2, 19)

        # write vector with error
        field_2.value = 20
        assert field_2.write_pending is True
        with pytest.raises(LuxDataTransferError):
            shi.write_holdings(vector)
        assert field_2.write_pending is False

        # write None
        success = shi.write_holdings(2)
        assert success is False

        # write and read vector with error
        field_2.value = 20
        assert field_2.write_pending is True
        with pytest.raises(LuxDataTransferError):
            shi.write_and_read_holdings(vector)
        assert isinstance(vector, Holdings)
        assert field_2.write_pending is False

        # write and read None
        v = shi.write_and_read_holdings(4, vector)
        assert v is vector
        assert isinstance(v, Holdings)

        fake_heatpump.reset()

        # write field
        success = shi.write_holding(2, 19)
        assert success is True

        # write vector
        field_2.value = 20
        assert field_2.write_pending is True
        success = shi.write_holdings(vector)
        assert success is True
        assert field_2.write_pending is False

        # write and read vector
        field_2.value = 20
        assert field_2.write_pending is True
        v = shi.write_and_read_holdings(vector)
        assert v is not vector
        assert isinstance(v, Holdings)
        assert field_2.write_pending is False

        # write none
        success = shi.write_holdings(None)
        assert success is False
        success = shi.write_holdings(7)
        assert success is False

        # write and read none
        v = shi.write_and_read_holdings(None, None)
        assert isinstance(v, Holdings)
        v = shi.write_and_read_holdings(18, None)
        assert isinstance(v, Holdings)

    def test_create_input(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)

        # supported
        def_105 = shi.inputs.get(105)
        field_105 = shi.create_input(105)
        assert isinstance(def_105, LuxtronikDefinition)
        assert isinstance(field_105, Base)
        assert def_105.name == field_105.name

        # not supported
        def_109 = shi.inputs.get(109)
        field_109 = shi.create_input(109)
        assert isinstance(def_109, LuxtronikDefinition)
        assert field_109 is None

        # not existing
        def_115 = shi.inputs.get(115)
        field_115 = shi.create_input(115)
        assert def_115 is None
        assert field_115 is None

        vector = shi.create_inputs()
        assert vector.safe
        # supported
        field = vector[105]
        assert isinstance(field, Base)
        assert field_105.name == field.name
        # not supported
        field = vector[109]
        assert field is None
        # not existing
        field = vector[115]
        assert field is None

        vector = shi.create_empty_holdings()
        assert vector.safe
        assert len(vector) == 0
        # supported but not added
        field = vector[105]
        assert field is None

    def test_read_input(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)
        fake_heatpump = self.fake.get_clean("foo")

        fake_heatpump.fake_errors.modbus.read_error = True

        # read field with error
        with pytest.raises(LuxDataTransferError):
            shi.read_input(105)

        # read vector with error
        with pytest.raises(LuxDataTransferError):
            shi.read_inputs()

        # read empty vector
        vector = shi.create_empty_inputs()
        r = shi.read_inputs(vector)
        assert r is vector
        assert vector.safe
        assert vector[105] is None

        fake_heatpump.reset()
        fake_heatpump.fake_data.inputs.set_raw(105, 644)

        # read field
        field = shi.read_input(105)
        assert field is not None
        assert field.raw == 644

        # read vector
        vector = shi.read_inputs()
        assert vector.safe
        assert vector[105].raw == 644

        # read empty vector
        vector = shi.create_empty_inputs()
        r = shi.read_inputs(vector)
        assert r is vector
        assert vector.safe
        assert vector[105] is None

    def test_create_data(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)

        data = shi.create_data(False)
        assert not data.holdings.safe
        # supported
        field = data.holdings[2]
        assert isinstance(field, Base)
        # not supported
        field = data.holdings[3]
        assert field is None

        data = shi.create_data(True)
        assert data.holdings.safe
        # not existing
        field = data.holdings[4]
        assert field is None

        data = shi.create_empty_data(False)
        assert not data.holdings.safe
        assert len(data.holdings) == 0
        assert len(data.inputs) == 0
        # supported but not added
        field = data.holdings[2]
        assert field is None

    def test_read_data(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)
        fake_heatpump = self.fake.get_clean("foo")

        fake_heatpump.fake_errors.modbus.read_error = True

        # read data with error
        with pytest.raises(LuxDataTransferError):
            shi.read_data()

        with pytest.raises(LuxDataTransferError):
            shi.read()

        # read empty data
        data = shi.create_empty_data(False)
        r = shi.read_data(data)
        assert r is data
        assert not data.holdings.safe
        assert data.holdings[2] is None

        fake_heatpump.reset()
        fake_heatpump.fake_data.holdings.set_raw(2, 78)

        # read data
        data = shi.read_data()
        assert isinstance(data, LuxtronikSmartHomeData)
        assert data.holdings.safe
        assert data.holdings[2].raw == 78

        data = shi.create_data()
        r = shi.read(data)
        assert r is data
        assert data.holdings.safe
        assert data.holdings[2].raw == 78

        # read empty data
        data = shi.create_empty_data(False)
        r = shi.read_data(data)
        assert r is data
        assert not data.holdings.safe
        assert data.holdings[2] is None

    def test_write_data(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)
        fake_heatpump = self.fake.get_clean("foo")

        # prepare
        data = shi.create_empty_data(True)
        field_2 = data.holdings.add(2)
        assert len(data.holdings) == 1

        fake_heatpump.fake_errors.modbus.write_error = True

        # write data with error
        field_2.value = 20
        with pytest.raises(LuxDataTransferError):
            shi.write_data(data)

        field_2.value = 20
        with pytest.raises(LuxDataTransferError):
            shi.write(data)

        # write None
        success = shi.write(None)
        assert success is False

        # write and read data with error
        field_2.value = 20
        with pytest.raises(LuxDataTransferError):
            shi.write_and_read_data(data, data)

        field_2.value = 20
        with pytest.raises(LuxDataTransferError):
            shi.write_and_read(data)
        assert isinstance(data, LuxtronikSmartHomeData)

        # write and read None
        d = shi.write_and_read(None, None)
        assert isinstance(d, LuxtronikSmartHomeData)

        fake_heatpump.reset()

        # write vector
        field_2.value = 20
        success = shi.write_data(data)
        assert success is True

        field_2.value = 20
        success = shi.write(data)
        assert success is True

        # write and read data
        field_2.value = 20
        d = shi.write_and_read_data(data, data)
        assert isinstance(d, LuxtronikSmartHomeData)
        assert d is data

        field_2.value = 20
        d = shi.write_and_read(data, data)
        assert isinstance(d, LuxtronikSmartHomeData)
        assert d is data

        write_data = shi.create_data()
        write_data.holdings[2].value = 20
        read_data = shi.create_data()
        d = shi.write_and_read(write_data, read_data)
        assert d is read_data
        assert read_data.inputs[0].raw is not None
        assert write_data.inputs[0].raw is None

        # write none
        success = shi.write_data(None)
        assert success is False

        success = shi.write(None)
        assert success is False

        # write and read none
        d = shi.write_and_read_data(None, None)
        assert isinstance(d, LuxtronikSmartHomeData)

        d = shi.write_and_read(None, None)
        assert isinstance(d, LuxtronikSmartHomeData)

    def test_raw(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)
        fake_heatpump = self.fake.get_clean("foo")

        fake_heatpump.fake_errors.modbus.read_error = True
        fake_heatpump.fake_errors.modbus.write_error = True

        with pytest.raises(LuxDataTransferError):
            shi.read_holding_raw(1, 3)

        with pytest.raises(LuxDataTransferError):
            shi.write_holding_raw(1, [7, 6, 3])

        with pytest.raises(LuxDataTransferError):
            shi.read_input_raw(2, 5)

        fake_heatpump.reset()
        fake_heatpump.fake_data.holdings.set_raw(1, [1, 2, 3, 4, 5, 6])
        fake_heatpump.fake_data.inputs.set_raw(1, [1, 2, 3, 4, 5, 6])

        data = shi.read_holding_raw(1, 3)
        assert data == [1, 2, 3]

        assert shi.write_holding_raw(1, [7, 6, 3]) is None

        data = shi.read_input_raw(2, 5)
        assert data == [2, 3, 4, 5, 6]

    def test_read_then_write(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)
        fake_heatpump = self.fake.get_clean("foo")

        fake_heatpump.fake_data.holdings.set_raw(2, 100)
        fake_heatpump.fake_data.inputs.set_raw(0, 200)

        field = shi.create_holding(2)

        field.value = 20
        shi.collect_holding_for_read(field)
        assert field.value == 20

        shi.collect_holding_for_write(field, 32)
        assert field.value == 32

        shi.read_input(0)
        assert len(fake_heatpump.fake_transmissions.modbus) == 3
        assert fake_heatpump.fake_transmissions.modbus[0].raw == [100]
        assert fake_heatpump.fake_transmissions.modbus[1].raw == [32 * 10]
        assert fake_heatpump.fake_data.holdings.get_user(2) == 32
        assert fake_heatpump.fake_transmissions.modbus[2].raw == [200]

        # The data to write is collected before the read is performed.
        # 1. Data is collected and converted into a telegram during read_input
        # 2. Data is read into the field
        # 3. Data from the telegram is written down to the fake_heatpump
        # -> field contains data from step 2.
        assert field.raw == 100

    def test_write_then_read(self):
        shi = create_shi_via_modbus("foo", version=LUXTRONIK_FIRST_VERSION_WITH_SHI)
        fake_heatpump = self.fake.get_clean("foo")

        fake_heatpump.fake_data.holdings.set_raw(2, 200)
        fake_heatpump.fake_data.inputs.set_raw(0, 100)

        field = shi.create_holding(2)

        shi.collect_holding_for_write(field, 32)
        assert field.value == 32

        shi.collect_holding_for_read(field)
        assert field.value == 32

        field.value = 42

        shi.read_input(0)
        assert len(fake_heatpump.fake_transmissions.modbus) == 3
        # The data to write is collected during read_input -> 42 is used
        assert fake_heatpump.fake_transmissions.modbus[0].raw == [42 * 10]
        # The written data is read back
        assert fake_heatpump.fake_transmissions.modbus[1].raw == [42 * 10]
        assert fake_heatpump.fake_transmissions.modbus[2].raw == [100]

        # The field contain the read back data
        assert field.value == 42

    def test_trial_and_error_mode(self):
        shi = create_shi_via_modbus("foo", version=None)
        fake_heatpump = self.fake.get_clean("foo")

        holdings = Holdings.empty(None)
        h0 = holdings.add(0) # 3.90.1
        h1 = holdings.add(1) # 3.90.1
        h2 = holdings.add(2) # 3.90.1
        h3 = holdings.add(3) # 3.92.0
        h4 = holdings.add(4) # not existing
        assert h4 is None

        # add vector for read
        shi.collect_holdings_for_read(holdings)
        assert len(shi._blocks_list) == 1
        assert len(shi._blocks_list[0]) == 4
        assert len(shi._blocks_list[0][0]) == 1
        assert shi._blocks_list[0][0][0].field == h0
        assert len(shi._blocks_list[0][1]) == 1
        assert shi._blocks_list[0][1][0].field == h1
        assert len(shi._blocks_list[0][2]) == 1
        assert shi._blocks_list[0][2][0].field == h2
        assert len(shi._blocks_list[0][3]) == 1
        assert shi._blocks_list[0][3][0].field == h3

        # add vector for write
        h1.raw = 10
        h1.write_pending = True
        h3.raw = 1
        h3.write_pending = True
        shi.collect_holdings_for_write(holdings)
        assert len(shi._blocks_list) == 2
        assert len(shi._blocks_list[1]) == 2
        assert len(shi._blocks_list[1][0]) == 1
        assert shi._blocks_list[1][0][0].field == h1
        assert len(shi._blocks_list[1][1]) == 1
        assert shi._blocks_list[1][1][0].field == h3

        # add not existing read (success)
        field = shi.collect_holding_for_read('unknown_foo_4')
        assert type(field) is Unknown
        assert len(shi._blocks_list) == 3
        assert len(shi._blocks_list[2]) == 1
        assert len(shi._blocks_list[2][0]) == 1
        assert shi._blocks_list[2][0][0].definition.name == 'unknown_holding_4'
        assert shi._blocks_list[2][0][0].definition.index == 4
        assert shi._blocks_list[2][0][0].definition.count == 1
        assert shi._blocks_list[2][0][0].field.name == 'unknown_holding_4'
        assert not shi._blocks_list[2][0][0].field.writeable

        # add not existing read (fail)
        field = shi.collect_holding_for_read('bar_foo_4')
        assert field is None
        assert len(shi._blocks_list) == 3

        # add not existing write (success)
        field = shi.collect_holding_for_write('unknown_bar_4', 16, False)
        assert type(field) is Unknown
        assert len(shi._blocks_list) == 4
        assert len(shi._blocks_list[3]) == 1
        assert len(shi._blocks_list[3][0]) == 1
        assert shi._blocks_list[3][0][0].field.name == 'unknown_holding_4'
        assert not shi._blocks_list[3][0][0].field.writeable

        # add not existing write (fail)
        field = shi.collect_holding_for_write('unknown_bar_4', 17, True)
        assert field is None
        assert len(shi._blocks_list) == 4

        fake_heatpump.fake_data.holdings.set_raw(0, [0, 1, 2, 3, None, 4, 5, 6])

        assert shi.send() is True
        offset = shi.holdings.offset
        assert len(fake_heatpump.fake_transmissions.modbus) == 8
        assert fake_heatpump.fake_transmissions.modbus[0].is_read_holdings
        assert fake_heatpump.fake_transmissions.modbus[0].addr == offset + 0
        assert fake_heatpump.fake_transmissions.modbus[0].count == 1
        assert fake_heatpump.fake_transmissions.modbus[1].is_read_holdings
        assert fake_heatpump.fake_transmissions.modbus[1].addr == offset + 1
        assert fake_heatpump.fake_transmissions.modbus[1].count == 1
        assert fake_heatpump.fake_transmissions.modbus[2].is_read_holdings
        assert fake_heatpump.fake_transmissions.modbus[2].addr == offset + 2
        assert fake_heatpump.fake_transmissions.modbus[2].count == 1
        assert fake_heatpump.fake_transmissions.modbus[3].is_read_holdings
        assert fake_heatpump.fake_transmissions.modbus[3].addr == offset + 3
        assert fake_heatpump.fake_transmissions.modbus[3].count == 1
        assert fake_heatpump.fake_transmissions.modbus[4].is_write_holdings
        assert fake_heatpump.fake_transmissions.modbus[4].addr == offset + 1
        assert fake_heatpump.fake_transmissions.modbus[4].count == 1
        assert fake_heatpump.fake_transmissions.modbus[4].raw == [10]
        assert fake_heatpump.fake_transmissions.modbus[5].is_write_holdings
        assert fake_heatpump.fake_transmissions.modbus[5].addr == offset + 3
        assert fake_heatpump.fake_transmissions.modbus[5].count == 1
        assert fake_heatpump.fake_transmissions.modbus[5].raw == [1]
        assert fake_heatpump.fake_transmissions.modbus[6].is_read_holdings
        assert fake_heatpump.fake_transmissions.modbus[6].addr == offset + 4
        assert fake_heatpump.fake_transmissions.modbus[6].count == 1
        assert fake_heatpump.fake_transmissions.modbus[7].is_write_holdings
        assert fake_heatpump.fake_transmissions.modbus[7].addr == offset + 4
        assert fake_heatpump.fake_transmissions.modbus[7].count == 1
        assert fake_heatpump.fake_transmissions.modbus[7].raw == [16]

    def test_collect_empty_fields_in_trial_and_error_mode(self):
        shi = create_shi_via_modbus("foo", version=None)

        holdings = Holdings.empty(None)
        inputs = Inputs.empty(None)
        blocks_list = []

        shi._collect_fields(blocks_list, holdings, HOLDINGS_DEFINITIONS, True)
        shi._collect_fields(blocks_list, holdings, HOLDINGS_DEFINITIONS, False)
        shi._collect_fields(blocks_list, inputs, INPUTS_DEFINITIONS, True)
        shi._collect_fields(blocks_list, inputs, INPUTS_DEFINITIONS, False)

        assert blocks_list == []


    def check_definitions(self, shi):
        definitions = shi.get_holdings(False)
        vector = shi.create_holdings()
        assert definitions._version == vector.version
        assert len(definitions) <= len(shi.holdings)
        for d in definitions:
            assert d.name in vector
            assert d in shi.holdings
        for f in vector.values():
            assert f.name in definitions
            assert f.name in shi.holdings

        definitions = shi.get_inputs(False)
        vector = shi.create_inputs()
        assert definitions._version == vector.version
        assert len(definitions) <= len(shi.inputs)
        for d in definitions:
            assert d.name in vector
            assert d in shi.inputs
        for f in vector.values():
            assert f.name in definitions
            assert f.name in shi.inputs

    def test_create_shi_via_modbus(self):
        fake_heatpump = self.fake.get_clean("host")

        shi = create_shi_via_modbus("host", version=None)
        assert shi.version is VER_IGNORE
        self.check_definitions(shi)

        shi = create_shi_via_modbus('host', version=1)
        assert shi.version is VER_IGNORE
        self.check_definitions(shi)

        shi = create_shi_via_modbus('host', version="1.2.3")
        assert shi.version == (1, 2, 3, 0)
        self.check_definitions(shi)

        shi = create_shi_via_modbus('host', version="latest")
        assert shi.version == LUXTRONIK_LATEST_VERSION
        self.check_definitions(shi)

        shi = create_shi_via_modbus('host', version=LUXTRONIK_FIRST_VERSION_WITH_SHI)
        assert shi.version == LUXTRONIK_FIRST_VERSION_WITH_SHI
        self.check_definitions(shi)

        fake_heatpump.fake_data.inputs.set_raw(400, [2, 89, 2])

        shi = create_shi_via_modbus('host')
        assert shi.version == (2, 89, 2, 0)
        self.check_definitions(shi)

        fake_heatpump.fake_errors.modbus.connection_error = True

        with pytest.raises(LuxConnectionError):
            create_shi_via_modbus('host')

        fake_heatpump.fake_errors.modbus.connection_error = False

        fake_heatpump.fake_errors.modbus.read_error = True

        shi = create_shi_via_modbus('host')
        assert shi.version is VER_IGNORE
        self.check_definitions(shi)

        fake_heatpump.fake_errors.modbus.read_error = False


class FakeReadInput:
    param = None

    def fake_read_input(self, definition):
        if FakeReadInput is None:
            return None
        else:
            field = FullVersion("ver")
            field.raw = FakeReadInput.param
            return field

@patch("luxtronik.LuxtronikSmartHomeInterface.read_input", FakeReadInput.fake_read_input)
class TestLuxtronikSmartHomeInterfaceVersion:

    def test_determine_version(self):
        modbus = LuxtronikModbusInterface("host")
        FakeReadInput.param = [18, 12, 3, 0]
        ver = LuxtronikSmartHomeInterface.determine_version(modbus)
        assert ver == (18, 12, 3, 0)

        FakeReadInput.param = None
        ver = LuxtronikSmartHomeInterface.determine_version(modbus)
        assert ver == VER_IGNORE

    def test_read_version(self):
        modbus = LuxtronikModbusInterface("host")
        shi = LuxtronikSmartHomeInterface(modbus, None)

        FakeReadInput.param = [7, 3, 3, 3]
        ver = shi.read_version()
        # FullVersion only transport Major.Minor.Patch
        assert ver == (7, 3, 3, 0)

        FakeReadInput.param = []
        ver = shi.read_version()
        assert ver == VER_IGNORE

    def test_version_detect(self):
        modbus = LuxtronikModbusInterface("host")
        FakeReadInput.param = [5, 3, 2, 1]
        shi = LuxtronikSmartHomeInterface(modbus, 'detect')
        ver = shi.version
        # FullVersion only transport Major.Minor.Patch
        assert ver == (5, 3, 2, 0)
