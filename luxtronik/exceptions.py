"""
Project-specific exceptions.
All known exceptions are converted to one of those implemented here, except ValueError.
"""

class LuxError(Exception):
    """Base exception for the whole luxtronik project."""

    error_code = 100

    def __init__(self, device_info: str, message: str):
        """Creates a new Luxtronik Exception."""
        full_message = f"[Error code {self.error_code:4d} at {device_info}] {message}"
        super().__init__(full_message)

# class LuxValueError(LuxError):
#     error_code = 101

class LuxConnectionError(LuxError):
    """Exception that is thrown if a connection/disconnection error occurs."""
    error_code = 200

class LuxDataTransferError(LuxError):
    """Exception that is thrown if a data transmission error occurs."""
    error_code = 201
