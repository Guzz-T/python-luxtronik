from argparse import Namespace
import runpy

from luxtronik.scripts.dump_shi import dump_all
import luxtronik.scripts.dump_shi as dump_shi
from luxtronik.fake import LuxtronikFake, create_fake_shi
from tests.scripts.common import FakeParser, prepare

TEST_HOST = "host"


class TestDumpShi:

    def test_dump_all(self, capsys):
        fake = LuxtronikFake()

        field_name = "flow_line_temp"
        value = 77.7
        fake[TEST_HOST].fake_data.inputs.set_user(field_name, value)

        # Perform the test using the Luxtronik class
        client = fake.create(TEST_HOST)
        dump_all(client)

        assert (
                f"Name: {field_name:<60} "
                "Type: CelsiusUInt16        "
                f"Value: {value}"
            ) in capsys.readouterr().out

    def test_dump_shi_entry_point(self, monkeypatch, capsys):
        fake = prepare(monkeypatch, dump_shi, TEST_HOST, 1234)

        field_name = "room_temperature"
        value = -10.0
        fake[TEST_HOST].fake_data.inputs.set_user(field_name, value)

        dump_shi.dump_shi()

        assert (
                f"Name: {field_name:<60} "
                "Type: CelsiusInt16         "
                f"Value: {value}"
            ) in capsys.readouterr().out

    def test_dump_shi_main_guard(self, monkeypatch):
        args = Namespace(ip="192.0.2.4", port="5678")

        monkeypatch.setattr(
            "luxtronik.scripts.create_default_args_parser",
            lambda *a, **kw: FakeParser(args),
        )
        monkeypatch.setattr(
            "luxtronik.shi.create_shi_via_modbus",
            lambda host, port: create_fake_shi(host, port),
        )
        runpy.run_path(dump_shi.__file__, run_name="__main__")
