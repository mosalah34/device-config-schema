import pytest

from config_schema import Error, Field, Report, Schema


def build(**kwargs):
    return Schema(
        [
            Field("ssid", "str", max_len=32),
            Field("port", "int", minimum=1, maximum=65535, default=1883),
            Field("rate", "float", minimum=0.5, maximum=100.0, default=10.0),
            Field("mode", "enum", choices=("slow", "normal", "fast"), default="normal"),
            Field("debug", "bool", default=False),
        ],
        **kwargs,
    )


def test_a_good_config_passes_and_keeps_values():
    schema = build()
    report = schema.validate({"ssid": "lab", "port": 8883, "debug": True})
    assert report.ok is True
    assert bool(report) is True
    assert report.errors == []
    assert report.values == {
        "ssid": "lab",
        "port": 8883,
        "rate": 10.0,
        "mode": "normal",
        "debug": True,
    }


def test_defaults_fill_missing_settings():
    report = build().validate({"ssid": "lab"})
    assert report.ok
    assert report.values["port"] == 1883
    assert report.values["mode"] == "normal"


def test_a_missing_required_setting_is_an_error():
    report = build().validate({"port": 1883})
    assert report.ok is False
    assert report.messages() == ["ssid: is required"]


def test_an_optional_setting_without_a_default_is_skipped():
    schema = Schema([Field("note", "str", required=False)])
    report = schema.validate({})
    assert report.ok
    assert report.values == {}


def test_an_int_field_rejects_a_bool():
    report = build().validate({"ssid": "lab", "port": True})
    assert report.messages() == ["port: expected int, got bool"]


def test_an_int_field_rejects_a_float_and_a_string():
    schema = build()
    assert schema.validate({"ssid": "lab", "port": 1.5}).messages() == [
        "port: expected int, got float"
    ]
    assert schema.validate({"ssid": "lab", "port": "1883"}).messages() == [
        "port: expected int, got str"
    ]


def test_a_float_field_accepts_an_int():
    report = build().validate({"ssid": "lab", "rate": 10})
    assert report.ok
    assert report.values["rate"] == 10


def test_a_bool_field_rejects_one_and_zero():
    schema = build()
    assert schema.validate({"ssid": "lab", "debug": 1}).messages() == [
        "debug: expected bool, got int"
    ]


def test_ranges_are_inclusive():
    schema = build()
    assert schema.validate({"ssid": "lab", "port": 1}).ok
    assert schema.validate({"ssid": "lab", "port": 65535}).ok
    assert schema.validate({"ssid": "lab", "port": 0}).messages() == [
        "port: must be >= 1, got 0"
    ]
    assert schema.validate({"ssid": "lab", "port": 70000}).messages() == [
        "port: must be <= 65535, got 70000"
    ]


def test_float_ranges_use_the_same_bounds():
    report = build().validate({"ssid": "lab", "rate": 0.25})
    assert report.messages() == ["rate: must be >= 0.5, got 0.25"]


def test_enum_choices_are_enforced():
    schema = build()
    assert schema.validate({"ssid": "lab", "mode": "fast"}).ok
    report = schema.validate({"ssid": "lab", "mode": "turbo"})
    assert report.messages() == ["mode: expected one of slow, normal, fast, got str"]


def test_string_length_is_enforced():
    schema = build()
    assert schema.validate({"ssid": "x" * 32}).ok
    assert schema.validate({"ssid": "x" * 33}).messages() == [
        "ssid: must be at most 32 characters, got 33"
    ]


def test_unknown_settings_are_reported_by_default():
    report = build().validate({"ssid": "lab", "colour": "red"})
    assert report.messages() == ["colour: is not a known setting"]
    assert "colour" not in report.values


def test_unknown_settings_can_be_allowed():
    report = build(allow_unknown=True).validate({"ssid": "lab", "colour": "red"})
    assert report.ok
    assert "colour" not in report.values


def test_every_problem_is_reported_in_one_pass():
    report = build().validate({"port": -5, "rate": "fast", "mode": "turbo", "extra": 1})
    assert len(report.errors) == 5
    assert report.messages() == [
        "ssid: is required",
        "port: must be >= 1, got -5",
        "rate: expected float, got str",
        "mode: expected one of slow, normal, fast, got str",
        "extra: is not a known setting",
    ]


def test_the_input_mapping_is_not_modified():
    data = {"ssid": "lab", "port": 1883}
    snapshot = dict(data)
    build().validate(data)
    assert data == snapshot


def test_report_text_is_readable():
    ok = build().validate({"ssid": "lab"})
    assert str(ok) == "valid, 5 setting(s)"
    bad = build().validate({})
    assert str(bad) == "invalid, 1 problem(s): ssid: is required"
    assert isinstance(bad.errors[0], Error)
    assert isinstance(bad, Report)


def test_schema_exposes_its_fields():
    schema = build()
    assert schema.names() == ["ssid", "port", "rate", "mode", "debug"]
    assert [f.name for f in schema.fields] == schema.names()


def test_non_dict_input_is_rejected():
    with pytest.raises(TypeError):
        build().validate(["ssid"])


def test_field_declaration_errors():
    with pytest.raises(ValueError):
        Field("", "int")
    with pytest.raises(ValueError):
        Field("x", "integer")
    with pytest.raises(ValueError):
        Field("x", "enum")
    with pytest.raises(ValueError):
        Field("x", "str", choices=("a",))
    with pytest.raises(ValueError):
        Field("x", "int", minimum=10, maximum=1)
    with pytest.raises(ValueError):
        Field("x", "str", max_len=-1)
    with pytest.raises(ValueError):
        Field("x", "int", default="ten")
    with pytest.raises(ValueError):
        Field("x", "enum", choices=("a",), default="b")


def test_schema_declaration_errors():
    with pytest.raises(ValueError):
        Schema([])
    with pytest.raises(ValueError):
        Schema([Field("a", "int"), Field("a", "int")])
    with pytest.raises(TypeError):
        Schema(["a"])
