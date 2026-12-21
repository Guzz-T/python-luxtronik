
class LuxError(Exception):
    """Base exception for the whole luxtronik project."""

    error_code = 100

    def __init__(self, device_info: str, message: str):
        full_message = f"[Error code {self.error_code:4d} at {device_info}] {message}"
        super().__init__(full_message)

class LuxValueError(LuxError):
    error_code = 101


class LuxConnectionError(LuxError):
    error_code = 200

class LuxDataTransferError(LuxError):
    error_code = 201
