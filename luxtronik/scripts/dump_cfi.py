#! /usr/bin/env python3

# pylint: disable=invalid-name
"""
Script to dump all available config interface values of the Luxtronik controller
"""

import logging

from luxtronik.cfi import create_cfi_via_socket, LUXTRONIK_DEFAULT_SOCKET_PORT
from luxtronik.scripts import create_default_args_parser, dump_fields

logging.disable(logging.CRITICAL)


def dump_all(client):
    """Print the parameter, calculation, and visibility data vectors from a client."""
    dump_fields(client.read_parameters())
    dump_fields(client.read_calculations())
    dump_fields(client.read_visibilities())

def dump_cfi():
    """Parse command-line arguments and dump config interface values."""
    parser = create_default_args_parser(
        "Dumps all config interface values of the Luxtronik controller",
        LUXTRONIK_DEFAULT_SOCKET_PORT
    )
    args = parser.parse_args()
    print(f"Dump CFI of {args.ip}:{args.port}")
    client = create_cfi_via_socket(args.ip, args.port)
    dump_all(client)


if __name__ == "__main__":
    dump_cfi()
