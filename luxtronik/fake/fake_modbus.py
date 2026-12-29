
"""Fake Modbus transport backed by SHI raw register data."""

from luxtronik.definitions.holdings import HOLDINGS_OFFSET
from luxtronik.definitions.inputs import INPUTS_OFFSET
from luxtronik.exceptions import LuxConnectionError
from luxtronik.shi import LuxtronikModbusInterface

from luxtronik.fake.fake_transmissions import FakeModbusTransmission


class LuxtronikFakeModbusInterface(LuxtronikModbusInterface):
    """
    Modbus transport that serves SHI data from a fake heat pump.

    It should behave exactly like the original LuxtronikModbusInterface.
    """

    class FakeClient:
        """Minimal Modbus client backed by fake register vectors."""

        last_error_as_txt = "None"

        def __init__(self, heatpump):
            """Bind the client to a fake heat pump's data and error flags."""
            self.fake_data = heatpump.fake_data
            self.fake_errors = heatpump.fake_errors.modbus
            self.fake_transmissions = heatpump.fake_transmissions.modbus

        def read_holding_registers(self, reg_addr, reg_nb=1):
            """
            Read fake holding registers at a Modbus address.

            Args:
                reg_addr (int): Absolute Modbus register address.
                reg_nb (int): Number of registers to read.

            Returns:
                list[int] | None: Register values, or None for simulated or
                    unavailable data.
            """
            raw = None
            try:
                if self.fake_errors.read_error is True:
                    self.last_error_as_txt = "fake read error"
                    return None
                if isinstance(self.fake_errors.read_error, Exception):
                    raise self.fake_errors.read_error

                # Check whether any register to read contains the value None
                raw = self.fake_data.holdings.get_raw(reg_addr - HOLDINGS_OFFSET, reg_nb)
                if any(value is None for value in raw):
                    self.last_error_as_txt = 'None in read data. Means one of the requested register is not available.'
                    return None
                self.last_error_as_txt = "None"
                return raw
            finally:
                self.fake_transmissions += [
                    FakeModbusTransmission(
                        FakeModbusTransmission.TYPE_READ_HOLDINGS,
                        reg_addr,
                        reg_nb,
                        raw,
                        self.fake_errors.read_error
                    )]

        def read_input_registers(self, reg_addr, reg_nb=1):
            """
            Read fake input registers at a Modbus address.

            Args:
                reg_addr (int): Absolute Modbus register address.
                reg_nb (int): Number of registers to read.

            Returns:
                list[int] | None: Register values, or None for simulated or
                    unavailable data.
            """
            raw = None
            try:
                if self.fake_errors.read_error is True:
                    self.last_error_as_txt = "fake read error"
                    return None
                if isinstance(self.fake_errors.read_error, Exception):
                    raise self.fake_errors.read_error

                # Check whether any register to read contains the value None
                raw = self.fake_data.inputs.get_raw(reg_addr - INPUTS_OFFSET, reg_nb)
                if any(value is None for value in raw):
                    self.last_error_as_txt = 'None in read data. Means one of the requested register is not available.'
                    return None
                self.last_error_as_txt = "None"
                return raw
            finally:
                self.fake_transmissions += [
                    FakeModbusTransmission(
                        FakeModbusTransmission.TYPE_READ_INPUTS,
                        reg_addr,
                        reg_nb,
                        raw,
                        self.fake_errors.read_error
                    )]

        def write_multiple_registers(self, regs_addr, regs_value):
            """
            Write values to fake holding registers.

            Args:
                regs_addr (int): Absolute Modbus address of the first register.
                regs_value (list[int]): Register values to store.

            Returns:
                bool: True if the write succeeds, otherwise False.
            """
            try:
                if self.fake_errors.write_error is True:
                    self.last_error_as_txt = "fake write error"
                    return False
                if isinstance(self.fake_errors.write_error, Exception):
                    raise self.fake_errors.write_error

                # Check whether any register to write contains the value None
                count = len(regs_value)
                raw = self.fake_data.holdings.get_raw(regs_addr - HOLDINGS_OFFSET, count)
                if any(value is None for value in raw):
                    self.last_error_as_txt = 'None at address to write. Means one of the register to write is not available.'
                    return False
                self.fake_data.holdings.set_raw(regs_addr - HOLDINGS_OFFSET, regs_value)
                self.last_error_as_txt = "None"
                return True
            finally:
                self.fake_transmissions += [
                    FakeModbusTransmission(
                        FakeModbusTransmission.TYPE_WRITE_HOLDINGS,
                        regs_addr,
                        len(regs_value),
                        regs_value,
                        self.fake_errors.write_error
                    )]

    def __init__(self, host, port, heatpump):
        """
        Initialize the fake Modbus transport.

        Args:
            host (str): Host identifier for the interface.
            port (int): Modbus TCP port reported by the interface.
            heatpump (LuxtronikFakeHeatPump): Fake state used by this transport.
        """
        self._init_instance(host, port)
        self.fake_data = heatpump.fake_data
        self.fake_errors = heatpump.fake_errors.modbus
        self.fake_transmissions = heatpump.fake_transmissions.modbus
        self._client = self.FakeClient(heatpump)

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
