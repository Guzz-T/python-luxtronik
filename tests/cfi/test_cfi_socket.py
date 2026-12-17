
"""Socket transport for the Luxtronik config interface."""

import pytest
import socket

from luxtronik.interface import LuxtronikInterfaceInfo
from luxtronik.cfi.socket import (
    LUXTRONIK_CALCULATIONS_READ,
    LUXTRONIK_PARAMETERS_READ,
    LUXTRONIK_VISIBILITIES_READ,
    LUXTRONIK_PARAMETERS_WRITE,
    LuxtronikSocketRawInterface,
)

###############################################################################
# Tests
###############################################################################

class TestLuxtronikSocketRawInterface:

    def test_init(self):
        interface = LuxtronikSocketRawInterface("host", 1234)
        # Check that the interface is initialized correctly
        assert interface._host == "host"
        assert interface._port == 1234
        assert interface._socket is None
        assert interface._lock is not None
        assert interface._connection_counter == 0
        assert isinstance(interface.info, LuxtronikInterfaceInfo)

    def test_info(self):
        interface = LuxtronikSocketRawInterface("host", 1234)
        assert interface.info.type == "SOK"
        assert interface.info.host == "host"
        assert interface.info.port == 1234

    def test_lock(self):
        # Check that the lock is the same at multiple accesses
        interface1 = LuxtronikSocketRawInterface("host", 1234)
        lock1a = interface1.lock
        lock2a = interface1.lock
        assert lock1a is lock2a

        # Check that the lock is the same at different instances with the same host and port
        interface2 = LuxtronikSocketRawInterface("host", 4321)
        lock2 = interface2.lock
        assert lock1a is lock2

        # Check that the lock is different for a different host
        interface3 = LuxtronikSocketRawInterface("faz", 1234)
        lock3 = interface3.lock
        assert lock1a is not lock3

    class MockSocket:
        state_after_init = True
        state_after_close = False

        def __init__(self):
            self.connected = self.state_after_init

        def close(self):
            self.connected = self.state_after_close

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_val, exc_tb):
            pass

    def test_connect_with_already_connected_socket(self):
        interface = LuxtronikSocketRawInterface("host", 1234)
        interface._socket = self.MockSocket()  # Simulate an already connected socket
        result = interface._connect()
        assert result is True
        assert isinstance(interface._socket, self.MockSocket)
        assert interface._connection_counter == 1

    def test_connect_with_connection_error(self, monkeypatch):
        interface = LuxtronikSocketRawInterface("host", 1234)

        def mock_create_connection(address):
            raise ConnectionError("Simulated connection error")
        monkeypatch.setattr("socket.create_connection", mock_create_connection)

        result = interface._connect()
        assert result is False
        assert interface._socket is None
        assert interface._connection_counter == 0

    def test_connect_with_refuesed_error(self, monkeypatch):
        interface = LuxtronikSocketRawInterface("host", 1234)

        def mock_create_connection(address):
            raise ConnectionRefusedError("Simulated connection refused error")
        monkeypatch.setattr("socket.create_connection", mock_create_connection)

        result = interface._connect()
        assert result is False
        assert interface._socket is None
        assert interface._connection_counter == 0

    def test_connect_with_gaia_error(self, monkeypatch):
        interface = LuxtronikSocketRawInterface("host", 1234)

        def mock_create_connection(address):
            raise socket.gaierror("Simulated gaia error")
        monkeypatch.setattr("socket.create_connection", mock_create_connection)

        result = interface._connect()
        assert result is False
        assert interface._socket is None
        assert interface._connection_counter == 0

    def test_connect_with_unknown_error(self, monkeypatch):
        interface = LuxtronikSocketRawInterface("host", 1234)

        def mock_create_connection(address):
            raise ValueError("Simulated unknown error")
        monkeypatch.setattr("socket.create_connection", mock_create_connection)

        result = interface._connect()
        assert result is False
        assert interface._socket is None
        assert interface._connection_counter == 0

    def test_connect_with_successful_connection(self, monkeypatch):
        interface = LuxtronikSocketRawInterface("host", 1234)

        def mock_create_connection(address):
            return self.MockSocket()  # Simulate a successful connection
        monkeypatch.setattr("socket.create_connection", mock_create_connection)

        result = interface._connect()
        assert result is True
        assert isinstance(interface._socket, self.MockSocket)
        assert interface._connection_counter == 1

    def test_reconnect(self):
        interface = LuxtronikSocketRawInterface("host", 1234)
        interface._socket = "dummy"
        interface._connection_counter = 2

        result = interface._connect()
        assert result is True
        assert interface._socket == "dummy" # should not be touched
        assert interface._connection_counter == 3

    def test_disconnect_with_already_disconnected_socket(self):
        interface = LuxtronikSocketRawInterface("host", 1234)
        interface._socket = None  # Simulate an already disconnected socket
        result = interface._disconnect()
        assert result is True
        assert interface._socket is None
        assert interface._connection_counter == 0

    def test_disconnect_with_connected_socket(self):
        interface = LuxtronikSocketRawInterface("host", 1234)
        interface._socket = self.MockSocket()  # Simulate a connected socket
        result = interface._disconnect()
        assert result is True
        assert interface._socket is None
        assert interface._connection_counter == 0

    def test_disconnect_with_connection_error(self, monkeypatch):
        interface = LuxtronikSocketRawInterface("host", 1234)
        interface._socket = self.MockSocket()  # Simulate a connected socket

        def mock_close():
            raise ConnectionError("Simulated connection error")
        monkeypatch.setattr(interface._socket, "close", mock_close)

        result = interface._disconnect()
        assert result is False
        assert interface._socket is None
        assert interface._connection_counter == 0

    def test_disconnect_with_unknown_error(self, monkeypatch):
        interface = LuxtronikSocketRawInterface("host", 1234)
        interface._socket = self.MockSocket()  # Simulate a connected socket

        def mock_close():
            raise ValueError("Unknown connection error")
        monkeypatch.setattr(interface._socket, "close", mock_close)

        result = interface._disconnect()
        assert result is False
        assert interface._socket is None
        assert interface._connection_counter == 0

    def test_ints_to_bytes_and_bytes_to_ints(self):
        interface = LuxtronikSocketRawInterface("host", 1234)
        ints = (1, 2, 3, 4)
        data = interface._ints_to_bytes(*ints)
        assert isinstance(data, bytes)
        assert data == bytes((
            0x00, 0x00, 0x00, 0x01,
            0x00, 0x00, 0x00, 0x02,
            0x00, 0x00, 0x00, 0x03,
            0x00, 0x00, 0x00, 0x04
        ))
        result_ints = interface._bytes_to_ints(data)
        assert result_ints == ints

        # With additional bytes at the end, should still return the same ints
        result_ints = interface._bytes_to_ints(data + bytes((0xFF, 0xEE)))
        assert result_ints == ints

    def test_chars_to_bytes_and_bytes_to_chars(self):
        interface = LuxtronikSocketRawInterface("host", 1234)
        chars = (4, 5, 6, 7)
        data = interface._chars_to_bytes(*chars)
        assert isinstance(data, bytes)
        assert data == bytes((0x4, 0x5, 0x6, 0x7))
        result_chars = interface._bytes_to_chars(data)
        assert result_chars == chars

    def test_send_bytes_and_read_bytes(self, monkeypatch):
        interface = LuxtronikSocketRawInterface("host", 1234)
        interface._socket = self.MockSocket()
        sent_data = b"test data"
        monkeypatch.setattr(interface._socket, "sendall", lambda data: None, raising=False)
        monkeypatch.setattr(interface._socket, "recv", lambda count: sent_data[:count], raising=False)

        interface._send_bytes(sent_data)

        received_data = interface._read_bytes(len(sent_data))
        assert received_data == sent_data

    @pytest.mark.parametrize(
    "data, result, received_data",
    [
        ([(False,   [])],                                         False, None),
        ([(True, b'foo'), (False, b'12345')],                     False, None),
        ([(True, b'bar'), (True,  None)],                         False, None),
        ([(True, b'12'),  (True,  b'3456789')],                   True,  b'12345678'),
        ([(True, b'87'),  (True,  b'654'),      (True,  b'321')], True,  b'87654321'),
    ])
    def test_read_bytes(self, monkeypatch, data, result, received_data):
        interface = LuxtronikSocketRawInterface("host", 1234)
        interface._socket = self.MockSocket()
        self.idx = 0
        def mock_recv(count):
            self.idx
            if data[self.idx][0] is False:
                return None
            r = data[self.idx][1]  # Simulate sending data without error
            self.idx += 1
            return r
        monkeypatch.setattr(interface._socket, "recv", lambda count: mock_recv(count), raising=False)

        if result:
            received = interface._read_bytes(8)
            assert received == received_data
        else:
            with pytest.raises(ConnectionError):
                received = interface._read_bytes(8)
                assert received is None

    def test_read_int(self, monkeypatch):
        interface = LuxtronikSocketRawInterface("host", 1234)
        interface._socket = self.MockSocket()
        # Simulate reading bytes for an integer
        monkeypatch.setattr(interface, "_read_bytes", lambda count: b'\x00\x00\x00\x05')
        #monkeypatch.setattr(interface, "_bytes_to_ints", lambda data: [5])
        result, = interface._read_ints(1)
        assert result == 5

        # Simulate a failed read
        # -> case does not exists, either the data is returned or a ConnectionError is thrown
        # monkeypatch.setattr(interface, "_read_bytes", lambda count: b'')
        # a, b, = interface._read_ints(2)
        # assert a is None
        # assert b is None

    def test_with_lock_and_connect(self, monkeypatch):
        interface = LuxtronikSocketRawInterface("host", 1234)
        monkeypatch.setattr(interface, "_connect", lambda: True, raising=False)

        # Simulate a successful connection
        def my_func(x):
            return x * 2
        interface._socket = self.MockSocket()
        result = interface.with_lock_and_connect(my_func, 3)
        assert result == 6
        assert interface._socket is None

        # Simulate an exception during the function execution
        def my_func_with_exception(x):
            raise ValueError("Simulated error")
        interface._socket = self.MockSocket()
        result = interface.with_lock_and_connect(my_func_with_exception, 3)
        assert result is None
        assert interface._socket is None

        def gaierror():
            raise socket.gaierror("gaierror")
        interface._socket = self.MockSocket()
        result = interface.with_lock_and_connect(gaierror)
        assert result is None
        assert interface._socket is None

        def RefusedError():
            raise ConnectionRefusedError("RefusedError")
        interface._socket = self.MockSocket()
        result = interface.with_lock_and_connect(RefusedError)
        assert result is None
        assert interface._socket is None

        def ExceptionFunc():
            raise Exception("Exception")
        interface._socket = self.MockSocket()
        result = interface.with_lock_and_connect(ExceptionFunc)
        assert result is None
        assert interface._socket is None

        def timeoutFunc():
            raise socket.timeout("timed out")
        interface._socket = self.MockSocket()
        result = interface.with_lock_and_connect(timeoutFunc)
        assert result is None
        assert interface._socket is None

        def OSError():
            raise OSError("OSError")
        interface._socket = self.MockSocket()
        result = interface.with_lock_and_connect(OSError)
        assert result is None
        assert interface._socket is None

        # At least, with connect=False
        # Simulate a failed connection
        monkeypatch.setattr(interface, "_connect", lambda: False, raising=False)
        interface._socket = self.MockSocket()
        result = interface.with_lock_and_connect(my_func, 3)
        assert result is None
        assert interface._socket is None

    def test_with_lock_and_connect_disconnect_failure(self, monkeypatch):
        interface = LuxtronikSocketRawInterface("host", 1234)
        monkeypatch.setattr(interface, "_connect", lambda: True, raising=False)
        monkeypatch.setattr(interface, "_disconnect", lambda: False, raising=False)

        def my_func(x):
            return x * 2
        interface._socket = self.MockSocket()
        result = interface.with_lock_and_connect(my_func, 3)
        assert result is None
        assert isinstance(interface._socket, self.MockSocket) # not touched

    def test_write_raw_rejects_non_integer_arguments(self):
        interface = LuxtronikSocketRawInterface("host", 1234)
        interface._socket = self.MockSocket()  # Simulate a connected socket

        result = interface.write_raw("invalid", 1, 1)
        assert result is False

        result = interface.write_raw(1, "invalid", 1)
        assert result is False

        result = interface.write_raw(1, 1, "invalid")
        assert result is False

    def test_write_raw_not_supported_command(self):
        interface = LuxtronikSocketRawInterface("host", 1234)
        interface._socket = self.MockSocket()  # Simulate a connected socket

        # Simulate unsupported command by not having the command in the conversion maps
        orig_conv = interface.conv_to_byte_map
        interface.conv_to_byte_map = {}
        result = interface.write_raw(LUXTRONIK_PARAMETERS_WRITE, 1, 1)
        assert result is False
        interface.conv_to_byte_map = orig_conv

    def test_write_raw_connection_exception(self, monkeypatch):
        interface = LuxtronikSocketRawInterface("host", 1234)
        monkeypatch.setattr(interface, "with_lock_and_connect", lambda func, *args, **kwargs: None, raising=False)

        result = interface.write_raw(LUXTRONIK_PARAMETERS_WRITE, 1, 1)
        assert result is False

    @pytest.mark.parametrize(
    "send_cmd, send_idx, send_value, send_result, recv_cmd, recv_idx, recv_result",
    [
        (LUXTRONIK_PARAMETERS_WRITE, 1, 42, True,  LUXTRONIK_PARAMETERS_WRITE, 1, True),
        (LUXTRONIK_PARAMETERS_WRITE, 2, 43, True,  LUXTRONIK_PARAMETERS_WRITE, 2, True),
        (LUXTRONIK_PARAMETERS_WRITE, 3, 44, True,  LUXTRONIK_PARAMETERS_WRITE, 3, True),
        # Invalid send command, should return False
        (LUXTRONIK_PARAMETERS_WRITE, 4, 45, False, LUXTRONIK_PARAMETERS_WRITE, 4, True),
        # Invalid receive command, should return False
        (LUXTRONIK_PARAMETERS_WRITE, 5, 46, True,  9999,                       5, False),
        # Invalid receive index, should return False
        (LUXTRONIK_PARAMETERS_WRITE, 6, 47, True,  LUXTRONIK_PARAMETERS_WRITE, 0, False),
    ])
    def test_write_raw_data(self, monkeypatch, send_cmd, send_idx,
            send_value, send_result, recv_cmd, recv_idx, recv_result):
        interface = LuxtronikSocketRawInterface("host", 1234)
        interface._socket = self.MockSocket()  # Simulate a connected socket

        def mock_read_ints(count):
            if count == 1:
                return recv_cmd
            if count == 2:
                return recv_cmd, recv_idx
            return None
        # Simulate a successful write and read-back
        monkeypatch.setattr(interface, "_send_bytes", lambda data: None)
        monkeypatch.setattr(interface, "_read_ints", mock_read_ints)

        success = interface.write_raw(send_cmd, send_idx, send_value)
        assert success is recv_result

    def test_read_raw_rejects_non_integer_arguments(self):
        interface = LuxtronikSocketRawInterface("host", 1234)
        interface._socket = self.MockSocket()  # Simulate a connected socket

        with pytest.raises(ValueError):
            interface.read_raw("invalid", 1)

        with pytest.raises(ValueError):
            interface.read_raw(1, "invalid")

    def test_read_raw_not_supported_command(self):
        interface = LuxtronikSocketRawInterface("host", 1234)
        interface._socket = self.MockSocket()  # Simulate a connected socket

        # Simulate unsupported command by not having the command in the conversion maps
        orig_conv = interface.conv_from_byte_map
        interface.conv_from_byte_map = {}
        with pytest.raises(ValueError):
            interface.read_raw(LUXTRONIK_CALCULATIONS_READ, 0)
        interface.conv_from_byte_map = orig_conv

        orig_conv = interface.has_status_map
        interface.has_status_map = {}
        with pytest.raises(ValueError):
            interface.read_raw(LUXTRONIK_PARAMETERS_READ, 0)
        interface.has_status_map = orig_conv

        orig_conv = interface.read_size_map
        interface.read_size_map = {}
        with pytest.raises(ValueError):
            interface.read_raw(LUXTRONIK_VISIBILITIES_READ, 0)
        interface.read_size_map = orig_conv

    @pytest.mark.parametrize(
    "send_cmd, send_idx, send_result, recv_cmd, recv_stat_len, recv_bytes, recv_result, recv_data",
    [
        (LUXTRONIK_CALCULATIONS_READ, 0, True,  LUXTRONIK_CALCULATIONS_READ, 1, bytes((0x01, 0x02, 0x03, 0x04)), True, [0x01020304]),
        (LUXTRONIK_PARAMETERS_READ,   0, True,  LUXTRONIK_PARAMETERS_READ,   1, bytes((0x05, 0x06, 0x07, 0x08)), True, [0x05060708]),
        (LUXTRONIK_VISIBILITIES_READ, 0, True,  LUXTRONIK_VISIBILITIES_READ, 2, b'\x05\x06',                     True, [0x05, 0x06]),
        # Invalid send command, should return False
        (LUXTRONIK_CALCULATIONS_READ, 0, False, LUXTRONIK_CALCULATIONS_READ, 1, bytes((0x0B, 0x0C, 0x0D, 0x0E)), False, [0x0B0C0D0E]),
        # Invalid receive command, should return False
        (LUXTRONIK_PARAMETERS_READ,   0, True,  9999,                        1, bytes((0x11, 0x12, 0x13, 0x14)), False, [0x11121314]),
        # Invalid receive status / length, should return False
        (LUXTRONIK_VISIBILITIES_READ, 0, True,  LUXTRONIK_VISIBILITIES_READ, 2, bytes(()),                       False, []),
        (LUXTRONIK_VISIBILITIES_READ, 0, True,  LUXTRONIK_VISIBILITIES_READ, 2, b'\x01\x02',                     True,  [0x01, 0x02]),
        (LUXTRONIK_VISIBILITIES_READ, 1, True,  LUXTRONIK_VISIBILITIES_READ, 2, b'\x03\x04',                     True,  [0x03, 0x04]),
    ])
    def test_read_raw_data(self, monkeypatch, send_cmd, send_idx,
            send_result, recv_cmd, recv_stat_len, recv_bytes, recv_result, recv_data):
        interface = LuxtronikSocketRawInterface("host", 1234)
        interface._socket = self.MockSocket()  # Simulate a connected socket

        def mock_read_ints(count):
            if count == 1:
                return recv_cmd
            if count == 2:
                return recv_cmd, recv_stat_len
            if count == 3:
                return recv_cmd, recv_stat_len, recv_stat_len
            return None

        self.b_idx = 0
        def mock_read_bytes(size):
            self.b_idx += 1
            return recv_bytes

        # Simulate a successful write and read-back
        monkeypatch.setattr(interface, "_send_bytes", lambda data: send_result)
        monkeypatch.setattr(interface, "_read_ints", mock_read_ints)
        monkeypatch.setattr(interface, "_read_bytes", mock_read_bytes)

        if send_idx != 0:
            with pytest.raises(ValueError):
                interface.read_raw(send_cmd, send_idx)
        else:
            data = interface.read_raw(send_cmd, send_idx)
            assert data == recv_data
