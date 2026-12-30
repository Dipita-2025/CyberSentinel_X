
from unittest.mock import patch

from endpoint_agent.capture.feature_extractor import (
    FeatureExtractor,
    FeatureExtractionError,
    FEATURE_COLUMNS,
    FEATURE_MAPPING,
    TIME_FEATURES,
    TIME_CONVERSION_FACTOR,
)


FEATURE_COUNT = 70


class FakeFlow:

    def __init__(self, data=None, error=None):
        self.data = data
        self.error = error

    def get_data(self):
        if self.error:
            raise self.error

        return self.data.copy() if self.data is not None else None


def create_valid_data():
    """Create valid CICFlowMeter data for all mapped fields."""

    data = {
        cic_name: 1.0
        for cic_name in FEATURE_MAPPING.values()
    }

    # Use identifiable values for time conversion tests.
    data["flow_duration"] = 1.5
    data["flow_iat_mean"] = 0.25
    data["fwd_iat_tot"] = 2.0
    data["bwd_iat_max"] = 0.75
    data["active_mean"] = 0.5
    data["idle_min"] = 0.125

    return data


def create_extractor():
    return FeatureExtractor()


def test_feature_configuration():

    extractor = create_extractor()

    assert len(FEATURE_COLUMNS) == FEATURE_COUNT
    assert len(FEATURE_MAPPING) == 69
    assert len(set(FEATURE_COLUMNS)) == FEATURE_COUNT

    assert (
        set(FEATURE_MAPPING) | {"CWE Flag Count"}
        == set(FEATURE_COLUMNS)
    )

    assert TIME_FEATURES.issubset(set(FEATURE_COLUMNS))

    print("PASS: Feature configuration contains exactly 70 ordered features.")


def test_successful_single_flow_extraction():

    extractor = create_extractor()
    flow = FakeFlow(create_valid_data())

    with patch.object(
        FeatureExtractor,
        "_count_cwr",
        return_value=3,
    ):

        features = extractor.extract_flow(flow)

    assert len(features) == FEATURE_COUNT
    assert all(isinstance(value, float) for value in features)

    assert all(
        isinstance(value, float)
        for value in features
    )

    assert features[FEATURE_COLUMNS.index("CWE Flag Count")] == 3.0

    print("PASS: Single flow produces exactly 70 numeric features.")


def test_feature_order():

    extractor = create_extractor()

    data = {
        cic_name: float(index + 1)
        for index, cic_name in enumerate(
            dict.fromkeys(FEATURE_MAPPING.values())
        )
    }

    flow = FakeFlow(data)

    with patch.object(
        FeatureExtractor,
        "_count_cwr",
        return_value=99,
    ):

        features = extractor.extract_flow(flow)

    assert len(features) == FEATURE_COUNT

    for model_name in FEATURE_COLUMNS:
        index = FEATURE_COLUMNS.index(model_name)

        if model_name == "CWE Flag Count":
            assert features[index] == 99.0
        else:
            cic_name = FEATURE_MAPPING[model_name]
            expected = float(
                list(dict.fromkeys(FEATURE_MAPPING.values())).index(cic_name) + 1
            )

            if model_name in TIME_FEATURES:
                expected *= TIME_CONVERSION_FACTOR

            assert features[index] == expected

    print("PASS: Feature values follow the exact model feature order.")


def test_time_conversion():

    extractor = create_extractor()
    flow = FakeFlow(create_valid_data())

    with patch.object(
        FeatureExtractor,
        "_count_cwr",
        return_value=0,
    ):

        features = extractor.extract_flow(flow)

    expected_values = {
        "Flow Duration": 1.5,
        "Flow IAT Mean": 0.25,
        "Fwd IAT Total": 2.0,
        "Bwd IAT Max": 0.75,
        "Active Mean": 0.5,
        "Idle Min": 0.125,
    }

    for name, original_value in expected_values.items():
        index = FEATURE_COLUMNS.index(name)

        assert features[index] == (
            original_value * TIME_CONVERSION_FACTOR
        )

    # Rates must not be converted.
    assert features[FEATURE_COLUMNS.index("Flow Bytes/s")] == 1.0
    assert features[FEATURE_COLUMNS.index("Flow Packets/s")] == 1.0

    print("PASS: Time features convert from seconds to microseconds.")


def test_cwr_flag_count():

    extractor = create_extractor()
    flow = FakeFlow(create_valid_data())

    with patch.object(
        FeatureExtractor,
        "_count_cwr",
        return_value=5,
    ) as cwr_mock:

        features = extractor.extract_flow(flow)

    cwr_mock.assert_called_once_with(flow)

    index = FEATURE_COLUMNS.index("CWE Flag Count")

    assert features[index] == 5.0

    print("PASS: CWR flag count is extracted independently.")


def test_multiple_flow_extraction():

    extractor = create_extractor()

    flows = [
        FakeFlow(create_valid_data()),
        FakeFlow(create_valid_data()),
        FakeFlow(create_valid_data()),
    ]

    with patch.object(
        FeatureExtractor,
        "_count_cwr",
        return_value=0,
    ):

        results = extractor.extract_flows(flows)

    assert len(results) == 3

    for features in results:
        assert len(features) == FEATURE_COUNT

    print("PASS: Multiple flows are extracted independently.")


def test_empty_flow_list():

    extractor = create_extractor()

    try:
        extractor.extract_flows([])

    except FeatureExtractionError:
        print("PASS: Empty flow lists are rejected.")
        return

    raise AssertionError("Empty flow list was accepted.")


def test_invalid_flow_object():

    extractor = create_extractor()

    invalid_flows = [
        None,
        object(),
    ]

    for flow in invalid_flows:

        try:
            extractor.extract_flow(flow)

        except FeatureExtractionError:
            continue

        raise AssertionError("Invalid flow object was accepted.")

    print("PASS: Invalid flow objects are rejected.")


def test_missing_feature():

    extractor = create_extractor()

    data = create_valid_data()
    del data["flow_duration"]

    flow = FakeFlow(data)

    with patch.object(
        FeatureExtractor,
        "_count_cwr",
        return_value=0,
    ):

        try:
            extractor.extract_flow(flow)

        except FeatureExtractionError as exc:
            assert "Missing CICFlowMeter field" in str(exc)

        else:
            raise AssertionError("Missing feature was accepted.")

    print("PASS: Missing CICFlowMeter fields are rejected.")


def test_boolean_feature_rejected():

    extractor = create_extractor()

    data = create_valid_data()
    data["dst_port"] = True

    with patch.object(
        FeatureExtractor,
        "_count_cwr",
        return_value=0,
    ):

        try:
            extractor.extract_flow(FakeFlow(data))

        except FeatureExtractionError:
            pass

        else:
            raise AssertionError("Boolean feature was accepted.")

    print("PASS: Boolean feature values are rejected.")


def test_non_numeric_feature_rejected():

    extractor = create_extractor()

    data = create_valid_data()
    data["dst_port"] = "invalid"

    with patch.object(
        FeatureExtractor,
        "_count_cwr",
        return_value=0,
    ):

        try:
            extractor.extract_flow(FakeFlow(data))

        except FeatureExtractionError:
            pass

        else:
            raise AssertionError("Non-numeric feature was accepted.")

    print("PASS: Non-numeric feature values are rejected.")


def test_non_finite_values_rejected():

    extractor = create_extractor()

    invalid_values = [
        float("nan"),
        float("inf"),
        float("-inf"),
    ]

    for invalid_value in invalid_values:

        data = create_valid_data()
        data["dst_port"] = invalid_value

        with patch.object(
            FeatureExtractor,
            "_count_cwr",
            return_value=0,
        ):

            try:
                extractor.extract_flow(FakeFlow(data))

            except FeatureExtractionError:
                continue

            raise AssertionError(
                f"Non-finite value {invalid_value} was accepted."
            )

    print("PASS: NaN and infinite feature values are rejected.")


def test_invalid_flow_statistics():

    extractor = create_extractor()

    invalid_flows = [
        FakeFlow(error=RuntimeError("Simulated CICFlowMeter error.")),
        FakeFlow(data=None),
    ]

    for flow in invalid_flows:

        with patch.object(
            FeatureExtractor,
            "_count_cwr",
            return_value=0,
        ):

            try:
                extractor.extract_flow(flow)

            except FeatureExtractionError:
                continue

            raise AssertionError(
                "Invalid CICFlowMeter statistics were accepted."
            )

    print("PASS: Invalid CICFlowMeter statistics are rejected.")


def test_invalid_cwr_count():

    extractor = create_extractor()
    flow = FakeFlow(create_valid_data())

    with patch.object(
        FeatureExtractor,
        "_count_cwr",
        side_effect=FeatureExtractionError(
            "CWR inspection failed."
        ),
    ):

        try:
            extractor.extract_flow(flow)

        except FeatureExtractionError:
            pass

        else:
            raise AssertionError("CWR inspection failure was accepted.")

    print("PASS: CWR inspection failures are rejected.")


def main():

    print("\nRunning feature extractor tests...\n")

    test_feature_configuration()
    test_successful_single_flow_extraction()
    test_feature_order()
    test_time_conversion()
    test_cwr_flag_count()
    test_multiple_flow_extraction()
    test_empty_flow_list()
    test_invalid_flow_object()
    test_missing_feature()
    test_boolean_feature_rejected()
    test_non_numeric_feature_rejected()
    test_non_finite_values_rejected()
    test_invalid_flow_statistics()
    test_invalid_cwr_count()

    print("\nAll feature extractor tests passed.")


if __name__ == "__main__":
    main()
