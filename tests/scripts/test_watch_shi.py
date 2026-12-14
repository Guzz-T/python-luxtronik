import runpy
import sys
from unittest.mock import patch

from luxtronik.scripts.watch_shi import dump_all, dump_repeated
import luxtronik.scripts.watch_shi as watch_shi
from luxtronik.shi import LuxtronikSmartHomeData
from tests.fake import FakeShiInterface, FakeScreen


class TestWatchShi:

    def test_dump_all(self):
        client = FakeShiInterface.for_script_test()
        changes = {}
        prev_data = LuxtronikSmartHomeData()
        this_data = LuxtronikSmartHomeData()
        screen = FakeScreen()

        # It is sufficient if no exception occurs.
        dump_all(screen, client, changes, prev_data, this_data)

    def test_dump_repeated_stops_on_quit(self):
        client = FakeShiInterface.for_script_test()
        client.read = lambda data=None: data if data is not None else LuxtronikSmartHomeData()
        client.create_data = lambda safe=True: LuxtronikSmartHomeData()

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

        with patch("luxtronik.scripts.watch_shi.UpdateScreen", return_value=Screen()):
            dump_repeated(client)

    def test_dump_repeated_reset_before_next_iteration(self):
        client = FakeShiInterface.for_script_test()
        client.read = lambda data=None: data if data is not None else LuxtronikSmartHomeData()
        client.create_data = lambda safe=True: LuxtronikSmartHomeData()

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

        with patch("luxtronik.scripts.watch_shi.UpdateScreen", return_value=Screen()):
            dump_repeated(client)

    def test_watch_shi_entry_point(self):
        args = type("Args", (), {"ip": "host", "port": 1234})()

        class Parser:
            def parse_args(self):
                return args

        with patch(
            "luxtronik.scripts.watch_shi.create_default_args_parser",
            return_value=Parser(),
        ), patch(
            "luxtronik.scripts.watch_shi.create_modbus_tcp",
            return_value=object(),
        ), patch(
            "luxtronik.scripts.watch_shi.dump_repeated",
        ):
            watch_shi.watch_shi()

    def test_watch_shi_main_guard(self, monkeypatch):
        args = type("Args", (), {"ip": "host", "port": 1234})()

        class Parser:
            def parse_args(self):
                return args

        client = FakeShiInterface.for_script_test()
        client.read = lambda data=None: data if data is not None else LuxtronikSmartHomeData()
        client.create_data = lambda safe=True: LuxtronikSmartHomeData()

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

        monkeypatch.setattr(sys, "argv", ["watch_shi"])
        with patch("luxtronik.scripts.create_default_args_parser", return_value=Parser()), patch(
            "luxtronik.shi.create_modbus_tcp",
            return_value=client,
        ), patch(
            "luxtronik.scripts.update_screen.UpdateScreen",
            return_value=Screen(),
        ):
            runpy.run_path(watch_shi.__file__, run_name="__main__")
