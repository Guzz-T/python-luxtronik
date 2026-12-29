import pytest
from unittest.mock import patch
from threading import RLock

from luxtronik.exceptions import LuxConnectionError, LuxDataTransferError
from luxtronik.shi.common import (
    LuxtronikSmartHomeReadTelegram,
    LuxtronikSmartHomeReadHoldingsTelegram,
    LuxtronikSmartHomeReadInputsTelegram,
    LuxtronikSmartHomeWriteTelegram,
    LuxtronikSmartHomeWriteHoldingsTelegram,
)
from luxtronik.shi.modbus import LuxtronikModbusInterface
from tests.fake import FakeModbusClient, FakeModbusException


@patch("luxtronik.shi.modbus.LUXTRONIK_WAIT_TIME_AFTER_HOLDING_WRITE", 0)
class TestModbusInterface:
    host = "local_host"
    port = 9876

    @classmethod
    def setup_class(cls):
        cls.modbus_interface = LuxtronikModbusInterface(cls.host, cls.port)
        cls.modbus_interface._client = FakeModbusClient(cls.host, cls.port)
        assert isinstance(cls.modbus_interface._client, FakeModbusClient)

    def test_lock_property(self):
        assert isinstance(self.modbus_interface.lock, type(RLock()))

    def test_info_property(self):
        assert self.modbus_interface.info.short_desc == f"MOD/{self.host}"

    def test_connect(self):
        FakeModbusClient.can_connect = True
        FakeModbusClient.can_disconnect = True

        # first connect()
        assert self.modbus_interface._connect() is None
        assert self.modbus_interface._client._connected

        # second connect()
        assert self.modbus_interface._connect() is None
        assert self.modbus_interface._client._connected

        # first disconnect()
        assert self.modbus_interface._disconnect() is None
        assert self.modbus_interface._client._connected

        # second disconnect()
        assert self.modbus_interface._disconnect() is None
        assert not self.modbus_interface._client._connected

        FakeModbusClient.can_connect = False

        # faulty connect()
        with pytest.raises(LuxConnectionError):
            self.modbus_interface._connect()
        assert not self.modbus_interface._client._connected

        # disconnect() after faulty connect()
        assert self.modbus_interface._disconnect() is None
        assert not self.modbus_interface._client._connected

        FakeModbusClient.can_connect = True

        FakeModbusClient.can_disconnect = False

        # normal connect()
        assert self.modbus_interface._connect() is None
        assert self.modbus_interface._client._connected

        # faulty disconnect()
        with pytest.raises(LuxConnectionError):
            self.modbus_interface._disconnect()
        assert self.modbus_interface._client._connected

        FakeModbusClient.can_disconnect = True

        # normal disconnect(), reset internal states
        assert self.modbus_interface._disconnect() is None
        assert not self.modbus_interface._client._connected

        FakeModbusClient.can_connect = True
        FakeModbusClient.can_disconnect = True

    def test_no_connection(self):
        FakeModbusClient.can_connect = False

        # Cannot connect to read holdings
        data = LuxtronikSmartHomeReadHoldingsTelegram(0, 1)
        with pytest.raises(LuxConnectionError):
            self.modbus_interface.send(data)

        # Cannot connect to write holdings
        data = LuxtronikSmartHomeWriteHoldingsTelegram(0, [1])
        with pytest.raises(LuxConnectionError):
            self.modbus_interface.send(data)

        # Cannot connect to read inputs
        data = LuxtronikSmartHomeReadInputsTelegram(0, 1)
        with pytest.raises(LuxConnectionError):
            self.modbus_interface.send(data)

        FakeModbusClient.can_connect = True

    def test_send_reports_disconnect_failure(self):
        FakeModbusClient.can_connect = True
        FakeModbusClient.can_disconnect = False
        telegram = LuxtronikSmartHomeReadHoldingsTelegram(0, 1)

        with pytest.raises(LuxConnectionError):
            self.modbus_interface.send(telegram)
        assert self.modbus_interface._client._connected

        FakeModbusClient.can_disconnect = True
        self.modbus_interface._disconnect()

    def test_negative_register_count_is_rejected(self):
        telegram = LuxtronikSmartHomeReadHoldingsTelegram(0, -1)

        with pytest.raises(ValueError):
            self.modbus_interface.send(telegram)
        assert not self.modbus_interface._client._connected

    def test_lock(self):
        # Acquire lock multiple-times, afterwards release all
        assert self.modbus_interface.lock.acquire(blocking=False)
        assert self.modbus_interface.lock.acquire(blocking=False)
        assert self.modbus_interface.lock.acquire(blocking=False)
        self.modbus_interface.lock.release()
        self.modbus_interface.lock.release()
        self.modbus_interface.lock.release()

    def test_data_type(self):

        # str
        with pytest.raises(ValueError):
            self.modbus_interface.send('data')

        # int
        with pytest.raises(ValueError):
            self.modbus_interface.send(0)

        # list
        with pytest.raises(ValueError):
            self.modbus_interface.send([2, 1])

        # Read-telegram base class
        t = LuxtronikSmartHomeReadTelegram(1, 1)
        with pytest.raises(ValueError):
            self.modbus_interface.send(t)

        # Read-holdings-telegram class
        t = LuxtronikSmartHomeReadHoldingsTelegram(1, 1)
        assert self.modbus_interface.send(t) is None

        # Write-telegram base class
        t = LuxtronikSmartHomeWriteTelegram(1, [1])
        with pytest.raises(ValueError):
            self.modbus_interface.send(t)

        # Write-holdings-telegram class
        t = LuxtronikSmartHomeWriteHoldingsTelegram(1, [1])
        assert self.modbus_interface.send(t) is None

    def test_no_holdings_read_data(self):
        data_list = [LuxtronikSmartHomeReadHoldingsTelegram(0, 0), LuxtronikSmartHomeReadHoldingsTelegram(0, 0)]

        # Read zero holdings
        # no exception when there is no data
        assert self.modbus_interface.send(data_list) is None
        assert data_list[0].data == []
        assert data_list[1].data == []


    def test_no_holdings_write_data(self):
        data_list = [LuxtronikSmartHomeWriteHoldingsTelegram(0, []), LuxtronikSmartHomeWriteHoldingsTelegram(0, [])]

        # Write zero holdings
        # no exception when there is no data
        assert self.modbus_interface.send(data_list) is None


    def test_no_inputs_read_data(self):
        data_list = [LuxtronikSmartHomeReadInputsTelegram(0, 0), LuxtronikSmartHomeReadInputsTelegram(0, 0)]

        # Read zero inputs
        # no exception when there is no data
        assert self.modbus_interface.send(data_list) is None
        assert data_list[0].data == []
        assert data_list[1].data == []


    @pytest.mark.parametrize(
        "addr, count, exc, data",
        [
            (1,    2, None,                [1, 2]),
            (5,    3, None,                [5, 6, 7]),
            (0,    0, None,                []),    # no error when there is no data
            (1000, 2, LuxDataTransferError, None), # client has read error
            (1001, 3, LuxDataTransferError, None), # client returns to less data
            (1002, 4, LuxDataTransferError, None), # client returns to much data
            (1003, 1, FakeModbusException,  None), # exception
        ]
    )
    def test_read_holdings(self, addr, count, exc, data):
        data_item = LuxtronikSmartHomeReadHoldingsTelegram(addr, count)

        # read holdings via send()
        if exc is None:
            assert self.modbus_interface.send(data_item) is None
            assert data_item.data == data
        else:
            with pytest.raises(exc):
                self.modbus_interface.send(data_item)

        # read holdings via read_holdings()
        if exc is None:
            data_arr = self.modbus_interface.read_holdings(addr, count)
            assert data_arr == data
        else:
            with pytest.raises(exc):
                self.modbus_interface.read_holdings(addr, count)


    @pytest.mark.parametrize(
        "addr, count, exc, data",
        [
            (1,    2,  None,                [1, 2]),
            (5,    3,  None,                [5, 6, 7]),
            (0,    0,  None,                []),   # no error when there is no data
            (1000, 2, LuxDataTransferError, None), # client has read error
            (1001, 3, LuxDataTransferError, None), # client returns to less data
            (1002, 4, LuxDataTransferError, None), # client returns to much data
            (1003, 1, FakeModbusException,  None), # exception
        ]
    )
    def test_read_inputs(self, addr, count, exc, data):
        data_item = LuxtronikSmartHomeReadInputsTelegram(addr, count)

        # read inputs via send()
        if exc is None:
            assert self.modbus_interface.send(data_item) is None
            assert data_item.data == data
        else:
            with pytest.raises(exc):
                self.modbus_interface.send(data_item)

        # read holdings via read_inputs()
        if exc is None:
            data_arr = self.modbus_interface.read_inputs(addr, count)
            assert data_arr == data
        else:
            with pytest.raises(exc):
                self.modbus_interface.read_inputs(addr, count)

    @pytest.mark.parametrize(
        "addr, data, exc",
        [
            (1,       [1, 2],  None),
            (5,    [5, 6, 7],  None),
            (0,           [],  None), # no error when there is no data
            (1000,    [8, 9], LuxDataTransferError), # Write error
            (1001,      [11], FakeModbusException),  # Exception
        ]
    )
    def test_write_holdings(self, addr, data, exc):
        data_item = LuxtronikSmartHomeWriteHoldingsTelegram(addr, data)

        # write holdings via send()
        if exc is None:
            assert self.modbus_interface.send(data_item) is None

        # write holdings via write_holdings()
        if exc is None:
            assert self.modbus_interface.write_holdings(addr, data) is None
        else:
            with pytest.raises(exc):
                self.modbus_interface.write_holdings(addr, data)

    def test_list(self):
        list = [
            LuxtronikSmartHomeReadHoldingsTelegram(3, 7),
            LuxtronikSmartHomeWriteHoldingsTelegram(4, [11, 21]),
            LuxtronikSmartHomeReadInputsTelegram(2, 3),
        ]

        # all valid
        assert self.modbus_interface.send(list) is None
        assert list[0].data == [3, 4, 5, 6, 7, 8, 9]
        assert list[1].data == [11, 21]
        assert list[2].data == [2, 3, 4]

        # item[2] requests no data
        list[0]._addr = 2
        list[0]._count = 2
        list[2]._count = 0
        assert self.modbus_interface.send(list) is None
        assert list[0].data == [2, 3]
        assert list[1].data == [11, 21]
        assert list[2].data == []
