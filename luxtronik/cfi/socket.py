
"""Socket transport for the Luxtronik config interface."""

import logging
import socket
import struct

from luxtronik.common import get_host_lock
from luxtronik.interface import LuxtronikInterfaceInfo
from luxtronik.cfi.constants import (
    LUXTRONIK_DEFAULT_CFI_PORT,
    LUXTRONIK_CALCULATIONS_READ,
    LUXTRONIK_PARAMETERS_READ,
    LUXTRONIK_VISIBILITIES_READ,
    LUXTRONIK_PARAMETERS_WRITE,
    LUXTRONIK_SOCKET_READ_SIZE_CHAR,
    LUXTRONIK_SOCKET_READ_SIZE_INTEGER,
)


LOGGER = logging.getLogger(__name__)

###############################################################################
# Socket interface
###############################################################################

class LuxtronikSocketRawInterface:
    """Low-level socket transport for Luxtronik CFI commands."""

    conv_to_byte_map = {
        LUXTRONIK_PARAMETERS_WRITE: lambda self, *ints: self._ints_to_bytes(*ints),
    }

    conv_from_byte_map = {
        LUXTRONIK_PARAMETERS_READ: lambda self, data: self._bytes_to_ints(data),
        LUXTRONIK_CALCULATIONS_READ: lambda self, data: self._bytes_to_ints(data),
        LUXTRONIK_VISIBILITIES_READ: lambda self, data: self._bytes_to_chars(data),
    }

    has_status_map = {
        LUXTRONIK_PARAMETERS_READ: False,
        LUXTRONIK_CALCULATIONS_READ: True,
        LUXTRONIK_VISIBILITIES_READ: False,
    }

    read_size_map = {
        LUXTRONIK_PARAMETERS_READ: LUXTRONIK_SOCKET_READ_SIZE_INTEGER,
        LUXTRONIK_CALCULATIONS_READ: LUXTRONIK_SOCKET_READ_SIZE_INTEGER,
        LUXTRONIK_VISIBILITIES_READ: LUXTRONIK_SOCKET_READ_SIZE_CHAR,
    }

    def _init_instance(self, host, port):
        # Acquire a lock object for this host to ensure thread safety
        self._lock = get_host_lock(host)
        self._host = host
        self._port = port
        self._socket = None
        self._connection_counter = 0
        self._info = LuxtronikInterfaceInfo(
            'SOK',
            host,
            port
        )

    def __init__(
        self,
        host,
        port = LUXTRONIK_DEFAULT_CFI_PORT
    ):
        """
        Initialize the socket transport for a host and CFI port.

        Args:
            host (str): Hostname or IP address of the heat pump.
            port (int): TCP port for the Socket connection
                  (default: LUXTRONIK_DEFAULT_CFI_PORT).
        """
        self._init_instance(host, port)

    @property
    def lock(self):
        """Return the shared lock associated with this heat pump host."""
        return self._lock

    @property
    def info(self):
        """Return metadata identifying this socket interface."""
        return self._info


# Connection methods ##########################################################

    def _connect(self):
        """
        Create a socket connection. Can be called in a nested manner,
        but must always be used in conjunction with `_disconnect`.

        Returns:
            bool: True if connected or already connected
        """
        if self._socket is not None:
            self._connection_counter += 1
            return True
        self._connection_counter = 0

        try:
            self._socket = socket.create_connection((self._host, self._port))
        except socket.gaierror as e:
            LOGGER.error(
                f"{self._info.long_desc}: Failed to connect to Luxtronik heat pump. "
                f"Address-related error: {e}."
            )
            self._socket = None
            return False
        except ConnectionRefusedError as e:
            LOGGER.error(
                f"{self._info.long_desc}: Failed to connect to Luxtronik heat pump. "
                f"Connection refused: {e}."
            )
            self._socket = None
            return False
        except Exception as e:
            LOGGER.error(
                f"{self._info.long_desc}: Failed to connect to Luxtronik heat pump. "
                f"Unknown error: {e}."
            )
            self._socket = None
            return False

        self._connection_counter = 1
        LOGGER.info(f"{self._info.short_desc}: Connected to the CFI of the Luxtronik heat pump.")
        return True

    def _disconnect(self):
        """
        Clear the stored socket reference. Can be called in a nested manner,
        but must always be used in conjunction with `_connect`.

        Returns:
            bool: True if disconnected or still connected
        """
        if self._connection_counter > 1:
            self._connection_counter -= 1
            return True

        sock = self._socket
        self._socket = None
        self._connection_counter = 0

        if sock is None:
            return True

        try:
            sock.close()
        except OSError as e:
            LOGGER.error(
                f"{self._info.short_desc}: Failed to close the CFI socket. "
                f"OSError: {e}."
            )
            return False
        except Exception as e:
            LOGGER.error(
                f"{self._info.long_desc}: Failed to close the CFI socket. "
                f"Unknown error: {e}."
            )
            return False
        finally:
            sock = False

        LOGGER.info(f"{self._info.short_desc}: Disconnected from the CFI of the Luxtronik heat pump.")
        return True


# Low-level methods ###########################################################

    def _ints_to_bytes(self, *ints: tuple) -> bytes:
        """Pack integers into a big-endian byte string."""
        count = len(ints)
        return struct.pack(">" + "i" * count, *ints)

    def _chars_to_bytes(self, *chars: tuple) -> bytes:
        """Pack one-byte values into a byte string."""
        count = len(chars)
        return struct.pack(">" + "b" * count, *chars)

    def _bytes_to_ints(self, data: bytes) -> tuple:
        """Unpack complete four-byte big-endian integers, ignoring trailing bytes."""
        size = LUXTRONIK_SOCKET_READ_SIZE_INTEGER
        count = len(data) // size
        return struct.unpack(">" + "i" * count, data[:count * size])

    def _bytes_to_chars(self, data: bytes) -> tuple:
        """Unpack bytes into a tuple of one-byte values."""
        size = LUXTRONIK_SOCKET_READ_SIZE_CHAR
        count = len(data) // size
        return struct.unpack(">" + "b" * count, data[:count * size])

    def _send_bytes(self, data: bytes):
        """Send all bytes and report whether the socket operation succeeded."""
        LOGGER.debug(f"{self._info.short_desc}: Sending {len(data)} byte(s) = {data}.")
        self._socket.sendall(data)

    def _read_bytes(self, count: int) -> bytes:
        """Read exactly `count` bytes and return them."""
        total_reading = bytearray()

        while len(total_reading) < count:
            missing = count - len(total_reading)

            reading = self._socket.recv(missing)
            if not reading:
                LOGGER.error(f"{self._info.short_desc}: Connection died.")
                raise ConnectionError(f"{self._info.short_desc}: Connection died.")

            diff = len(reading) - missing
            if diff > 0:
                LOGGER.warning(
                    f"{self._info.short_desc}: Socket returned {diff} byte(s) more than requested."
                )

            total_reading.extend(reading)
            if len(reading) < missing:
                LOGGER.debug(f"{self._info.short_desc}: received {len(reading)} byte(s) out of {missing} bytes. Will read again.")

        data = bytes(total_reading)[:count]
        LOGGER.debug(f"{self._info.short_desc}: Read {len(data)} byte(s) = {data}.")
        return data

    def _read_ints(self, count: int) -> tuple:
        """Read `count` 32-bit integers and return them as a tuple."""
        data = self._read_bytes(count * LUXTRONIK_SOCKET_READ_SIZE_INTEGER)
        return self._bytes_to_ints(data)

    def _do_write(self, data: bytes) -> tuple[int, int]:
        """Perform a write operation."""
        self._send_bytes(data)
        command, idx = self._read_ints(2)
        LOGGER.debug(f"{self._info.short_desc}: Write: Read-back command {command}")
        LOGGER.debug(f"{self._info.short_desc}: Write: Read-back idx {idx}")
        return command, idx

    def _do_read(self, request_data: bytes, has_status: bool, read_size: int) -> tuple[int, int, bytes]:
        """Perform a read operation."""
        self._send_bytes(request_data)
        if has_status:
            command, status, length = self._read_ints(3)
            LOGGER.debug(f"{self._info.short_desc}: Read: Read-back status {status}")
        else:
            command, length = self._read_ints(2)
        LOGGER.debug(f"{self._info.short_desc}: Read: Read-back length {length}")
        # TODO: Evaluate if we can read the entire data in one go instead of reading it in chunks.
        raw = self._read_bytes(length * read_size)
        return command, length, raw
        # raw = bytearray()
        # for _ in range(0, length):
        #     chunk = self._read_bytes(read_size)
        #     raw.extend(chunk)
        # return command, length, bytes(raw)


# Common read/write methods ###################################################

    def with_lock_and_connect(self, func, *args, **kwargs):
        """
        Connect to the controller and run an operation while holding the host lock.
        The socket is closed when the outermost nested operation completes.

        Args:
            func: Operation to execute with the connected socket.
            *args: Positional arguments passed to the operation.
            **kwargs: Keyword arguments passed to the operation.

        Returns:
            The operation result.

        Socket and operation failures are logged and return None.
        """
        with self._lock:
            try:
                if not self._connect():
                    return None

                result = func(*args, **kwargs)
            except socket.timeout as e:
                LOGGER.error(
                    f"{self._info.long_desc}: Socket operation with Luxtronik heat pump "
                    f"timed out: {e}."
                )
                result = None
            except OSError as e:
                LOGGER.error(
                    f"{self._info.long_desc}: Socket operation with Luxtronik heat pump "
                    f"failed: {e}."
                )
                result = None
            except Exception as e:
                LOGGER.error(
                    f"{self._info.long_desc}: Socket operation with Luxtronik heat pump "
                    f"failed. Unknown exception: {e}."
                )
                result = None

            finally:
                disconnected = self._disconnect()
            if not disconnected:
                return None
            return result

    def write_raw(self, cmd: int, index: int, value: int):
        """
        Write one parameter value and validate the controller's acknowledgement.

        Args:
            cmd: Command identifying the data vector; only parameter writes are supported.
            index: Parameter index to write.
            value: Signed integer value to write.

        Returns:
            bool: True if the controller response matched the requested command
                and index, otherwise False.
        """
        if not isinstance(cmd, int):
            return False
        if not isinstance(index, int):
            LOGGER.error(
                f"{self._info.short_desc}: Write: Index '{index}' invalid! Must be an integer."
            )
            return False
        if not isinstance(value, int):
            LOGGER.error(
                f"{self._info.short_desc}: Write: Value '{value}' invalid! Must be an integer."
            )
            return False

        to_bytes_cb = self.conv_to_byte_map.get(cmd, None)

        if to_bytes_cb is None:
            LOGGER.error(
                f"{self._info.short_desc}: Write: Command '{cmd}' invalid! Command not supported."
            )
            return False

        LOGGER.info(f"{self._info.short_desc}: Write: Cmd '{cmd}' Index '{index}' set to '{value}'")
        data = self._ints_to_bytes(cmd, index) + to_bytes_cb(self, value)

        response = self.with_lock_and_connect(self._do_write, data)
        if response is None:
            return False
        command, idx = response
        return (command == cmd) and (index == idx)


    def read_raw(self, cmd, index=0):
        """Read a register block and return its values.

        Args:
            cmd: Command identifying the data vector to read.
            index: Starting index sent with the read request. Only `0` is currently supported;
                any non-zero index raises `ValueError`.

        Returns:
            The decoded register values. Values are integers
            for parameter/calculation reads and one-byte values for visibility reads.
        """
        if not isinstance(cmd, int):
            raise ValueError(f"Read: Command '{cmd}' invalid! Must be an integer.")
        if not isinstance(index, int):
            raise ValueError(f"Read: Index '{index}' invalid! Must be an integer.")
        if index != 0:
            raise ValueError(f"Read: Index '{index}' invalid! Currently only 0 is supported.")

        from_bytes_cb = self.conv_from_byte_map.get(cmd, None)
        has_status = self.has_status_map.get(cmd, None)
        read_size = self.read_size_map.get(cmd, None)

        if from_bytes_cb is None or has_status is None or read_size is None:
            raise ValueError(f"Read: Command '{cmd}' invalid! Command not supported.")

        LOGGER.info(f"{self._info.short_desc}: Read: Cmd '{cmd}' Index '{index}'")
        request_data = self._ints_to_bytes(cmd, index)

        response = self.with_lock_and_connect(self._do_read, request_data, has_status, read_size)
        if response is None:
            return []
        _, length, raw = response
        LOGGER.info(f"{self._info.short_desc}: Read {length} register(s)")

        data = from_bytes_cb(self, raw)
        return list(data)
