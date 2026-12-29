"""Luxtronik script helper."""

import argparse


def create_default_args_parser(func_desc, default_port, with_port=True):
    """Create an argument parser with the common IP and optional port arguments."""
    parser = argparse.ArgumentParser(description=func_desc)
    parser.add_argument("ip", help="IP address of Luxtronik controller to connect to. Add :port to specify a custom port to use.")
    if with_port:
        parser.add_argument(
            "port",
            nargs="?",
            type=int,
            default=default_port,
            help="Port to use to connect to Luxtronik controller",
        )
    return parser

def get_port_from_ip_string(args, default_port):
    """
    Return the port from `args.ip` as an integer, or `default_port` if absent.

    Args:
        args (Namespace): Arguments containing an `ip` entry.
        default_port (int): Default port to use if it could not be determined.

    Returns:
        int: The determined or default port.

    Raises:
        ValueError: If the port in `args.ip` is not an integer.
    """
    vals = args.ip.split(":")
    if len(vals) > 1:
        return int(vals[1])
    else:
        return default_port

def print_dump_header(caption):
    """Print a centered heading for a terminal data dump."""
    print("=" * 130)
    print(f"{' ' + caption + ' ': ^120}")
    print("=" * 130)

def print_dump_row(number, field):
    """Print one field's index, name, type, and value."""
    print(f"Number: {number:<5} Name: {field.name:<60} " + f"Type: {field.__class__.__name__:<20} Value: {field}")

def dump_fields(data_vector):
    """Print every definition-field pair in a data vector."""
    print_dump_header(f"{data_vector.name}s")
    for definition, field in data_vector.data.items():
        print_dump_row(definition.index, field)

def print_watch_header(screen, caption):
    """Print a full-width heading in an update screen."""
    cols, _ = screen.get_visible_size()
    screen.write("=" * cols)
    screen.write(caption)
    screen.write("=" * cols)

def get_watch_row(short_name, number, prev_field, this_field):
    """Format a watched field and, when changed, its new value."""
    text = f"{short_name}: Number: {number:<5} Name: {prev_field.name:<60} " + f"Value: {prev_field}"
    if this_field:
        text += f" -> {this_field}"
    return text

def update_changes(changes, prev_data_vector, this_data_vector):
    """Update the change map by comparing raw values in two data vectors."""
    for definition, this_field in this_data_vector.data.items():
        short_name = this_data_vector.name[:4]
        key = f"{short_name}_{str(definition.index).zfill(5)}"
        prev_field = prev_data_vector.get(definition.name)
        if this_field.raw != prev_field.raw:
            changes[key] = get_watch_row(short_name, definition.index, prev_field, this_field)
        elif key in changes:
            changes[key] = get_watch_row(short_name, definition.index, prev_field, None)

def try_text_to_number(text):
    """Attempt to convert input text to a number, retaining it if conversion fails."""
    value = text
    try:
        return float(value)
    except ValueError:
        pass
    try:
        return int(value)
    except ValueError:
        pass
    return value
