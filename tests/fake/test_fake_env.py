
from luxtronik.fake import LuxtronikFakeHeatPump, LuxtronikFakeEnvironment

class TestFakeEnvironment:

    DUMMY_HOST = "dummy"
    OTHER_HOST = "other"

    def test_init_empty(self):
        env = LuxtronikFakeEnvironment()
        assert len(env._heatpumps) == 0

    def test_init_valid_value(self):
        env = LuxtronikFakeEnvironment(self.DUMMY_HOST)
        assert len(env._heatpumps) == 1
        assert self.DUMMY_HOST in env._heatpumps
        assert isinstance(env._heatpumps[self.DUMMY_HOST], LuxtronikFakeHeatPump)

    def test_init_invalid_value(self):
        env = LuxtronikFakeEnvironment(3)
        assert len(env._heatpumps) == 0
        assert 3 not in env._heatpumps

    def test_init_list(self):
        env = LuxtronikFakeEnvironment([self.DUMMY_HOST, 4, self.OTHER_HOST])
        assert len(env._heatpumps) == 2
        assert self.DUMMY_HOST in env._heatpumps
        assert isinstance(env._heatpumps[self.DUMMY_HOST], LuxtronikFakeHeatPump)
        assert self.OTHER_HOST in env._heatpumps
        assert isinstance(env._heatpumps[self.OTHER_HOST], LuxtronikFakeHeatPump)

    def test_get_new(self):
        env = LuxtronikFakeEnvironment(self.DUMMY_HOST)
        fake_heatpump = env.get(self.OTHER_HOST)

        assert len(env._heatpumps) == 2
        assert self.OTHER_HOST in env._heatpumps
        assert env._heatpumps[self.OTHER_HOST] is fake_heatpump

    def test_get_existing(self):
        env = LuxtronikFakeEnvironment(self.DUMMY_HOST)
        orig_heatpump = env._heatpumps[self.DUMMY_HOST]

        fake_heatpump = env.get(self.DUMMY_HOST)

        assert len(env._heatpumps) == 1
        assert self.DUMMY_HOST in env._heatpumps
        assert fake_heatpump is orig_heatpump

    def test_item(self):
        env = LuxtronikFakeEnvironment(self.DUMMY_HOST)
        fake_heatpump = env[self.OTHER_HOST]

        assert len(env._heatpumps) == 2
        assert self.OTHER_HOST in env._heatpumps
        assert env._heatpumps[self.OTHER_HOST] is fake_heatpump

    def test_environment_caches_heatpumps_by_host(self):
        env = LuxtronikFakeEnvironment(self.DUMMY_HOST)

        assert env.get(self.DUMMY_HOST) is env[self.DUMMY_HOST]
        assert env.get(self.OTHER_HOST).host == self.OTHER_HOST
        assert env.get(self.OTHER_HOST) is env.get(self.OTHER_HOST)
