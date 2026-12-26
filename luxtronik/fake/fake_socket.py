
"""Fake socket transport backed by CFI raw register data."""

from luxtronik.cfi.constants import (
     LUXTRONIK_PARAMETERS_READ,
     LUXTRONIK_CALCULATIONS_READ,
     LUXTRONIK_VISIBILITIES_READ,
)
from luxtronik.cfi import LuxtronikSocketInterface
from luxtronik.exceptions import LuxConnectionError, LuxDataTransferError


class LuxtronikFakeSocketInterface(LuxtronikSocketInterface):
    """
    Socket transport that serves CFI data from a fake heat pump.

    It should behave exactly like the original LuxtronikSocketInterface.
    """

    def __init__(self, host, port, heatpump):
        """
        Initialize the fake CFI transport.

        Args:
            host (str): Host identifier for the interface.
            port (int): CFI port reported by the interface.
            heatpump (LuxtronikFakeHeatPump): Fake state used by this transport.
        """
        self._init_instance(host, port)
        self.fake_data = heatpump.fake_data
        self.fake_errors = heatpump.fake_errors.socket

    def _connect(self):
        """Simulate connecting, honoring configured connection failures."""
        if self.fake_errors.connection_error is True:
            raise LuxConnectionError("fake", "Connection error!")
        if isinstance(self.fake_errors.connection_error, Exception):
            raise self.fake_errors.connection_error

    def _disconnect(self):
        """Simulate disconnecting, honoring configured disconnection failures."""
        if self.fake_errors.disconnection_error is True:
            raise LuxConnectionError("fake", "Connection error!")
        if isinstance(self.fake_errors.disconnection_error, Exception):
            raise self.fake_errors.disconnection_error

    def _do_write(self, data: bytes) -> tuple[int, int]:
        """
        Apply a packed CFI parameter write to the fake parameter vector.

        Args:
            data (bytes): Packed command, register index, and value.

        Returns:
            tuple[int, int]: Command and register index acknowledgement.

        Raises:
            LuxDataTransferError: If a configured write error occurs or the
               register is unavailable.
        """
        if self.fake_errors.write_error is True:
            raise LuxDataTransferError("fake", "Write error!")
        if isinstance(self.fake_errors.write_error, Exception):
            raise self.fake_errors.write_error

        command, idx = self._bytes_to_ints(data[0:8])
        values = self._bytes_to_ints(data[8:])
        # TODO: Use a real heat pump to see what happens when the register is not present.
        # Check whether any register to write contains the value None
        raw = self.fake_data.parameters.get_raw(idx, 1)
        if any(value is None for value in raw):
            raise LuxDataTransferError("fake", "None at address to write. Means the register to write is not available.")
        self.fake_data.parameters.set_raw(idx, values)
        return command, idx

    def _do_read(self, request_data: bytes, has_status: bool, read_size: int) -> tuple[int, int, bytes]:
        """
        Return a packed CFI register vector for a read request.

        Args:
            request_data (bytes): Packed CFI command and starting index.
            has_status (bool): Whether the protocol response includes a status.
            read_size (int): Number of bytes per returned register.

        Returns:
            tuple[int, int, bytes]: Command, reported response length, and
                packed data.

        Raises:
            LuxDataTransferError: If a configured read error occurs or the data is
                unavailable.
        """
        if self.fake_errors.read_error is True:
            raise LuxDataTransferError("fake", "Read error!")
        if isinstance(self.fake_errors.read_error, Exception):
            raise self.fake_errors.read_error

        command, = self._bytes_to_ints(request_data[0:4])
        # TODO: Use a real heat pump to see what happens when the register is not present.
        # Check whether any register to read contains the value None
        raw = [None]
        if command == LUXTRONIK_PARAMETERS_READ:
            raw = self.fake_data.parameters.default_data
        elif command == LUXTRONIK_CALCULATIONS_READ:
            raw = self.fake_data.calculations.default_data
        elif command == LUXTRONIK_VISIBILITIES_READ:
            raw = self.fake_data.visibilities.default_data
        if any(value is None for value in raw):
            raise LuxDataTransferError("fake", "None in read data. Means one of the requested register is not available.")
        if command == LUXTRONIK_VISIBILITIES_READ:
            data = self._chars_to_bytes(*tuple(raw))
        else:
            data = self._ints_to_bytes(*tuple(raw))
        return command, len(data), data
