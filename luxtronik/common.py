"""Thread-safe utilities and descriptors shared by the Luxtronik package."""

from collections.abc import MutableMapping
from threading import RLock
from uuid import uuid4

###############################################################################
# Multi-threading lock mechanism
###############################################################################

# Global lock to synchronize access to the hosts_locks dictionary
_management_lock = RLock()
_hosts_locks = {}

def get_host_lock(host):
    """
    Retrieve the unique lock object associated with a given host.
    The same thread can acquire a RLock as often as desired.

    If no lock exists for the host, a new one is created in a thread-safe manner.

    Args:
        host (str): Hostname or IP address.

    Returns:
        RLock: The lock object dedicated to the given host.
    """
    # Ensure a dedicated lock is created for each IP.
    with _management_lock:
        if host not in _hosts_locks:
            _hosts_locks[host] = RLock()
        return _hosts_locks[host]

###############################################################################
# Class property
###############################################################################

class classproperty:
    """Descriptor that exposes a getter as a class-level property."""

    def __init__(self, fget):
        """Store the getter used to resolve the class property."""
        self.fget = fget

    def __get__(self, instance, owner):
        """Evaluate the getter with the owning class."""
        return self.fget(owner)

###############################################################################
# Class property
###############################################################################

class TrackedDict(MutableMapping):

    def __init__(self, *args, **kwargs):
        self._data = dict(*args, **kwargs)
        self._hash = None
        self._bump_hash()

    def _bump_hash(self):
        self._hash = uuid4().hex

    @property
    def hash(self) -> str:
        return self._hash

    def __setitem__(self, key, value):
        self._data[key] = value
        self._bump_hash()

    def __delitem__(self, key):
        del self._data[key]
        self._bump_hash()

    def __getitem__(self, key):
        return self._data[key]

    def __iter__(self):
        return iter(self._data)

    def __len__(self):
        return len(self._data)

    def __repr__(self):
        return f"TrackedDict({self._data!r}, hash={self._hash!r})"
