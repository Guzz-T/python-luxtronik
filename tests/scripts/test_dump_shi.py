import runpy
import sys
from unittest.mock import patch

from luxtronik.scripts.dump_shi import dump_all
import luxtronik.scripts.dump_shi as dump_shi
from tests.fake import FakeShiInterface


class TestDumpShi:

    def test_dump_all(self):
        client = FakeShiInterface.for_script_test()

        # It is sufficient if no exception occurs.
        dump_all(client)

    def test_dump_shi_entry_point(self):
        args = type("Args", (), {"ip": "host", "port": 1234})()

        class Parser:
            def parse_args(self):
                return args

        with patch(
            "luxtronik.scripts.dump_shi.create_default_args_parser",
            return_value=Parser(),
        ), patch(
            "luxtronik.scripts.dump_shi.create_modbus_tcp",
            return_value=object(),
        ), patch(
            "luxtronik.scripts.dump_shi.dump_all",
        ):
            dump_shi.dump_shi()

    def test_dump_shi_main_guard(self, monkeypatch):
        args = type("Args", (), {"ip": "host", "port": 1234})()

        class Parser:
            def parse_args(self):
                return args

        monkeypatch.setattr(sys, "argv", ["dump_shi"])
        with patch("luxtronik.scripts.create_default_args_parser", return_value=Parser()), patch(
            "luxtronik.shi.create_modbus_tcp",
            return_value=FakeShiInterface.for_script_test(),
        ):
            runpy.run_path(dump_shi.__file__, run_name="__main__")
