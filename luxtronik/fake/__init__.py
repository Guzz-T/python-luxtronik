
"""Fake transports, data, and helpers for testing Luxtronik interfaces."""

from luxtronik.version import LUXTRONIK_VERSION_DETECT

from luxtronik.fake.fake_data import LuxtronikFakeRawData # noqa: F401
from luxtronik.fake.fake_env import LuxtronikFakeEnvironment
from luxtronik.fake.fake_errors import LuxtronikFakeErrors # noqa: F401
from luxtronik.fake.fake_heatpump import LuxtronikFakeHeatPump # noqa: F401
from luxtronik.fake.fake_interface import create_fake_cfi, create_fake_shi, create_fake_lux, create_fake # noqa: F401
from luxtronik.fake.fake_mocks import apply_socket_mock, apply_modbus_mock, apply_mocks # noqa: F401
from luxtronik.fake.fake_modbus import LuxtronikFakeModbusInterface # noqa: F401
from luxtronik.fake.fake_socket import LuxtronikFakeSocketInterface # noqa: F401
from luxtronik.fake.fake_transmissions import LuxtronikFakeTransmissions # noqa: F401


class LuxtronikFake(LuxtronikFakeEnvironment):
    """Manage fake heat pumps and create fake Luxtronik interfaces."""

    @classmethod
    def patch_global(cls, pytest, scope="module", hosts=None):
        """
        Create an autouse pytest fixture that patches both transports.

        Args:
            pytest: Pytest module used to create a fixture and MonkeyPatch.
            scope (str): Fixture scope, such as ``class`` or ``module``.
            hosts (str | list[str] | None): Hosts for the fake environment.

        Returns:
            Fixture: Autouse fixture that patches the transports and exposes
                this fake environment as ``self.fake`` for test classes.
        """
        obj = cls(hosts)

        @pytest.fixture(scope=scope, autouse=True, name="fake_global")
        @classmethod
        def luxtronik_fake_fixture(fixture_cls, request):
            monkeypatch = pytest.MonkeyPatch()
            request.addfinalizer(monkeypatch.undo)
            apply_mocks(monkeypatch, obj)
            fixture_cls.fake = obj
            return obj

        return luxtronik_fake_fixture

    @classmethod
    def patch_local(cls, monkeypatch, hosts=None):
        """
        Patch both real transport constructors for the current test scope.

        Args:
            monkeypatch: Pytest monkeypatch fixture or compatible object.
            hosts (str | list[str] | None): Hosts for which to create fake
                heat pumps initially.

        Returns:
            LuxtronikFake: The fake environment used by the patched transports.
        """
        obj = cls(hosts)
        apply_mocks(monkeypatch, obj)
        return obj

    def create(self, host, safe=True, version=LUXTRONIK_VERSION_DETECT):
        """
        Create a high-level fake Luxtronik interface for a host.

        Args:
            host (str): Host identifier for the fake heat pump.
            safe (bool): Whether unsafe writes should be prevented.
            version: Firmware version passed to the fake interfaces.

        Returns:
            Luxtronik: High-level interface backed by this environment's fake
                heat pump.
        """
        heatpump = self[host]
        return create_fake(host, safe=safe, version=version, heatpump=heatpump)
