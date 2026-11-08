"""Identity and outcome conversion are explicit, strict and predictor-independent."""
import math

import pytest

from laia_flights.monitoring.identity import (
    IDENTITY_FIELDS, IneligibleFlight, extract_flight_identity, flight_key, parse_flight_label,
)


ROW = {"FL_DATE": "2023-03-02", "OP_UNIQUE_CARRIER": "AA", "OP_CARRIER_FL_NUM": 123,
       "ORIGIN": "JFK", "DEST": "LAX", "CRS_DEP_TIME": 800}
OFFICIAL = {"FlightDate": "2023-03-02", "Reporting_Airline": "AA",
            "Flight_Number_Reporting_Airline": "00123.0", "Origin": "JFK", "Dest": "LAX",
            "CRSDepTime": "0800.0"}
AVAILABLE = "2023-03-03T10:00:00Z"


def test_csv_and_json_identity_agree_without_retaining_extra_or_outcome_fields():
    canonical = extract_flight_identity(dict(ROW, ARR_DELAY=99, token="discard"))
    assert set(canonical) == set(IDENTITY_FIELDS)
    assert canonical["OP_CARRIER_FL_NUM"] == "123"
    assert canonical == extract_flight_identity(OFFICIAL, csv=True)
    assert flight_key(canonical) == flight_key(extract_flight_identity(OFFICIAL, csv=True))
    assert "token" not in canonical and "ARR_DELAY" not in canonical


def test_optional_identity_does_not_change_existing_numberless_api_contract():
    partial = {"FL_DATE": "2023-03-02", "ORIGIN": "JFK"}
    assert extract_flight_identity(partial) is None
    with pytest.raises(ValueError, match="Missing"):
        extract_flight_identity(partial, required=True)
    with pytest.raises(ValueError, match="Missing"):
        extract_flight_identity({"OP_CARRIER_FL_NUM": 123})


@pytest.mark.parametrize("changes", [
    {"FlightDate": "2023-03-02"}, {"Reporting_Airline": "AA"},
    {"Flight_Number_Reporting_Airline": 123}, {"Origin": "JFK"},
    {"Dest": "LAX"}, {"CRSDepTime": 800},
])
def test_alias_conflicts_are_rejected_even_when_the_values_agree(changes):
    with pytest.raises(ValueError, match="Multiple aliases"):
        extract_flight_identity(dict(ROW, **changes))


@pytest.mark.parametrize("number", [123, 123.0, "123", "000123"])
def test_flight_numbers_are_nominal_normalized_identifiers(number):
    assert extract_flight_identity(dict(ROW, OP_CARRIER_FL_NUM=number))["OP_CARRIER_FL_NUM"] == "123"


@pytest.mark.parametrize("number", [None, "", " 123", "123.0", True, 0, -1,
                                    1.5, math.inf, math.nan, "1234567", 1000000,
                                    "AA123", "1e2", 10 ** 1000])
def test_invalid_flight_numbers_never_become_identity_keys(number):
    with pytest.raises(ValueError, match="OP_CARRIER_FL_NUM"):
        extract_flight_identity(dict(ROW, OP_CARRIER_FL_NUM=number))


@pytest.mark.parametrize("field,value", [
    ("FL_DATE", "03/02/2023"), ("FL_DATE", "2023-02-29"), ("FL_DATE", "2023-3-2"),
    ("OP_UNIQUE_CARRIER", "aa"), ("OP_UNIQUE_CARRIER", "AA "),
    ("ORIGIN", "JF"), ("DEST", "lax"), ("CRS_DEP_TIME", "0800"),
    ("CRS_DEP_TIME", 2400), ("CRS_DEP_TIME", 1260), ("CRS_DEP_TIME", True),
    ("CRS_DEP_TIME", math.inf), ("CRS_DEP_TIME", 800.5),
])
def test_identity_does_not_guess_malformed_dates_codes_or_clocks(field, value):
    with pytest.raises(ValueError):
        extract_flight_identity(dict(ROW, **{field: value}))


def test_csv_conversion_is_explicit_and_preserves_local_scheduled_clock():
    row = dict(OFFICIAL, Reporting_Airline=" AA ", CRSDepTime=" 0005 ")
    identity = extract_flight_identity(row, csv=True)
    assert identity["CRS_DEP_TIME"] == 5
    assert identity["OP_UNIQUE_CARRIER"] == "AA"
    with pytest.raises(ValueError):
        extract_flight_identity(row)


@pytest.mark.parametrize("change", [
    {"FL_DATE": "2023-03-03"}, {"OP_UNIQUE_CARRIER": "DL"},
    {"ORIGIN": "ATL"}, {"DEST": "ORD"}, {"CRS_DEP_TIME": 1200},
])
def test_reused_number_on_another_scheduled_flight_has_a_distinct_key(change):
    assert flight_key(ROW) != flight_key(dict(ROW, **change))


@pytest.mark.parametrize("delay,expected", [
    (-10, "on_time"), (14.999, "on_time"), (15, "moderate_delay"),
    (59.999, "moderate_delay"), (60, "severe_delay"), (75, "severe_delay"),
])
def test_true_arrival_delay_uses_exact_assignment_boundaries(delay, expected):
    parsed = parse_flight_label(dict(ROW, ARR_DELAY=delay, password="discard"), available_at=AVAILABLE)
    assert parsed["classification"] == expected
    assert set(parsed) == {"flight_identity", "classification", "available_at"}
    assert "password" not in parsed["flight_identity"]


def test_official_csv_outcome_columns_and_timezone_offsets_are_normalized():
    parsed = parse_flight_label(dict(OFFICIAL, ArrDelay=" 75.00 ", Cancelled="0.00", Diverted="0"),
                                csv=True, available_at="2023-03-03T11:00:00+01:00")
    assert parsed["classification"] == "severe_delay"
    assert parsed["available_at"] == "2023-03-03T10:00:00.000000Z"


def test_explicit_classification_and_delay_must_agree():
    assert parse_flight_label(dict(ROW, classification="severe_delay", ARR_DELAY=75),
                              available_at=AVAILABLE)["classification"] == "severe_delay"
    with pytest.raises(ValueError, match="conflicts"):
        parse_flight_label(dict(ROW, classification="on_time", ARR_DELAY=75), available_at=AVAILABLE)


@pytest.mark.parametrize("values", [
    {"ARR_DELAY": math.nan}, {"ARR_DELAY": True}, {"ARR_DELAY": "75"},
    {"classification": "unknown"}, {"classification": None},
    {"ARR_DELAY": 75, "ArrDelay": 75}, {"classification": "on_time", "CANCELLED": 1},
    {"classification": "on_time", "DIVERTED": 1},
    {"classification": "on_time", "Cancelled": False},
    {"classification": "on_time", "DIVERTED": math.nan},
    {"classification": "on_time", "CANCELLED": 0, "Cancelled": 0},
    {"classification": "on_time", "prediction_id": "internal:0"}, {},
])
def test_invalid_ambiguous_or_ineligible_truth_is_rejected(values):
    with pytest.raises(ValueError):
        parse_flight_label(dict(ROW, **values), available_at=AVAILABLE)


@pytest.mark.parametrize("values", [{"CANCELLED": 1}, {"Diverted": "1.00"}, {"Cancelled": " 1 "}])
def test_cancelled_or_diverted_outcome_is_distinguishable_from_malformed_input(values):
    # Importers skip and count these well-formed outcomes; they have no class.
    csv = any(isinstance(value, str) for value in values.values())
    row = dict(ROW, **values)
    if csv:
        row = {key: str(value) for key, value in row.items()}
    with pytest.raises(IneligibleFlight):
        parse_flight_label(row, available_at=AVAILABLE, csv=csv)
    for malformed in ({"CANCELLED": True}, {"DIVERTED": math.nan}, {"CANCELLED": 0, "Cancelled": 1}):
        with pytest.raises(ValueError) as error:
            parse_flight_label(dict(ROW, classification="on_time", **malformed), available_at=AVAILABLE)
        assert not isinstance(error.value, IneligibleFlight)


def test_availability_time_must_be_explicit_and_cannot_be_silently_overridden():
    row = dict(ROW, classification="on_time")
    with pytest.raises(ValueError, match="available_at"):
        parse_flight_label(row)
    with pytest.raises(ValueError):
        parse_flight_label(row, available_at="2023-03-03T10:00:00")
    with pytest.raises(ValueError, match="Conflicting"):
        parse_flight_label(dict(row, available_at=AVAILABLE), available_at="2023-03-04T10:00:00Z")
    assert parse_flight_label(dict(row, available_at=AVAILABLE),
                              available_at="2023-03-03T11:00:00+01:00")["available_at"].endswith("Z")
