import runpy
import sys
from unittest.mock import patch

from luxtronik.scripts.dump_cfi import dump_all
import luxtronik.scripts.dump_cfi as dump_cfi
from tests.fake import FakeLuxtronik


class TestDumpCfi:

    def test_dump_all(self):
        client = FakeLuxtronik()

        # It is sufficient if no exception occurs.
        dump_all(client)

    def test_dump_cfi_entry_point(self):
        args = type("Args", (), {"ip": "host", "port": 1234})()

        class Parser:
            def parse_args(self):
                return args

        with patch(
            "luxtronik.scripts.dump_cfi.create_default_args_parser",
            return_value=Parser(),
        ), patch(
            "luxtronik.scripts.dump_cfi.Luxtronik",
            return_value=object(),
        ), patch(
            "luxtronik.scripts.dump_cfi.dump_all",
        ):
            dump_cfi.dump_cfi()

    def test_dump_cfi_main_guard(self, monkeypatch):
        args = type("Args", (), {"ip": "host", "port": 1234})()

        class Parser:
            def parse_args(self):
                return args

        monkeypatch.setattr(sys, "argv", ["dump_cfi"])
        with patch("luxtronik.scripts.create_default_args_parser", return_value=Parser()), patch(
            "luxtronik.Luxtronik",
            return_value=FakeLuxtronik(),
        ):
            runpy.run_path(dump_cfi.__file__, run_name="__main__")
