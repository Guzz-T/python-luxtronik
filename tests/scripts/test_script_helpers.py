from argparse import Namespace
from types import SimpleNamespace

import luxtronik.scripts as scripts


class DummyField:
    name = "Temperature"
    index = 7

    def __str__(self):
        return "21.5"


class DummyDefinition:
    index = 7
    name = "Temperature"


class DummyVector:
    name = "Parameter"
    data = {DummyDefinition(): DummyField()}


class DummyScreen:
    def __init__(self):
        self.lines = []

    def get_visible_size(self):
        return 80, 24

    def write(self, text):
        self.lines.append(text)


def test_create_default_args_parser_with_and_without_port():
    with_port = scripts.create_default_args_parser("test", 1234)
    assert with_port.parse_args(["host"]) .port == 1234

    without_port = scripts.create_default_args_parser("test", 1234, False)
    args = without_port.parse_args(["host"])
    assert args.ip == "host"
    assert not hasattr(args, "port")


def test_get_port_from_ip_string():
    assert scripts.get_port_from_ip_string(Namespace(ip="host"), 1234) == 1234
    assert scripts.get_port_from_ip_string(Namespace(ip="host:5678"), 1234) == 5678


def test_dump_and_watch_helpers(capsys):
    scripts.print_dump_header("Test")
    scripts.print_dump_row(7, DummyField())
    vector = DummyVector()
    scripts.dump_fields(vector)
    assert "Name: Temperature" in capsys.readouterr().out

    screen = DummyScreen()
    scripts.print_watch_header(screen, "Watch")
    assert len(screen.lines) == 3


def test_get_watch_row_and_update_changes():
    prev_field = SimpleNamespace(name="Temperature", raw=20)
    this_field = SimpleNamespace(name="Temperature", raw=21)
    definition = DummyDefinition()
    vector = SimpleNamespace(
        name="Parameter",
        data={definition: this_field},
        get=lambda name: prev_field,
    )
    vector.get = lambda name: prev_field

    row = scripts.get_watch_row("Parm", 7, prev_field, this_field)
    assert " -> " in row

    unchanged_row = scripts.get_watch_row("Parm", 7, prev_field, None)
    assert " -> " not in unchanged_row

    changes = {}
    scripts.update_changes(changes, vector, vector)
    assert "Para_00007" in changes

    prev_vector = SimpleNamespace(name="Parameter", data={definition: prev_field}, get=lambda name: prev_field)
    scripts.update_changes(changes, prev_vector, vector)
    assert changes["Para_00007"]

    changes["Param_00007"] = "old"
    scripts.update_changes(changes, vector, prev_vector)
    assert "Param_00007" in changes


def test_try_text_to_number_all_conversion_paths():
    assert scripts.try_text_to_number("unknown") == "unknown"
    assert scripts.try_text_to_number("12.5") == 12.5
    assert scripts.try_text_to_number("42") == 42
