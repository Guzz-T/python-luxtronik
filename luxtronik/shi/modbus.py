"""Modbus TCP transport for Luxtronik smart home interface telegrams."""

import logging
import time
from pyModbusTCP.client import ModbusClient

from luxtronik.common import get_host_lock
from luxtronik.interface import LuxtronikInterfaceInfo
from luxtronik.shi.constants import (
    LUXTRONIK_DEFAULT_MODBUS_PORT,
    LUXTRONIK_DEFAULT_MODBUS_TIMEOUT,
    LUXTRONIK_WAIT_TIME_AFTER_HOLDING_WRITE,
)
from luxtronik.shi.common import (
    LuxtronikSmartHomeTelegrams,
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

    def _init_instance(self, host, port):
        # Acquire a lock object for this host to ensure thread safety
        self._lock = get_host_lock(host)
        self._host = host
        self._port = port
        self._info = LuxtronikInterfaceInfo(
            'Modbus',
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
        Establish a connection to the heat pump.

        Returns:
            bool: True if the client is connected after the call, False otherwise.

        Raises:
            Exceptions raised by the Modbus client's `open` method.
        """
        # Do nothing if client is already opened
        if self._client.is_open:
            return True

        self._client.open()

        if not self._client.is_open:
            LOGGER.error(
                f"{self._info.short_desc}: Modbus connection failed, "
                f"client did not open: {self._client.last_error_as_txt}"
            )
            self._client.close()
            return False

        LOGGER.info(f"{self._info.short_desc}: Connected to SHI of Luxtronik heat pump.")
        return True

    def _disconnect(self):
        """
        Close the connection to the heat pump.

        Returns:
            bool: True if the client is closed after the call, False otherwise.

        Raises:
            Exceptions raised by the Modbus client's `close` method.
        """
        # Do nothing if already closed
        if not self._client.is_open:
            return True

        self._client.close()

        if self._client.is_open:
            LOGGER.error(
                f"{self._info.short_desc}: Modbus disconnect failed, "
                f"client still open: {self._client.last_error_as_txt}"
            )
            return False

        LOGGER.info(f"{self._info.short_desc}: Disconnected from SHI of Luxtronik heat pump")
        return True


# Common read/write methods ###################################################

    def _read_register(self, read_reg_cb, telegram):
        """
        Read Modbus registers for a single telegram.

        This method reads the specified number of 16-bit registers (`count`)
        starting at the given Modbus address (`addr`). The address
        is used directly without applying additional offsets.

        The callback selects the register type and receives the telegram's
        address and count. Its result is stored in `telegram.data` only when it
        is a list containing exactly `count` values; otherwise, `telegram.data`
        is set to None.

        Args:
            read_reg_cb (Callable):
                Callback that reads registers from the selected register type.
            telegram (LuxtronikSmartHomeReadTelegram):
                A single `LuxtronikSmartHomeReadTelegram`.

        Returns:
            bool: True if the read succeeded, False otherwise.
        """
        # Read len(telegram.data) × 16-bit registers from Modbus address telegram.addr
        # An erroneous read usually leads to data being None.
        try:
            data = read_reg_cb(telegram.addr, telegram.count)
            valid = data is not None \
                and isinstance(data, list) \
                and len(data) == telegram.count
        except Exception as e:
            LOGGER.error(f"{self._info.short_desc}: Modbus exception: {e}")
            valid = False
        telegram.data = data if valid else None
        if not valid:
            LOGGER.error(
                f"{self._info.short_desc}: Modbus read failed: addr={telegram.addr}, "
                f"count={telegram.count}, {self._client.last_error_as_txt}"
            )
        return valid

    def _write_register(self, write_reg_cb, telegram):
        """
        Write Modbus registers for a single telegram.

        The values in `data` are written to 16-bit registers starting
        at the specified Modbus address (`addr`). The address
        is used directly without applying additional offsets.

        The callback receives the starting address and the telegram's data.
        Its result determines whether this method reports success. This method
        does not determine whether a failed write changed some registers.

        Args:
            write_reg_cb (Callable): Callback that performs the register write.
            telegram (LuxtronikSmartHomeWriteTelegram):
                A single `LuxtronikSmartHomeWriteTelegram`.

        Returns:
            bool: True if the write succeeded, False otherwise.
        """
        # Write len(telegram.data) × 16-bit registers at Modbus address telegram.addr
        try:
            valid = write_reg_cb(telegram.addr, telegram.data)
        except Exception as e:
            LOGGER.error(f"{self._info.short_desc}: Modbus exception: {e}")
            valid = False
        if not valid:
            LOGGER.error(
                f"{self._info.short_desc}: Modbus write error: addr={telegram.addr}, "
                f"data={telegram.data}, {self._client.last_error_as_txt}"
            )
        return valid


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
            list[int] | None: On success, returns the read data as a list of integers.
                              On failure, returns None.
        """
        telegram = LuxtronikSmartHomeReadHoldingsTelegram(addr, count)
        success = self.send(telegram)
        return telegram.data if success else None

    def write_holdings(self, addr, data):
        """
        Write all values in `data` to 16-bit holding registers starting at the
        given Modbus address `addr`. The address is used directly without
        additional offsets.

        If a non-existent register is written, all data up to this register is written.

        Args:
            addr (int): The starting Modbus register address to write to.
            data (list[int]): The values to write to consecutive registers.

        Returns:
            bool: True if the write succeeded, False otherwise.
        """
        if not isinstance(data, list):
            data = [data]
        telegram = LuxtronikSmartHomeWriteHoldingsTelegram(addr, data)
        return self.send(telegram)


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
            list[int] | None: On success, returns the read data as a list of integers.
                              On failure, returns None.
        """
        telegram = LuxtronikSmartHomeReadInputsTelegram(addr, count)
        success = self.send(telegram)
        return telegram.data if success else None


# List methods ################################################################

    def _normalize_telegrams(self, telegrams):
            """Validate telegram input and return it as a list."""
            if isinstance(telegrams, tuple(LuxtronikSmartHomeTelegrams)):
                return [telegrams]
            if not isinstance(telegrams, list) or not all(
                isinstance(telegram, tuple(LuxtronikSmartHomeTelegrams))
                for telegram in telegrams
            ):
                LOGGER.warning(
                    f"{self._info.short_desc}: Invalid argument '{telegrams}': expected a "
                    f"LuxtronikSmartHomeTelegram or a list of them."
                )
                return None
            return telegrams

    def _prepare_telegrams(self, telegrams):
        """Prepare telegram data and return the total register count."""
        total_count = 0
        for telegram in telegrams:
            telegram.prepare()
            if telegram.count < 0:
                LOGGER.warning(
                    f"{self._info.short_desc}: Invalid register count "
                    f"{telegram.count} for address {telegram.addr}."
                )
                return None
            if telegram.count > 0:
                total_count += telegram.count
            else:
                LOGGER.debug(
                    f"{self._info.short_desc}: No data requested/provided: "
                    f"addr={telegram.addr}, count={telegram.count}"
                )
        return total_count

    def _process_telegram(self, telegram, was_write):
        """Process one telegram and return its result and operation type."""
        if isinstance(telegram, LuxtronikSmartHomeReadHoldingsTelegram):
            reg_cb = self._client.read_holding_registers
            is_write = False
        elif isinstance(telegram, LuxtronikSmartHomeReadInputsTelegram):
            reg_cb = self._client.read_input_registers
            is_write = False
        elif isinstance(telegram, LuxtronikSmartHomeWriteHoldingsTelegram):
            reg_cb = self._client.write_multiple_registers
            is_write = True
        else:
            LOGGER.error(
                f"{self._info.short_desc}: Unsupported telegram type: {type(telegram).__name__}"
            )
            return False, was_write

        if not is_write and was_write:
            time.sleep(LUXTRONIK_WAIT_TIME_AFTER_HOLDING_WRITE)

        if is_write:
            valid = self._write_register(reg_cb, telegram)
        else:
            valid = self._read_register(reg_cb, telegram)
        return valid, is_write

    def _process_telegrams(self, telegrams):
        """Process each non-empty telegram and return its final write state."""
        success = True
        was_write = False
        for telegram in telegrams:
            if telegram.count <= 0:
                continue
            valid, was_write = self._process_telegram(telegram, was_write)
            success &= valid
        if was_write:
            # Allow the heat pump to process the changes
            time.sleep(LUXTRONIK_WAIT_TIME_AFTER_HOLDING_WRITE)
        return success

    def _send_telegrams(self, telegrams):
        """Connect, process telegrams, and disconnect."""
        with self._lock:
            if not self._connect():
                return False
            try:
                success = self._process_telegrams(telegrams)
            finally:
                disconnected = self._disconnect()

            success &= disconnected

        return success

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

        Returns:
            bool: True if every requested read or write succeeded; False for invalid
                input, a connection failure, or a failed operation. An empty
                operation list returns True without connecting. The disconnect
                result is not included.

        Raises:
            Exceptions from the Modbus client's connection open or close operations
                may propagate.
        """
        _telegrams = self._normalize_telegrams(telegrams)
        if _telegrams is None:
            return False

        total_count = self._prepare_telegrams(_telegrams)
        if total_count is None:
            return False
        if total_count <= 0:
            return True

        return self._send_telegrams(_telegrams)


# As long as there is no real Modbus implementation or connection,
# we can use a shorter name here
LuxtronikModbusInterface = LuxtronikModbusTcpInterface
