"""
Project-specific exceptions.
All known exceptions are converted to one of those implemented here, except ValueError.
"""
from luxtronik.common import format_debug


class LuxError(Exception):
    """Base exception for the whole luxtronik project."""

    error_code = 100

    def __init__(self, device_info: str, message: str):
        """Creates a new Luxtronik Exception."""
        full_message = format_debug(device_info, f"Error code {self.error_code:4d}: {message}")
        super().__init__(full_message)

# class LuxValueError(LuxError):
#     error_code = 101

class LuxConnectionError(LuxError):
    """Exception that is thrown if a connection/disconnection error occurs."""
    error_code = 200

class LuxDataTransferError(LuxError):
    """Exception that is thrown if a data transmission error occurs."""
    error_code = 201
