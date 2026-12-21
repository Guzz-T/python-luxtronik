from luxtronik import LuxtronikConfigInterface, Calculations, Parameters, Visibilities
from luxtronik.cfi.socket import LuxtronikSocketRawInterface

class FakeSocketRawInterface(LuxtronikSocketRawInterface):
    read_result = [0, 1]
    write_result = True

    def with_lock_and_connect(self, func, *args, **kwargs):
        return func(*args, **kwargs)

    def write_raw(self, cmd: int, index: int, value: int):
        if isinstance(self.write_result, Exception):
            raise self.write_result
        return self.write_result

    def read_raw(self, cmd, index=0):
        if isinstance(self.read_result, Exception):
            raise self.read_result
        return self.read_result


class FakeSocketInterface(LuxtronikConfigInterface):

    write_counter = 0
    read_counter = 0

    @classmethod
    def reset(cls):
        FakeSocketInterface.write_counter = 0
        FakeSocketInterface.read_counter = 0

    def read(self, read_data):
        FakeSocketInterface.read_parameters(self, read_data.parameters)
        FakeSocketInterface.read_visibilities(self, read_data.visibilities)
        FakeSocketInterface.read_calculations(self, read_data.calculations)
        return read_data

    def read_parameters(self, parameters=None):
        if parameters is None:
            parameters = Parameters()
        parameters.get(0).raw = 2
        FakeSocketInterface.read_counter += 1
        return parameters

    def read_visibilities(self, visibilities=None):
        if visibilities is None:
            visibilities = Visibilities()
        visibilities.get(0).raw = 4
        FakeSocketInterface.read_counter += 1
        return visibilities

    def read_calculations(self, calculations=None):
        if calculations is None:
            calculations = Calculations()
        calculations.get(0).raw = 6
        FakeSocketInterface.read_counter += 1
        return calculations

    def write(self, write_data):
        FakeSocketInterface.write_counter += 1
        return True

    def write_parameters(self, parameters):
        FakeSocketInterface.write_counter += 1
        return True

    def write_and_read(self, write_data, read_data=None):
        FakeSocketInterface.write_counter += 1
        return self.read(read_data)
