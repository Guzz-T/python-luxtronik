
"""Configurable error flags for fake Luxtronik transports."""

class LuxtronikFakeErrors:
    """
    Configure simulated errors for the fake CFI and SHI transports.

    Error flags can be None, True, False, or an Exception. True simulates an
    unsuccessful operation, while an Exception is raised as-is.
    """

    class FakeSocketErrors:
        """Error flags used by the fake CFI socket transport."""

        def __init__(self):
            """Initialize all simulated CFI errors as disabled."""
            self.connection_error = False
            self.disconnection_error = False
            self.read_error = False
            self.write_error = False

        def reset(self):
            """Disable all simulated CFI errors."""
            self.connection_error = False
            self.disconnection_error = False
            self.read_error = False
            self.write_error = False

    class FakeModbusErrors:
        """Error flags used by the fake SHI Modbus transport."""

        def __init__(self):
            """Initialize all simulated SHI errors as disabled."""
            self.connection_error = False
            self.disconnection_error = False
            self.read_error = False
            self.write_error = False

        def reset(self):
            """Disable all simulated SHI errors."""
            self.connection_error = False
            self.disconnection_error = False
            self.read_error = False
            self.write_error = False


    def __init__(self):
        """Create separate error configurations for CFI and SHI."""
        self.socket = self.FakeSocketErrors()
        self.modbus = self.FakeModbusErrors()

    def reset(self):
        """Disable all simulated errors for both transports."""
        self.socket.reset()
        self.modbus.reset()

    @property
    def connection_error(self):
        """Required for the setter. Do not use."""
        assert False, "do not use this"

    @connection_error.setter
    def connection_error(self, value):
        """Set the connection error flag for both transports."""
        self.socket.connection_error = value
        self.modbus.connection_error = value

    @property
    def disconnection_error(self):
        """Required for the setter. Do not use."""
        assert False, "do not use this"

    @disconnection_error.setter
    def disconnection_error(self, value):
        """Set the disconnection error flag for both transports."""
        self.socket.disconnection_error = value
        self.modbus.disconnection_error = value

    @property
    def read_error(self):
        """Required for the setter. Do not use."""
        assert False, "do not use this"

    @read_error.setter
    def read_error(self, value):
        """Set the read error flag for both transports."""
        self.socket.read_error = value
        self.modbus.read_error = value

    @property
    def write_error(self):
        """Required for the setter. Do not use."""
        assert False, "do not use this"

    @write_error.setter
    def write_error(self, value):
        """Set the write error flag for both transports."""
        self.socket.write_error = value
        self.modbus.write_error = value
