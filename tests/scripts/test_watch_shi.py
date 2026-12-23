from argparse import Namespace
import runpy

from luxtronik.scripts.watch_shi import dump_all, dump_repeated
import luxtronik.scripts.watch_shi as watch_shi
from luxtronik.shi import create_shi_via_modbus
from luxtronik.fake import LuxtronikFake, create_fake_shi
from tests.fake import FakeScreen
from tests.scripts.common import FakeParser, prepare

TEST_HOST = "host"


class TestWatchShi:

    def test_dump_all(self, capsys):
        fake = LuxtronikFake()

        field_name = "outside_temp"
        prev_value = 20.1
        fake[TEST_HOST].fake_data.inputs.set_user(field_name, prev_value)

        # Perform the test using the LuxtronikInterface class
        lux = fake.create(TEST_HOST)
        client = lux.interface

        prev_data = client.read()
        this_data = client.create_data()
        changes = {}
        screen = FakeScreen()

        dump_all(screen, client, changes, prev_data, this_data)

        new_value = 19.9
        fake[TEST_HOST].fake_data.inputs.set_user(field_name, new_value)

        dump_all(screen, client, changes, prev_data, this_data)

        assert (
                f"Name: {field_name:<60} "
                f"Value: {prev_value}"
                f" -> {new_value}"
            ) in capsys.readouterr().out

    def test_dump_repeated_stops_on_quit(self, monkeypatch):
        LuxtronikFake.patch_local(monkeypatch)
        client = create_shi_via_modbus("host", 0)

        monkeypatch.setattr(watch_shi, "UpdateScreen", FakeScreen)
        FakeScreen.num_calls = 0
        FakeScreen.num_calls_to_quit = 1
        dump_repeated(client)

        assert FakeScreen.num_calls == 1

    def test_dump_repeated_iteration(self, monkeypatch):
        LuxtronikFake.patch_local(monkeypatch)
        client = create_shi_via_modbus("host", 0)

        monkeypatch.setattr(watch_shi, "UpdateScreen", FakeScreen)
        FakeScreen.num_calls = 0
        FakeScreen.num_calls_to_quit = 3
        dump_repeated(client)

        assert FakeScreen.num_calls == 3

    def test_watch_shi_entry_point(self, monkeypatch):
        prepare(monkeypatch, watch_shi, TEST_HOST, 1234)

        monkeypatch.setattr(
            watch_shi,
            "dump_repeated",
            lambda client: None,
        )

        watch_shi.watch_shi()

    def test_watch_shi_main_guard(self, monkeypatch):
        args = Namespace(ip="192.0.2.3", port="5678")

        monkeypatch.setattr(
            "luxtronik.scripts.create_default_args_parser",
            lambda *a, **kw: FakeParser(args),
        )
        monkeypatch.setattr(
            "luxtronik.scripts.get_port_from_ip_string",
            lambda args, default: 1502,
        )
        monkeypatch.setattr(
            "luxtronik.scripts.update_screen.UpdateScreen",
            FakeScreen
        )
        monkeypatch.setattr(
            "luxtronik.shi.create_shi_via_modbus",
            lambda host, port: create_fake_shi(host, port),
        )

        FakeScreen.num_calls = 0
        FakeScreen.num_calls_to_quit = 1
        runpy.run_path(watch_shi.__file__, run_name="__main__")

        assert FakeScreen.num_calls == 1
