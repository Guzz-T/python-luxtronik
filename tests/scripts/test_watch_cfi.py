import runpy
import sys
from unittest.mock import patch

from luxtronik.scripts.watch_cfi import dump_all, dump_repeated
import luxtronik.scripts.watch_cfi as watch_cfi
from luxtronik import LuxtronikData
from tests.fake import FakeSocketInterface, FakeSocketRawInterface, FakeScreen


class TestWatchCfi:

    def test_dump_all(self):
        sock = FakeSocketRawInterface("host", 0)
        client = FakeSocketInterface(sock)
        changes = {}
        prev_data = LuxtronikData()
        this_data = LuxtronikData()
        screen = FakeScreen()

        # It is sufficient if no exception occurs.
        dump_all(screen, client, changes, prev_data, this_data)

    def test_dump_repeated_stops_on_quit(self):
        sock = FakeSocketRawInterface("host", 0)
        client = FakeSocketInterface(sock)
        client.read = lambda read_data=None: read_data if read_data is not None else LuxtronikData()

        class Screen:
            def clear(self):
                pass

            def get_visible_size(self):
                return 80, 24

            def write(self, text):
                pass

            def update(self):
                pass

            def process_keys(self, count):
                return True

            def reset(self):
                pass

        with patch("luxtronik.scripts.watch_cfi.UpdateScreen", return_value=Screen()):
            dump_repeated(client)

    def test_dump_repeated_reset_before_next_iteration(self):
        sock = FakeSocketRawInterface("host", 0)
        client = FakeSocketInterface(sock)
        client.read = lambda read_data=None: read_data if read_data is not None else LuxtronikData()

        class Screen:
            calls = 0

            def clear(self):
                pass

            def get_visible_size(self):
                return 80, 24

            def write(self, text):
                pass

            def update(self):
                pass

            def process_keys(self, count):
                Screen.calls += 1
                return Screen.calls > 1

            def reset(self):
                pass

        with patch("luxtronik.scripts.watch_cfi.UpdateScreen", return_value=Screen()):
            dump_repeated(client)

    def test_watch_cfi_entry_point(self):
        args = type("Args", (), {"ip": "host", "port": 1234})()

        class Parser:
            def parse_args(self):
                return args

        with patch(
            "luxtronik.scripts.watch_cfi.create_default_args_parser",
            return_value=Parser(),
        ), patch(
            "luxtronik.scripts.watch_cfi.LuxtronikConfigInterface",
            return_value=object(),
        ), patch(
            "luxtronik.scripts.watch_cfi.dump_repeated",
        ):
            watch_cfi.watch_cfi()

    def test_watch_cfi_main_guard(self, monkeypatch):
        args = type("Args", (), {"ip": "host", "port": 1234})()

        class Parser:
            def parse_args(self):
                return args

        sock = FakeSocketRawInterface("host", 0)
        client = FakeSocketInterface(sock)
        client.read = lambda read_data=None: read_data if read_data is not None else LuxtronikData()

        class Screen:
            def clear(self):
                pass
            def get_visible_size(self):
                return 80, 24
            def write(self, text):
                pass
            def update(self):
                pass
            def process_keys(self, count):
                return True
            def reset(self):
                pass

        monkeypatch.setattr(sys, "argv", ["watch_cfi"])
        with patch("luxtronik.scripts.create_default_args_parser", return_value=Parser()), patch(
            "luxtronik.LuxtronikConfigInterface",
            return_value=client,
        ), patch(
            "luxtronik.scripts.update_screen.UpdateScreen",
            return_value=Screen(),
        ):
            runpy.run_path(watch_cfi.__file__, run_name="__main__")
