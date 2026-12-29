"""Modbus TCP transport for Luxtronik smart home interface telegrams."""

import logging
import time
from pyModbusTCP.client import ModbusClient

from luxtronik.common import get_host_lock
from luxtronik.exceptions import LuxConnectionError, LuxDataTransferError
from luxtronik.interface import LuxtronikInterfaceInfo
from luxtronik.shi.constants import (
    LUXTRONIK_DEFAULT_MODBUS_PORT,
    LUXTRONIK_DEFAULT_MODBUS_TIMEOUT,
    LUXTRONIK_WAIT_TIME_AFTER_HOLDING_WRITE,
)
from luxtronik.shi.common import (
    LuxtronikSmartHomeReadHoldingsTelegram,
    LuxtronikSmartHomeReadInputsTelegram,
    LuxtronikSmartHomeWriteHoldingsTelegram,
)


LOGGER = logging.getLogger(__name__)

###############################################################################
# Modbus TCP interface
###############################################################################

class LuxtronikModbusTcpInterface:
    """
    Read and write Luxtronik smart home registers over Modbus TCP.

    This class is designed to offer a simple addr/count/data interface.
    There are functions to read or write individual register blocks,
    or multiple blocks in a row using a list of telegrams.
    The connection is established only for reading and writing purposes.
    This class was implemented with thread-safety in mind.
    """

    callback_map = {
        LuxtronikSmartHomeReadHoldingsTelegram: lambda self, addr, count: self._client.read_holding_registers(addr, count),
        LuxtronikSmartHomeReadInputsTelegram: lambda self, addr, count: self._client.read_input_registers(addr, count),
        LuxtronikSmartHomeWriteHoldingsTelegram: lambda self, addr, data: self._client.write_multiple_registers(addr, data),
    }

    is_write_map = {
        LuxtronikSmartHomeReadHoldingsTelegram:  False,
        LuxtronikSmartHomeReadInputsTelegram: False,
        LuxtronikSmartHomeWriteHoldingsTelegram: True,
    }

    def _init_instance(self, host, port):
        # Acquire a lock object for this host to ensure thread safety
        self._lock = get_host_lock(host)
        self._host = host
        self._port = port
        self._connection_counter = 0
        self._info = LuxtronikInterfaceInfo(
            'MOD',
            host,
            port
        )

    def __init__(
        self,
        host,
        port=LUXTRONIK_DEFAULT_MODBUS_PORT,
        timeout=LUXTRONIK_DEFAULT_MODBUS_TIMEOUT
    ):
        """
        Initialize the Modbus TCP interface for a Luxtronik host.

        Args:
            host (str): Hostname or IP address of the heat pump.
            port (int): TCP port for the Modbus connection
                  (default: LUXTRONIK_DEFAULT_MODBUS_PORT).
            timeout (float): Timeout in seconds for communication
                     (default: LUXTRONIK_DEFAULT_MODBUS_TIMEOUT).
        """
        self._init_instance(host, port)
        # Create the Modbus client (connection is not opened/closed automatically)
        self._client = ModbusClient(
            host=host,
            port=port,
            timeout=timeout,
            auto_open=False,
            auto_close=False,
        )

    @property
    def lock(self):
        """Return the shared lock associated with this heat pump host."""
        return self._lock

    @property
    def info(self):
        """Return metadata identifying this modbus interface."""
        return self._info


# Connection methods ##########################################################

    def _connect(self):
        """
        Create a modbus TCP connection. Can be called in a nested manner,
        but must always be used in conjunction with `_disconnect`.

        Raises:
            LuxConnectionError: If the connection fails to be established.

        Unknown exceptions raised by the Modbus client's `open()` method may propagate.
        """
        # Do nothing if client is already opened
        if self._client.is_open:
            self._connection_counter += 1
            return
        self._connection_counter = 0

        success = self._client.open()

        if not self._client.is_open or not success:
            self._client.close()
            raise LuxConnectionError(self._info.short_desc,
                f"Failed to connect: {self._client.last_error_as_txt}")

        self._connection_counter = 1
        LOGGER.info(self._info.get_debug(
            "Connected to the SHI of the Luxtronik heat pump."))

    def _disconnect(self):
        """
        Close the connection to the heat pump. Can be called in a nested manner,
        but must always be used in conjunction with `_connect`.

        Raises:
            LuxConnectionError: If the disconnection fails.

        Unknown exceptions raised by the Modbus client's `close()` method may propagate.
        """
        if self._connection_counter > 1:
            self._connection_counter -= 1
            return
        self._connection_counter = 0

        # Do nothing if already closed
        if not self._client.is_open:
            return

        success = self._client.close()

        if self._client.is_open or not success:
            raise LuxConnectionError(self._info.short_desc,
                f"Failed to disconnect: {self._client.last_error_as_txt}")

        LOGGER.info(self._info.get_debug(
            "Disconnected from the SHI of the Luxtronik heat pump"))


# Common read/write methods ###################################################

    def _read_register(self, read_reg_cb, telegram):
        """
        Read Modbus registers for a single telegram.

        This method reads the specified number of 16-bit registers (`count`)
        starting at the given Modbus address (`addr`). The address
        is used directly without applying additional offsets.

        The callback selects the register type and receives the telegram's
        address and count. Its result is stored in `telegram.data` only when it
        is a list containing exactly `count` values.

        Args:
            read_reg_cb (Callable):
                Callback that reads registers from the selected register type.
            telegram (LuxtronikSmartHomeReadTelegram):
                A single `LuxtronikSmartHomeReadTelegram`.

        Raises:
            LuxDataTransferError: If the received data is not valid.

        Unknown exceptions raised by the Modbus client method may propagate.
        """
        # Read len(telegram.data) × 16-bit registers from Modbus address telegram.addr
        # An erroneous read usually leads to data being None.
        data = read_reg_cb(self, telegram.addr, telegram.count)
        valid = data is not None \
            and isinstance(data, list) \
            and len(data) == telegram.count
        if not valid:
            raise LuxDataTransferError(self._info.short_desc,
                f"Modbus read failed: addr={telegram.addr}, "
                f"count={telegram.count}, {self._client.last_error_as_txt}"
            )
        telegram.data = data

    def _write_register(self, write_reg_cb, telegram):
        """
        Write Modbus registers for a single telegram.

        The values in `data` are written to 16-bit registers starting
        at the specified Modbus address (`addr`). The address
        is used directly without applying additional offsets.

        The callback receives the starting address and the telegram's data.
        Its result determines whether this method raise an exception or not.
        This method does not determine whether a failed write
        changed some registers.

        Args:
            write_reg_cb (Callable): Callback that performs the register write.
            telegram (LuxtronikSmartHomeWriteTelegram):
                A single `LuxtronikSmartHomeWriteTelegram`.

        Raises:
            LuxDataTransferError: If there is a write error.

        Unknown exceptions raised by the Modbus client method may propagate.
        """
        # Write len(telegram.data) × 16-bit registers at Modbus address telegram.addr
        valid = write_reg_cb(self, telegram.addr, telegram.data)
        if not valid:
            raise LuxDataTransferError(self._info.short_desc,
                f"Modbus write error: addr={telegram.addr}, "
                f"data={telegram.data}, {self._client.last_error_as_txt}"
            )

# Holding methods #############################################################

    def read_holdings(self, addr, count):
        """
        Read `count` holding 16-bit registers starting at the given Modbus
        address `addr`. The address is used directly without additional offsets.

        The read operation fails if any requested register does not exist.

        Args:
            addr (int): The starting Modbus register address to read from.
            count (int): The number of 16-bit registers to read.

        Returns:
            list[int]: Returns the read data as a list of integers.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        """
        telegram = LuxtronikSmartHomeReadHoldingsTelegram(addr, count)
        self.send(telegram)
        return telegram.data

    def write_holdings(self, addr, data):
        """
        Write all values in `data` to 16-bit holding registers starting at the
        given Modbus address `addr`. The address is used directly without
        additional offsets.

        If a non-existent register is written, all data up to this register is written.

        Args:
            addr (int): The starting Modbus register address to write to.
            data (list[int] | int): The values to write to consecutive registers.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        """
        if not isinstance(data, list):
            data = [data]
        telegram = LuxtronikSmartHomeWriteHoldingsTelegram(addr, data)
        self.send(telegram)


# Inputs methods ##############################################################

    def read_inputs(self, addr, count):
        """
        Read `count` input 16-bit registers starting at the given Modbus
        address `addr`. The address is used directly without additional offsets.

        The read operation fails if any requested register does not exist.

        Args:
            addr (int): The starting Modbus register address to read from.
            count (int): The number of 16-bit registers to read.

        Returns:
            list[int]: Returns the read data as a list of integers.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        """
        telegram = LuxtronikSmartHomeReadInputsTelegram(addr, count)
        self.send(telegram)
        return telegram.data


# List methods ################################################################

    def with_lock_and_connect(self, func, *args, **kwargs):
        """
        Connect to the controller and run an operation while holding the host lock.
        The modbus connection is closed when the outermost nested operation completes.

        Args:
            func: Operation to execute with the connected modbus connection.
            *args: Positional arguments passed to the operation.
            **kwargs: Keyword arguments passed to the operation.

        Returns:
            any: The operation result.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        """
        with self._lock:
            try:
                self._connect()
                return func(*args, **kwargs)
            finally:
                self._disconnect()

    def _get_telegram_func(self, telegram):
        """Determine the callback used for the given telegram."""
        reg_cb = self.callback_map.get(type(telegram), None)
        is_write = self.is_write_map.get(type(telegram), None)

        if reg_cb is None or is_write is None:
            raise ValueError(self._info.get_debug(
                f"Unsupported telegram type: {type(telegram).__name__}"))

        return reg_cb, is_write

    def _normalize_telegrams(self, telegrams):
            """Validate telegram input and return it as a list."""
            _telegrams = telegrams
            if not isinstance(_telegrams, list):
                _telegrams = [_telegrams]
            try:
                for telegram in _telegrams:
                    self._get_telegram_func(telegram)
            except ValueError as error:
                raise ValueError(self._info.short_desc,
                    f"Invalid argument '{telegrams}': expected a "
                    f"LuxtronikSmartHomeTelegram or a list of them."
                ) from error
            return _telegrams

    def _prepare_telegrams(self, telegrams):
        """Prepare telegram data and return the total register count."""
        total_count = 0
        for telegram in telegrams:
            # On read telegrams clear the data
            telegram.prepare()
            if telegram.count < 0:
                raise ValueError(self._info.short_desc,
                    "Invalid register count "
                    f"{telegram.count} for address {telegram.addr}."
                )
            if telegram.count > 0:
                total_count += telegram.count
            else:
                LOGGER.debug(self._info.get_debug(
                    "No data requested/provided: "
                    f"addr={telegram.addr}, count={telegram.count}"
                ))
        return total_count

    def _process_telegram(self, telegram, was_write):
        """Process one telegram and return if it was a write or not."""
        reg_cb, is_write = self._get_telegram_func(telegram)

        if not is_write and was_write:
            time.sleep(LUXTRONIK_WAIT_TIME_AFTER_HOLDING_WRITE)

        if is_write:
            self._write_register(reg_cb, telegram)
        else:
            self._read_register(reg_cb, telegram)
        return is_write

    def _process_telegrams(self, telegrams):
        """Process each non-empty telegram."""
        was_write = False
        for telegram in telegrams:
            if telegram.count <= 0:
                continue
            was_write = self._process_telegram(telegram, was_write)
        if was_write:
            # Allow the heat pump to process the changes
            time.sleep(LUXTRONIK_WAIT_TIME_AFTER_HOLDING_WRITE)

    def send(self, telegrams):
        """
        Read/write holdings/inputs registers for one or more telegrams.

        For each read telegram, the specified number of 16-bit registers (`count`)
        is read starting at the given Modbus address (`addr`).
        The retrieved data is stored in the telegram's `data` field.
        When a read operation is attempted and fails, the telegram's `data`
        field is None. A read telegram that is not attempted remains reset.
        The read operation fails if any requested register does not exist.

        For each write telegram, the values in `data` are written to 16-bit registers
        starting at the given Modbus address (`addr`).
        If a non-existent register is written, all data up to this register is written.

        The addresses are used directly without applying additional offsets.

        Args:
            telegrams (LuxtronikSmartHomeTelegram | list[LuxtronikSmartHomeTelegram]):
                A supported telegram instance or a list of supported telegrams.

        Nested functions can throw a LuxError or a ValueError.
        Unknown exceptions are also passed through.
        """
        _telegrams = self._normalize_telegrams(telegrams)
        total_count = self._prepare_telegrams(_telegrams)
        if total_count <= 0:
            # Skip operation without exception
            return
        self.with_lock_and_connect(self._process_telegrams, _telegrams)


# As long as there is no real Modbus implementation or connection,
# we can use a shorter name here
LuxtronikModbusInterface = LuxtronikModbusTcpInterface
