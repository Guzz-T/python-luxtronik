
from argparse import Namespace

from luxtronik.fake import LuxtronikFake


class FakeParser:
    def __init__(self, args):
        self.args = args

    def add_argument(self, *args, **kwargs):
        pass

    def parse_args(self):
        return self.args

def prepare(monkeypatch, module, host, port, cmd=None, target=None, value=None):
    args = Namespace(ip=host, port=port, cmd=cmd, target=target, value=value)

    monkeypatch.setattr(
        module,
        "create_default_args_parser",
        lambda *unused_args, **unused_kwargs: FakeParser(args),
    )
    if callable(getattr(module, "get_port_from_ip_string", None)):
        monkeypatch.setattr(
            module,
            "get_port_from_ip_string",
            lambda args, default_port: args.port,
        )
    fake = LuxtronikFake.patch_local(monkeypatch)

    return fake
