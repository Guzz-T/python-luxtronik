from luxtronik import LuxtronikSocketInterface, Calculations, Parameters, Visibilities


class FakeSocketInterface(LuxtronikSocketInterface):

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
