# device-config-schema

Declarative validation for device settings, in pure Python.

A device that reads its settings from a config file, a web form or a serial
command has the same problem every time: the values arrive as whatever the other
side sent, and a bad one has to be caught before it reaches the radio or the
sensor bus. This package describes the settings once, with their types, ranges
and defaults, and validates a mapping in one pass, returning the settings that
are safe to use plus every problem it found.

No dependencies, Python 3.8+.

## What is in the box

| Module | Purpose |
| --- | --- |
| `config_schema/schema.py` | `Field`, `Schema`, `Report`, `Error` |

## Quick start

```python
from config_schema import Field, Schema

schema = Schema([
    Field("ssid", "str", max_len=32),
    Field("port", "int", minimum=1, maximum=65535, default=1883),
    Field("mode", "enum", choices=("slow", "normal", "fast"), default="normal"),
])

report = schema.validate({"ssid": "greenhouse-1", "port": 70000})
print(report.ok)                 # False
print(report.messages())         # ['port: must be <= 65535, got 70000']
print(report.values)             # {'ssid': 'greenhouse-1', 'mode': 'normal'}

good = schema.validate({"ssid": "lab"})
print(good.values)               # {'ssid': 'lab', 'port': 1883, 'mode': 'normal'}
```

## What a field declares

`Field(name, kind, required=True, default=None, minimum=None, maximum=None, choices=(), max_len=None)`

Kinds are `int`, `float`, `bool`, `str` and `enum`.

- **Strict types.** `True` is rejected for an `int` field and `1` is rejected for
  a `bool` field, even though Python treats booleans as integers. A `float` field
  does accept an `int`, since `10` and `10.0` are the same setting.
- **Ranges are inclusive** and apply to `int` and `float` fields.
- **`enum` needs `choices`**, and a value outside them is reported.
- **`max_len`** applies to `str` fields.
- **Defaults fill a missing setting.** A field with a default is never reported as
  missing; a required field without one is.

Every problem is collected, not just the first, and unknown settings are reported
unless the schema is built with `allow_unknown=True`. The input mapping is never
modified, and `report.values` contains only settings the schema declares.

## Example output

`python examples/demo.py`:

```
Device settings schema
  ssid   str    required, max 32 chars
  port   int    default 1883, 1..65535
  rate   float  default 10.0, 0.5..100.0
  mode   enum   default 'normal', one of slow/normal/fast
  debug  bool   default False

Good config
  input:  {debug: True, port: 8883, rate: 5, ssid: 'greenhouse-1'}
  result: valid, 5 setting(s)
  values: {debug: True, mode: 'normal', port: 8883, rate: 5, ssid: 'greenhouse-1'}

Bad config
  input:  {debug: 1, mode: 'turbo', port: 70000, rate: 'fast', retries: 3}
  result: invalid, 6 problem(s): ssid: is required; port: must be <= 65535, got 70000; rate: expected float, got str; mode: expected one of slow, normal, fast, got str; debug: expected bool, got int; retries: is not a known setting
    ssid: is required
    port: must be <= 65535, got 70000
    rate: expected float, got str
    mode: expected one of slow, normal, fast, got str
    debug: expected bool, got int
    retries: is not a known setting

Defaults only
  input:  {'ssid': 'lab'}
  values: {debug: False, mode: 'normal', port: 1883, rate: 10.0, ssid: 'lab'}
```

The run is deterministic: fixed inputs, no clock, no randomness.

## Tests

```
python -m pytest -q
```

The suite covers a valid config, default filling, missing required settings,
strict type checks in both directions (`bool` vs `int`, `int` vs `float`),
inclusive ranges, enum choices, string length, unknown settings with and without
`allow_unknown`, collecting every problem in one pass, the input not being
modified, and the declaration errors on both `Field` and `Schema`.

## Notes and limits

- Validation only. There is no parsing of the config file format itself, no
  merging of several config sources, and no writing settings back to flash.
- No coercion. `"1883"` from a text form stays a string and is reported as a
  wrong type; convert at the edge, where the conversion can be checked, rather
  than having the schema guess.
- No cross-field rules (for example "port must differ from the OTA port"). Those
  need a check after `validate` returns.
- No nested schemas. A setting is a scalar here; a list or a sub-mapping is not
  described.
- Everything runs in CPython on a laptop. Nothing here has been run on hardware,
  and no claims are made about code size or timing on a device.

## Layout

```
config_schema/       package
tests/               pytest suite
examples/demo.py     the run above
```
