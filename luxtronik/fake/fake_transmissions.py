
"""Seen transmissions of the fake Luxtronik transports."""

from collections import UserList
from dataclasses import dataclass


@dataclass
class FakeSocketTransmission:
    """Data class that holds the data of a single socket transmission."""

    TYPE_READ = "read"
    TYPE_WRITE = "write"

    typ: str
    command: int
    idx: any
    values: any
    error: any

    @property
    def is_read(self):
        """Check if the type of this transmission is a read of registers."""
        return self.typ == self.TYPE_READ

    @property
    def is_write(self):
        """Check if the type of this transmission is a write to a register."""
        return self.typ == self.TYPE_WRITE


@dataclass
class FakeModbusTransmission:
    """Data class that holds the data of a single Modbus-TCP transmission."""

    TYPE_READ_INPUTS = "read-inputs"
    TYPE_READ_HOLDINGS = "read-holdings"
    TYPE_WRITE_HOLDINGS = "write-holdings"

    typ: str
    addr: int
    count: any
    raw: any
    error: any

    @property
    def is_read_holdings(self):
        """Check if the type of this transmission is a read of holdings register."""
        return self.typ == self.TYPE_READ_HOLDINGS

    @property
    def is_write_holdings(self):
        """Check if the type of this transmission is a write to holdings register."""
        return self.typ == self.TYPE_WRITE_HOLDINGS


class LuxtronikFakeTransmissions:
    """
    Class that collects all performed (successful and failed) transmissions
    via the socket and the modbus-tcp interface.
    """


    class FakeTransmissionList(UserList):
        """
        Class that collects all performed (successful and failed) transmissions
        of a single interface.
        """

        def reset(self):
            """Remove all items from the list."""
            self.data.clear()

    def __init__(self):
        """Create a new LuxtronikFakeTransmissions instance."""
        self.socket = self.FakeTransmissionList()
        self.modbus = self.FakeTransmissionList()

    def reset(self):
        """Clear the fake transmission lists."""
        self.socket.reset()
        self.modbus.reset()
