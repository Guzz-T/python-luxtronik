
"""Host-based registry for fake Luxtronik heat pumps."""

from luxtronik.fake.fake_heatpump import LuxtronikFakeHeatPump


class LuxtronikFakeEnvironment:
    """Store and provide fake heat pumps keyed by host."""

    def __init__(self, hosts=None):
        """
        Initialize fake heat pumps for the supplied hosts.

        Args:
            hosts (str | list[str] | None): A host or list of hosts to create
                initially. A missing host list creates an empty environment.
        """
        self._heatpumps = {}
        if not isinstance(hosts, list):
            hosts = [hosts]
        for host in hosts:
            if isinstance(host, str):
                self._heatpumps[host] = LuxtronikFakeHeatPump(host)

    def get(self, host):
        """
        Return the fake heat pump for a host, creating it when needed.

        Args:
            host (str): Host identifier used to look up the fake heat pump.

        Returns:
            LuxtronikFakeHeatPump: The cached fake heat pump for the host.
        """
        heatpump = self._heatpumps.get(host, None)
        if heatpump is None:
            heatpump = LuxtronikFakeHeatPump(host)
            self._heatpumps[host] = heatpump
        return heatpump

    def get_clean(self, host):
        """Return the reset fake heat pump for the given host."""
        heatpump = self.get(host)
        heatpump.reset()
        return heatpump

    def __getitem__(self, host):
        """Return the fake heat pump for ``host`` using mapping-style access."""
        return self.get(host)
