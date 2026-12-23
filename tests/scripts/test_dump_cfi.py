from argparse import Namespace
import runpy

from luxtronik.scripts.dump_cfi import dump_all
import luxtronik.scripts.dump_cfi as dump_cfi
from luxtronik.fake import LuxtronikFake, create_fake_cfi
from tests.scripts.common import FakeParser, prepare

TEST_HOST = "host"


class TestDumpCfi:

    def test_dump_all(self, capsys):
        fake = LuxtronikFake()

        field_name = "ID_WEB_Temperatur_TA"
        value = 99.9
        fake[TEST_HOST].fake_data.calculations.set_user(field_name, value)

        # Perform the test using the Luxtronik class
        client = fake.create(TEST_HOST)
        dump_all(client)

        assert (
                f"Name: {field_name:<60} "
                "Type: Celsius              "
                f"Value: {value}"
            ) in capsys.readouterr().out

    def test_dump_cfi_entry_point(self, monkeypatch, capsys):
        fake = prepare(monkeypatch, dump_cfi, TEST_HOST, 1234)

        field_name = "ID_WEB_Temperatur_TBW"
        value = 9.0
        fake[TEST_HOST].fake_data.calculations.set_user(field_name, value)

        dump_cfi.dump_cfi()

        assert (
                f"Name: {field_name:<60} "
                "Type: Celsius              "
                f"Value: {value}"
            ) in capsys.readouterr().out

    def test_dump_cfi_main_guard(self, monkeypatch):
        args = Namespace(ip="192.0.2.3", port="5678")

        monkeypatch.setattr(
            "luxtronik.scripts.create_default_args_parser",
            lambda *a, **kw: FakeParser(args),
        )
        monkeypatch.setattr(
            "luxtronik.cfi.create_cfi_via_socket",
            lambda host, port: create_fake_cfi(host, port),
        )

        runpy.run_path(dump_cfi.__file__, run_name="__main__")
