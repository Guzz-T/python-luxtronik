
"""Factory functions for creating fake Luxtronik interfaces."""

from luxtronik import Luxtronik, LuxtronikInterface
from luxtronik.cfi import LuxtronikConfigInterface, LUXTRONIK_DEFAULT_SOCKET_PORT
from luxtronik.shi import LuxtronikSmartHomeInterface, LUXTRONIK_DEFAULT_MODBUS_PORT, LUXTRONIK_DEFAULT_MODBUS_TIMEOUT
from luxtronik.version import LUXTRONIK_VERSION_DETECT
from luxtronik.fake.fake_heatpump import LuxtronikFakeHeatPump
from luxtronik.fake.fake_modbus import LuxtronikFakeModbusInterface
from luxtronik.fake.fake_socket import LuxtronikFakeSocketInterface


def create_fake_cfi(
        host,
        port=LUXTRONIK_DEFAULT_SOCKET_PORT,
        version=LUXTRONIK_VERSION_DETECT,
        heatpump=None
    ):
    """
    Create a fake config interface for a host.
    Implements the same signature as `create_cfi_via_socket`,
    so that this function can be patched.

    Args:
        host (str): Host identifier for the fake interface.
        port (int): Dummy socket port value. Not used. Just to match the original signature.
        version: Firmware version passed to the CFI interface constructor.
        heatpump (LuxtronikFakeHeatPump | None): Shared fake state to use.
            A new fake heat pump is created when omitted.

    Returns:
        LuxtronikConfigInterface: Config interface backed by fake data.
    """
    if heatpump is None:
        heatpump = LuxtronikFakeHeatPump(host)
    fake_socket = LuxtronikFakeSocketInterface(host, port, heatpump)
    interface = LuxtronikConfigInterface(fake_socket, version)
    interface.fake_data = heatpump.data
    interface.fake_errors = heatpump.errors.socket
    interface.fake_transmissions = heatpump.transmissions.socket
    return interface

def create_fake_shi(
    host,
    port=LUXTRONIK_DEFAULT_MODBUS_PORT,
    timeout=LUXTRONIK_DEFAULT_MODBUS_TIMEOUT,
    version=LUXTRONIK_VERSION_DETECT,
    heatpump=None
):
    """
    Create a fake smart home interface for a host.
    Implements the same signature as `create_shi_via_modbus`,
    so that this function can be patched.

    Args:
        host (str): Host identifier for the fake interface.
        port (int): Dummy modbus port value. Not used. Just to match the original signature.
        timeout (int): Dummy modbus timeout value. Not used. Just to match the original signature.
        version: Firmware version passed to the SHI interface constructor.
        heatpump (LuxtronikFakeHeatPump | None): Shared fake state to use.
            A new fake heat pump is created when omitted.

    Returns:
        LuxtronikSmartHomeInterface: Smart home interface backed by fake data.
    """
    if heatpump is None:
        heatpump = LuxtronikFakeHeatPump(host)
    fake_modbus = LuxtronikFakeModbusInterface(host, port, heatpump)
    interface = LuxtronikSmartHomeInterface(fake_modbus, version)
    interface.fake_data = heatpump.data
    interface.fake_errors = heatpump.errors.modbus
    interface.fake_transmissions = heatpump.transmissions.modbus
    return interface


def create_fake_lux(
        host,
        port_socket=LUXTRONIK_DEFAULT_SOCKET_PORT,
        port_modbus=LUXTRONIK_DEFAULT_MODBUS_PORT,
        version=LUXTRONIK_VERSION_DETECT,
        heatpump=None
):
    """
    Create a combined CFI and SHI interface for a host.
    Implements the same signature as `LuxtronikInterface()`,
    so that this constructor can be patched.

    Args:
        host (str): Host identifier for both fake transports.
        port_socket (int): Dummy socket port value. Not used. Just to match the original signature.
        port_modbus (int): Dummy modbus port value. Not used. Just to match the original signature.
        version: Firmware version passed to the combined interface.
        heatpump (LuxtronikFakeHeatPump | None): Shared fake state to use.
            A new fake heat pump is created when omitted.

    Returns:
        LuxtronikInterface: Combined CFI and SHI interface backed by fake data.
    """
    if heatpump is None:
        heatpump = LuxtronikFakeHeatPump(host)
    fake_socket = LuxtronikFakeSocketInterface(host, port_socket, heatpump)
    fake_modbus = LuxtronikFakeModbusInterface(host, port_modbus, heatpump)
    interface = LuxtronikInterface.with_interface(fake_socket, fake_modbus, version)
    interface.fake_data = heatpump.data
    interface.fake_errors = heatpump.errors
    interface.fake_transmissions = heatpump.transmissions
    return interface


def create_fake(
        host,
        port=LUXTRONIK_DEFAULT_SOCKET_PORT,
        safe=True,
        port_modbus=LUXTRONIK_DEFAULT_MODBUS_PORT,
        version=LUXTRONIK_VERSION_DETECT,
        heatpump=None
):
    """
    Create the high-level Luxtronik facade backed by fake interfaces.
    Implements the same signature as `Luxtronik()`,
    so that this constructor can be patched.

    Args:
        host (str): Host identifier for the fake interfaces.
        port (int): Dummy socket port value. Not used. Just to match the original signature.
        safe (bool): Whether writes to unsafe fields are prevented.
        port_modbus (int): Dummy modbus port value. Not used. Just to match the original signature.
        version: Firmware version passed to the underlying interfaces.
        heatpump (LuxtronikFakeHeatPump | None): Shared fake state to use.
            A new fake heat pump is created when omitted.

    Returns:
        Luxtronik: High-level interface backed by fake CFI and SHI transports.
    """
    if heatpump is None:
        heatpump = LuxtronikFakeHeatPump(host)
    interface = create_fake_lux(host, port, port_modbus, version=version, heatpump=heatpump)
    lux = Luxtronik.with_interface(interface, safe)
    lux.fake_data = heatpump.data
    lux.fake_errors = heatpump.errors
    lux.fake_transmissions = heatpump.transmissions
    return lux
