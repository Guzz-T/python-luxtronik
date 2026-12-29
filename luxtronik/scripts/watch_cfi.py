#! /usr/bin/env python3

# pylint: disable=invalid-name
"""
Script to watch all config interface value changes of the Luxtronik controller
"""

from collections import OrderedDict
import logging

from luxtronik.cfi import create_cfi_via_socket, LUXTRONIK_DEFAULT_SOCKET_PORT
from luxtronik.scripts.update_screen import UpdateScreen
from luxtronik.scripts import (
    create_default_args_parser,
    print_watch_header,
    update_changes
)

logging.disable(logging.CRITICAL)


def dump_all(screen, client, changes, prev_data, this_data):
    """Read the current CFI values and render their changes."""
    # Get new data
    client.read(this_data)

    # Compare this values with the initial values
    # and add changes to dictionary
    update_changes(changes, prev_data.parameters, this_data.parameters)
    update_changes(changes, prev_data.calculations, this_data.calculations)
    update_changes(changes, prev_data.visibilities, this_data.visibilities)

    # Print changes
    print_watch_header(screen, f"Watch CFI of {client.info.long_desc}")
    sorted_changes = OrderedDict(sorted(changes.items()))
    for key, values in sorted_changes.items():
        screen.write(values)

def dump_repeated(client):
    """Repeatedly read and display CFI changes until the user quits."""
    prev_data = client.read()
    this_data = client.create_data()
    changes = {}
    screen = UpdateScreen(500)

    screen.clear()
    while True:
        dump_all(screen, client, changes, prev_data, this_data)
        screen.update()
        if screen.process_keys(100):
            break
        screen.reset()

def watch_cfi():
    """Parse command-line arguments and watch CFI values for changes."""
    parser = create_default_args_parser(
        "Watch all config interface value changes of the Luxtronik controller",
        LUXTRONIK_DEFAULT_SOCKET_PORT
    )
    args = parser.parse_args()
    print(f"Watch CFI of {args.ip}:{args.port}")
    client = create_cfi_via_socket(args.ip, args.port)
    dump_repeated(client)


if __name__ == "__main__":
    watch_cfi()
