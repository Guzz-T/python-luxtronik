"""Test suite for the socket interaction of LuxtronikConfigInterface and Luxtronik"""

import unittest.mock as mock
import socket

from luxtronik import (
    Luxtronik,
    LuxtronikData,
    LuxtronikConfigInterface,
    Parameters,
    Calculations,
    Visibilities,
)
from luxtronik.cfi.socket import LuxtronikSocketRawInterface
from luxtronik.collections import integrate_data
from tests.fake import (
    fake_create_connection,
    fake_parameter_value,
    fake_calculation_value,
    fake_visibility_value,
    FakeSocket,
    FakeModbus,
)


@mock.patch("socket.create_connection", fake_create_connection)
@mock.patch("luxtronik.LuxtronikModbusTcpInterface", FakeModbus)
class TestSocketInteraction:

    def check_luxtronik_data(self, lux, check_for_true=True):
        cp = self.check_data_vector(lux.parameters)
        cc = self.check_data_vector(lux.calculations)
        cv = self.check_data_vector(lux.visibilities)
        if check_for_true:
            return cp and cc and cv
        else:
            return not cp and not cc and not cv

    def check_data_vector(self, data_vector):
        if type(data_vector) is Parameters:
            fct = fake_parameter_value
        elif type(data_vector) is Calculations:
            fct = fake_calculation_value
        elif type(data_vector) is Visibilities:
            fct = fake_visibility_value
        for d, f in data_vector.items():
            # get raw data
            raw = [fct(idx) for idx in range(d.index, d.index + d.count)]
            temp_field = d.create_field()
            integrate_data(d, temp_field, raw, 32, 0)
            if f.raw != temp_field.raw:
                return False
        return True

    def clear_luxtronik_data(self, lux):
        self.clear_data_vector(lux.parameters)
        self.clear_data_vector(lux.calculations)
        self.clear_data_vector(lux.visibilities)

    def clear_data_vector(self, data_vector):
        for d, f in data_vector.items():
            f.raw = 0

    def test_luxtronik_socket_interface(self):
        host = "my_heatpump"
        port = 4711

        sock = LuxtronikSocketRawInterface(host, port)
        lux = LuxtronikConfigInterface(sock)

        # Read parameters
        p = lux.read_parameters()
        s = FakeSocket.last_instance
        assert type(p) is Parameters
        assert len(s._buffer) == 0
        assert self.check_data_vector(p)

        self.clear_data_vector(p)
        assert not self.check_data_vector(p)

        # Read calculations
        c = lux.read_calculations()
        s = FakeSocket.last_instance
        assert type(c) is Calculations
        assert len(s._buffer) == 0
        assert self.check_data_vector(c)

        self.clear_data_vector(c)
        assert not self.check_data_vector(c)

        # Read visibilities
        v = lux.read_visibilities()
        s = FakeSocket.last_instance
        assert type(v) is Visibilities
        assert len(s._buffer) == 0
        assert self.check_data_vector(v)

        self.clear_data_vector(v)
        assert not self.check_data_vector(v)

        # Now, for the read() routine
        data = lux.read()
        assert isinstance(data, LuxtronikData)
        s = FakeSocket.last_instance
        assert len(s._buffer) == 0
        assert self.check_luxtronik_data(data)

        # Finally, writing
        p = Parameters()
        p[1].raw = 100
        p[1].write_pending = True
        p[2].raw = 200
        p[2].write_pending = True
        success = lux.write_parameters(p)
        assert success is True
        s = FakeSocket.last_instance
        assert s.written_values[1] == 100
        assert s.written_values[2] == 200
        assert not p[1].write_pending
        assert not p[2].write_pending

        invalid_parameters = Parameters()
        invalid_parameters[1].raw = "invalid"
        invalid_parameters[1].write_pending = True
        success = lux.write_parameters(invalid_parameters)
        assert success is False
        assert invalid_parameters[1].write_pending is False

        success = lux.write_parameters(None)
        assert success is False
        success = lux.write(None)
        assert success is False

        d = LuxtronikData()
        p = d.parameters
        p[3].raw = 300
        p[3].write_pending = True
        p[4].raw = "test"
        p[4].write_pending = True
        d = lux.write_and_read(d, d)
        assert isinstance(d, LuxtronikData)
        s = FakeSocket.last_instance
        assert s.written_values[3] == 300
        # Make sure that the non-int value is not written:
        assert 4 not in s.written_values
        assert not p[3].write_pending
        assert not p[4].write_pending
        assert self.check_luxtronik_data(d)

        idx = 74
        result = lux.write_parameter(idx) # error, no value
        s = FakeSocket.last_instance
        assert not result
        assert len(s.written_values) == 0
        result = lux.write_parameter(idx, 'foo') # error, non-integer value
        s = FakeSocket.last_instance
        assert not result
        assert len(s.written_values) == 0
        result = lux.write_parameter(idx, 89) # value in user format
        s = FakeSocket.last_instance
        assert result
        assert s.written_values[74] == 890
        result = lux.write_parameter(9999999, 1) # error, index not found
        s = FakeSocket.last_instance
        assert not result
        assert len(s.written_values) == 0
        result = lux.write_parameter(9999999, 1, False) # error, index not found, but not safe
        s = FakeSocket.last_instance
        assert result
        assert s.written_values[9999999] == 1

        name = 'ID_Einst_BWS_Hyst_akt'
        result = lux.write_parameter(name, 98) # value in user format
        s = FakeSocket.last_instance
        assert result
        assert s.written_values[74] == 980
        result = lux.write_parameter('foo', 1) # error, name not found
        s = FakeSocket.last_instance
        assert not result
        assert len(s.written_values) == 0

        p = Parameters()[74]
        p.raw = 77
        p.write_pending = True
        result = lux.write_parameter(p)
        s = FakeSocket.last_instance
        assert result
        assert s.written_values[74] == 77
        assert not p.write_pending
        p.write_pending = True
        result = lux.write_parameter(p, 66)
        s = FakeSocket.last_instance
        assert result
        assert s.written_values[74] == 660 # value in user format
        assert not p.write_pending
        p.raw = 'bar'
        p.write_pending = True
        result = lux.write_parameter(p) # Value invalid
        s = FakeSocket.last_instance
        assert not result
        assert len(s.written_values) == 0
        assert not p.write_pending # reset of invalid values

        d = Parameters()[74]
        result = lux.write_parameter(d) # error, no value
        s = FakeSocket.last_instance
        assert not result
        assert len(s.written_values) == 0
        result = lux.write_parameter(d, 55)
        s = FakeSocket.last_instance
        assert result
        assert s.written_values[74] == 550 # value in user format

        # erroneous read
        FakeSocket.force_recv_result = b''

        p = lux.read_parameters()
        assert isinstance(p, Parameters)

        FakeSocket.force_recv_result = None

    def test_luxtronik(self):
        host = "my_heatpump"
        port = 4711

        lux = Luxtronik(host, port)
        assert self.check_luxtronik_data(lux)

        self.clear_luxtronik_data(lux)

        assert self.check_luxtronik_data(lux, False)

        ##########################
        # Test the read routines #
        ##########################
        lux.read_parameters()
        assert self.check_data_vector(lux.parameters)

        lux.read_calculations()
        assert self.check_data_vector(lux.calculations)

        lux.read_visibilities()
        assert self.check_data_vector(lux.visibilities)

        self.clear_luxtronik_data(lux)

        ##########################
        # Test the write routine #
        ##########################
        lux.parameters[1].raw = 500
        lux.parameters[1].write_pending = True
        lux.write()
        s = FakeSocket.last_instance
        assert s.written_values[1] == 500

        p = Parameters()
        p[2].raw = 501
        p[2].write_pending = True
        lux.write(p)
        s = FakeSocket.last_instance
        assert s.written_values[2] == 501

        # lux.write() and lux.write(p) should not read:
        assert self.check_luxtronik_data(lux, False)

        ###################################
        # Test the write_and_read routine #
        ###################################
        lux.parameters[3].raw = 502
        lux.parameters[3].write_pending = True
        lux.write_and_read()
        # Currently write_and_read triggers two separate connections/operations
        s = FakeSocket.prev_instance
        assert s.written_values[3] == 502

        # Now, the values should be read
        assert self.check_luxtronik_data(lux)

        self.clear_luxtronik_data(lux)

        p[4].raw = 503
        p[4].write_pending = True
        lux.write_and_read(p)
        # Currently write_and_read triggers two separate connections/operations
        s = FakeSocket.prev_instance
        assert s.written_values[4] == 503

        # Now, the values should be read
        assert self.check_luxtronik_data(lux)

    def test_connect(self):
        host = "my_heatpump"
        port = 4711
        sock = LuxtronikSocketRawInterface(host, port)
        lux = LuxtronikConfigInterface(sock)

        p = lux.read_parameters()
        assert isinstance(p, Parameters)

        FakeSocket.create_connection_exception = socket.gaierror

        p = lux.read_parameters()
        assert isinstance(p, Parameters)

        FakeSocket.create_connection_exception = socket.timeout

        p = lux.read_parameters()
        assert isinstance(p, Parameters)

        FakeSocket.create_connection_exception = ConnectionRefusedError

        p = lux.read_parameters()
        assert isinstance(p, Parameters)

        FakeSocket.create_connection_exception = OSError

        p = lux.read_parameters()
        assert isinstance(p, Parameters)

        success = lux.write_parameter(74, 89)
        assert success is False

        FakeSocket.create_connection_exception = ValueError

        p = lux.read_parameters()
        assert isinstance(p, Parameters)

        FakeSocket.create_connection_exception = None
