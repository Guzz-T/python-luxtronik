import importlib
import sys
from types import SimpleNamespace

import luxtronik.scripts.update_screen as update_screen


def test_windows_keyboard_paths(monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")
    keys = iter([b"q", b"\xe0", b"H"])
    fake_msvcrt = SimpleNamespace(
        kbhit=lambda: True,
        getch=lambda: next(keys),
    )
    monkeypatch.setitem(sys.modules, "msvcrt", fake_msvcrt)
    module = importlib.reload(update_screen)

    assert module.UpdateScreen.init_key(None) is None
    assert module.UpdateScreen.finalize_key(None) is None

    screen = module.UpdateScreen.__new__(module.UpdateScreen)
    assert screen.get_key() == "q"

    monkeypatch.setattr(fake_msvcrt, "kbhit", lambda: False)
    assert screen.get_key() is None

    monkeypatch.setattr(fake_msvcrt, "kbhit", lambda: True)
    fake_keys = iter([b"\xe0", b"P"])
    monkeypatch.setattr(fake_msvcrt, "getch", lambda: next(fake_keys))
    assert screen.get_key() == "down"

    fake_keys = iter([b"\xe0", b"H"])
    monkeypatch.setattr(fake_msvcrt, "getch", lambda: next(fake_keys))
    assert screen.get_key() == "up"


def test_windows_keyboard_exception(monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")
    fake_msvcrt = SimpleNamespace(
        kbhit=lambda: (_ for _ in ()).throw(Exception("error")),
    )
    monkeypatch.setitem(sys.modules, "msvcrt", fake_msvcrt)
    module = importlib.reload(update_screen)
    screen = module.UpdateScreen.__new__(module.UpdateScreen)

    assert screen.get_key() is None


def test_unix_keyboard_paths(monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    fake_select = SimpleNamespace(select=lambda *args: ([sys.stdin], [], []))
    fake_termios = SimpleNamespace(
        tcgetattr=lambda fd: "settings",
        tcsetattr=lambda *args: None,
        TCSADRAIN=1,
    )
    fake_tty = SimpleNamespace(setcbreak=lambda fd: None)
    monkeypatch.setitem(sys.modules, "select", fake_select)
    monkeypatch.setitem(sys.modules, "termios", fake_termios)
    monkeypatch.setitem(sys.modules, "tty", fake_tty)
    fake_stdin = SimpleNamespace(
        fileno=lambda: 0,
        read=lambda count: "\x1b[B",
    )
    monkeypatch.setattr(sys, "stdin", fake_stdin)
    module = importlib.reload(update_screen)

    screen = module.UpdateScreen.__new__(module.UpdateScreen)
    screen._fd = 0
    screen._old_settings = "settings"

    screen.init_key()
    assert screen._old_settings == "settings"

    monkeypatch.setattr(sys.stdin, "read", lambda count: "\x1b[B", raising=False)
    assert screen.get_key() == "down"
    monkeypatch.setattr(sys.stdin, "read", lambda count: "\x1b[A", raising=False)
    assert screen.get_key() == "up"
    screen.finalize_key()


def test_unix_keyboard_no_input_and_exception(monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    fake_select = SimpleNamespace(select=lambda *args: ([], [], []))
    fake_termios = SimpleNamespace(
        tcgetattr=lambda fd: "settings",
        tcsetattr=lambda *args: None,
        TCSADRAIN=1,
    )
    fake_tty = SimpleNamespace(setcbreak=lambda fd: None)
    monkeypatch.setitem(sys.modules, "select", fake_select)
    monkeypatch.setitem(sys.modules, "termios", fake_termios)
    monkeypatch.setitem(sys.modules, "tty", fake_tty)
    fake_stdin = SimpleNamespace(
        fileno=lambda: 0,
        read=lambda count: "",
    )
    monkeypatch.setattr(sys, "stdin", fake_stdin)
    module = importlib.reload(update_screen)

    screen = module.UpdateScreen.__new__(module.UpdateScreen)
    screen._fd = 0
    screen._old_settings = "settings"
    assert screen.get_key() is None

    monkeypatch.setattr(fake_select, "select", lambda *args: (_ for _ in ()).throw(Exception("error")))
    assert screen.get_key() is None


def test_screen_rendering_and_key_navigation(monkeypatch, capsys):
    monkeypatch.setattr(sys, "platform", "win32")
    fake_msvcrt = SimpleNamespace(kbhit=lambda: False, getch=lambda: b"")
    monkeypatch.setitem(sys.modules, "msvcrt", fake_msvcrt)
    module = importlib.reload(update_screen)
    monkeypatch.setattr(module.shutil, "get_terminal_size", lambda: (40, 10))
    monkeypatch.setattr(module.os, "system", lambda command: 0)

    screen = module.UpdateScreen(100)
    screen.write("line")
    screen.clear()
    screen.write("visible")
    screen.update()
    output = capsys.readouterr().out
    assert "visible" in output
    assert "Offset: 0" in output

    assert screen.on_key_press("q")
    assert not screen.on_key_press("down")
    assert not screen.on_key_press("up")

    screen.reset()
    monkeypatch.setattr(screen, "get_key", lambda: "q")
    assert screen.process_keys(2) is True
    screen._safe_up(20)
