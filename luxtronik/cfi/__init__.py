"""
Python module for controlling a Luxtronik heat pump controller
via the config interface.
"""

import logging

from luxtronik.constants import LUXTRONIK_VERSION_DETECT
from luxtronik.cfi.constants import (
    LUXTRONIK_DEFAULT_SOCKET_PORT,
)
from luxtronik.cfi.calculations import CALCULATIONS_DEFINITIONS, Calculations  # noqa: F401
from luxtronik.cfi.parameters import PARAMETERS_DEFINITIONS, Parameters  # noqa: F401
from luxtronik.cfi.visibilities import VISIBILITIES_DEFINITIONS, Visibilities  # noqa: F401
from luxtronik.cfi.socket import LuxtronikSocketInterface
from luxtronik.cfi.interface import LuxtronikConfigData, LuxtronikConfigInterface  # noqa: F401


LOGGER = logging.getLogger(__name__)


###############################################################################
# Factory methods
###############################################################################

def create_cfi_via_socket(
    host,
    port=LUXTRONIK_DEFAULT_SOCKET_PORT,
    version=LUXTRONIK_VERSION_DETECT
):
    """
    Create a LuxtronikConfigInterface using a Socket connection.

    The function constructs a low-level socket interface and resolves the
    controller version according to the supplied `version` argument:
      - If `version` equals LUXTRONIK_VERSION_DETECT, attempt to determine the version.
      - If `version` equals LUXTRONIK_VERSION_LATEST, use LUXTRONIK_LATEST_VERSION as version.
      - If `version` is a string, parse it into a version tuple.
      - If `version` equals LUXTRONIK_VERSION_IGNORE, the interface is initialized
          in trial-and-error mode (= ignore version requirements).
      - None behave like LUXTRONIK_VERSION_IGNORE.
      - Otherwise assume `version` is already a parsed version tuple.
      - For any other input, it behaves the same way as with LUXTRONIK_VERSION_IGNORE.

    Args:
        host (str): Hostname or IP address of the Luxtronik controller.
        port (int): TCP port for the Socket connection.
        version (tuple[int, ...] | str | None): Version used to initialize the interface.
            For an explanation, see what's written above.

    Returns:
        LuxtronikConfigInterface:
            Initialized interface instance bound to the socket connection.
    """
    socket_interface = LuxtronikSocketInterface(host, port)
    LOGGER.info(f"Create config interface via socket on {host}:{port}"
        + f" for version {version}")
    return LuxtronikConfigInterface(socket_interface, version)
