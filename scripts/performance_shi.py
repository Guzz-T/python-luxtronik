#! /usr/bin/env python3
# pylint: disable=invalid-name
"""
Script to measure different access methods of the smart home interface.
"""

import time

from luxtronik.scripts import (
    create_default_args_parser
)
from luxtronik.shi import create_shi_via_modbus
from luxtronik.shi.constants import LUXTRONIK_DEFAULT_MODBUS_PORT
from luxtronik.shi.common import LuxtronikSmartHomeReadInputsTelegram

class TimeMeasurement:
    """Measure elapsed wall-clock time with a context manager."""

    def __init__(self):
        """Initialize a measurement with zero elapsed time."""
        self.duration = 0
        self._start = 0

    def __enter__(self):
        """Start timing and return this measurement."""
        self._start = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc, tb):
        """Stop timing and store the elapsed duration."""
        end = time.perf_counter()
        self.duration = end - self._start

def performance_shi():
    """Run and report timings for several smart home interface read patterns."""
    parser = create_default_args_parser(
        "Measure different access methods of the smart home interface.",
        LUXTRONIK_DEFAULT_MODBUS_PORT
    )
    args = parser.parse_args()
    print(f"Measure SHI performance of {args.ip}:{args.port}")

    shi = create_shi_via_modbus(args.ip, args.port)
    client = shi._interface
    num_inputs = len(shi.inputs)

    with TimeMeasurement() as t:
        client._connect()
        for _ in range(0, 100):
            client._client.read_input_registers(10002, 1)
        client._disconnect()
    print(f"Read inputs with bare modbus interface: {100 / t.duration:.1f} fields/s")

    with TimeMeasurement() as t:
        for _ in range(0, 100):
            client.read_inputs(10002, 1)
    print(f"Read inputs one after another with re-connect every time: {100 / t.duration:.1f} fields/s")

    with TimeMeasurement() as t:
        telegrams = []
        for _ in range(0, 100):
            telegrams.append(LuxtronikSmartHomeReadInputsTelegram(10002, 1))
        client.send(telegrams)
    print(f"Read inputs within one telegram list: {100 / t.duration:.1f} fields/s")

    with TimeMeasurement() as t:
        telegrams = []
        for definition in shi.inputs:
            telegrams.append(LuxtronikSmartHomeReadInputsTelegram(definition.addr, definition.count))
        for _ in range(0, 10):
            client.send(telegrams)
    print(f"Read whole inputs data vector field by field: {(10 * num_inputs) / t.duration:.1f} fields/s")

    with TimeMeasurement() as t:
        inputs = shi.create_inputs()
        for _ in range(0, 10):
            shi.read_inputs(inputs)
    print(f"Read whole inputs data vector with data blocks (same data vector): {(10 * num_inputs) / t.duration:.1f} fields/s")

    with TimeMeasurement() as t:
        for _ in range(0, 10):
            shi.read_inputs()
    print(f"Read whole inputs data vector with data blocks (create new data vectors): {(10 * num_inputs) / t.duration:.1f} fields/s")

    with TimeMeasurement() as t:
        inputs = shi.create_inputs()
        for _ in range(0, 5):
            for _ in range(0, 5):
                shi.collect_inputs(inputs)
            shi.send()
    print(f"Collect and send multiple inputs data vectors: {(5 * 5 * num_inputs) / t.duration:.1f} fields/s")


if __name__ == "__main__":
    performance_shi()
