"""Validate one good and one bad device configuration against a schema.

The settings are made up for the example; the point is that every problem is
reported in one pass, with the field name attached.

Run with:  python examples/demo.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config_schema import Field, Schema

SCHEMA = Schema(
    [
        Field("ssid", "str", max_len=32),
        Field("port", "int", minimum=1, maximum=65535, default=1883),
        Field("rate", "float", minimum=0.5, maximum=100.0, default=10.0),
        Field("mode", "enum", choices=("slow", "normal", "fast"), default="normal"),
        Field("debug", "bool", default=False),
    ]
)

GOOD = {"ssid": "greenhouse-1", "port": 8883, "rate": 5, "debug": True}
BAD = {
    "port": 70000,
    "rate": "fast",
    "mode": "turbo",
    "debug": 1,
    "retries": 3,
}


def describe(field):
    parts = []
    if field.default is not None:
        parts.append("default %r" % (field.default,))
    elif field.required:
        parts.append("required")
    else:
        parts.append("optional")
    if field.kind == "enum":
        parts.append("one of %s" % "/".join(field.choices))
    if field.minimum is not None or field.maximum is not None:
        low = "-inf" if field.minimum is None else field.minimum
        high = "inf" if field.maximum is None else field.maximum
        parts.append("%s..%s" % (low, high))
    if field.max_len is not None:
        parts.append("max %d chars" % field.max_len)
    return ", ".join(parts)


def show_mapping(mapping):
    return "{" + ", ".join("%s: %r" % (k, mapping[k]) for k in sorted(mapping)) + "}"


def main():
    print("Device settings schema")
    for field in SCHEMA.fields:
        print("  %-6s %-6s %s" % (field.name, field.kind, describe(field)))
    print()

    for label, config in (("Good config", GOOD), ("Bad config", BAD)):
        print(label)
        print("  input:  %s" % show_mapping(config))
        report = SCHEMA.validate(config)
        print("  result: %s" % report)
        if report.ok:
            print("  values: %s" % show_mapping(report.values))
        else:
            for message in report.messages():
                print("    %s" % message)
        print()

    print("Defaults only")
    report = SCHEMA.validate({"ssid": "lab"})
    print("  input:  {'ssid': 'lab'}")
    print("  values: %s" % show_mapping(report.values))


if __name__ == "__main__":
    main()
