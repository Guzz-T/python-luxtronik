
"""Factory functions for creating fake Luxtronik interfaces."""

from luxtronik import Luxtronik, LuxtronikInterface
from luxtronik.cfi import LuxtronikSocketInterface
from luxtronik.shi import LuxtronikSmartHomeInterface
from luxtronik.version import LUXTRONIK_VERSION_DETECT
from luxtronik.fake.fake_heatpump import LuxtronikFakeHeatPump
from luxtronik.fake.fake_modbus import LuxtronikFakeModbusInterface
from luxtronik.fake.fake_socket import LuxtronikFakeSocketRawInterface


def create_fake_cfi(host, heatpump=None, version=LUXTRONIK_VERSION_DETECT):
    """
    Create a fake config interface for a host.

    Args:
        host (str): Host identifier for the fake interface.
        heatpump (LuxtronikFakeHeatPump | None): Shared fake state to use.
            A new fake heat pump is created when omitted.
        version: Firmware version passed to the CFI interface constructor.

    Returns:
        LuxtronikSocketInterface: Config interface backed by fake data.
    """
    if heatpump is None:
        heatpump = LuxtronikFakeHeatPump(host)
    fake_socket = LuxtronikFakeSocketRawInterface(host, 1, heatpump)
    interface = LuxtronikSocketInterface(fake_socket, version)
    interface.fake_data = heatpump.fake_data
    interface.fake_errors = heatpump.fake_errors.socket
    return interface


def create_fake_shi(host, heatpump=None, version=LUXTRONIK_VERSION_DETECT):
    """
    Create a fake smart home interface for a host.

    Args:
        host (str): Host identifier for the fake interface.
        heatpump (LuxtronikFakeHeatPump | None): Shared fake state to use.
            A new fake heat pump is created when omitted.
        version: Firmware version passed to the SHI interface constructor.

    Returns:
        LuxtronikSmartHomeInterface: Smart home interface backed by fake data.
    """
    if heatpump is None:
        heatpump = LuxtronikFakeHeatPump(host)
    fake_modbus = LuxtronikFakeModbusInterface(host, 2, heatpump)
    interface = LuxtronikSmartHomeInterface(fake_modbus, version)
    interface.fake_data = heatpump.fake_data
    interface.fake_errors = heatpump.fake_errors.modbus
    return interface


def create_fake_lux(host, heatpump=None, version=LUXTRONIK_VERSION_DETECT):
    """
    Create a combined CFI and SHI interface for a host.

    Args:
        host (str): Host identifier for both fake transports.
        heatpump (LuxtronikFakeHeatPump | None): Shared fake state to use.
            A new fake heat pump is created when omitted.
        version: Firmware version passed to the combined interface.

    Returns:
        LuxtronikInterface: Combined CFI and SHI interface backed by fake data.
    """
    if heatpump is None:
        heatpump = LuxtronikFakeHeatPump(host)
    fake_socket = LuxtronikFakeSocketRawInterface(host, 1, heatpump)
    fake_modbus = LuxtronikFakeModbusInterface(host, 2, heatpump)
    interface = LuxtronikInterface.with_interface(fake_socket, fake_modbus, version)
    interface.fake_data = heatpump.fake_data
    interface.fake_errors = heatpump.fake_errors
    return interface


def create_fake(host, safe=True, heatpump=None, version=LUXTRONIK_VERSION_DETECT):
    """
    Create the high-level Luxtronik facade backed by fake interfaces.

    Args:
        host (str): Host identifier for the fake interfaces.
        safe (bool): Whether writes to unsafe fields are prevented.
        heatpump (LuxtronikFakeHeatPump | None): Shared fake state to use.
            A new fake heat pump is created when omitted.
        version: Firmware version passed to the underlying interfaces.

    Returns:
        Luxtronik: High-level interface backed by fake CFI and SHI transports.
    """
    if heatpump is None:
        heatpump = LuxtronikFakeHeatPump(host)
    interface = create_fake_lux(host, heatpump, version)
    print(interface)
    lux = Luxtronik.with_interface(interface, safe)
    print(lux._interface)
    lux.fake_data = heatpump.fake_data
    lux.fake_errors = heatpump.fake_errors
    return lux
