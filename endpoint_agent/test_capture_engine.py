
import logging
from unittest.mock import patch

from endpoint_agent.capture.capture_engine import CaptureEngine
from endpoint_agent.capture.feature_extractor import FeatureExtractionError


FEATURE_COUNT = 70


def create_flows(count=2):
    return [
        [float(index) for index in range(FEATURE_COUNT)]
        for _ in range(count)
    ]


class FakeFlowSession:

    def __init__(self, **kwargs):
        self.output_mode = kwargs.get("output_mode")
        self.output = kwargs.get("output")
        self.packets_count = 25
        self.flushed = False

    def process(self, packet):
        pass

    def get_flows(self):
        return ["fake-flow-1", "fake-flow-2"]

    def flush_flows(self):
        self.flushed = True


class EmptyFlowSession(FakeFlowSession):

    def get_flows(self):
        return []


class FakeSniffer:

    def __init__(self, **kwargs):
        self.interface = kwargs.get("iface")
        self.callback = kwargs.get("prn")
        self.store = kwargs.get("store")
        self.running = False
        self.stopped = False

    def start(self):
        self.running = True

    def stop(self):
        self.running = False
        self.stopped = True


def test_invalid_capture_durations():

    for duration in (0, -1, 6, 10):

        try:
            CaptureEngine(max_duration=duration)

        except ValueError:
            continue

        raise AssertionError(
            f"Invalid capture duration {duration} was accepted."
        )

    print("PASS: Invalid capture durations are rejected.")


def test_successful_capture():

    engine = CaptureEngine(
        max_duration=2,
        interface="TestInterface"
    )

    with (
        patch(
            "endpoint_agent.capture.capture_engine.FlowSession",
            FakeFlowSession
        ),
        patch(
            "endpoint_agent.capture.capture_engine.AsyncSniffer",
            side_effect=FakeSniffer
        ) as mock_sniffer,
        patch(
            "endpoint_agent.capture.capture_engine.time.sleep"
        ) as mock_sleep,
        patch(
            "endpoint_agent.capture.capture_engine.feature_extractor.extract_flows",
            return_value=create_flows()
        ) as mock_extract,
        patch.object(
            engine,
            "_resolve_interface",
            return_value="TestInterface"
        )
    ):

        result = engine.capture()

    assert result["status"] == "success"
    assert result["flow_count"] == 2
    assert result["captured_packets"] == 25
    assert result["interface"] == "TestInterface"
    assert len(result["flows"]) == 2

    assert all(
        len(flow) == FEATURE_COUNT
        for flow in result["flows"]
    )

    mock_sleep.assert_called_once_with(2)
    mock_extract.assert_called_once()

    mock_sniffer.assert_called_once()

    assert (
        mock_sniffer.call_args.kwargs["iface"]
        == "TestInterface"
    )

    assert mock_sniffer.call_args.kwargs["store"] is False

    print("PASS: Successful packet capture and feature extraction.")


def test_no_flows_captured():

    engine = CaptureEngine(
        max_duration=2,
        interface="TestInterface"
    )

    with (
        patch(
            "endpoint_agent.capture.capture_engine.FlowSession",
            EmptyFlowSession
        ),
        patch(
            "endpoint_agent.capture.capture_engine.AsyncSniffer",
            side_effect=FakeSniffer
        ),
        patch(
            "endpoint_agent.capture.capture_engine.time.sleep"
        ),
        patch.object(
            engine,
            "_resolve_interface",
            return_value="TestInterface"
        )
    ):

        result = engine.capture()

    assert result["status"] == "no_tcp_udp_flows"
    assert result["flows"] is None
    assert result["flow_count"] == 0
    assert result["captured_packets"] == 25

    assert "no TCP or UDP flows" in result["message"]

    print("PASS: Capture with no flows is handled correctly.")


def test_feature_extraction_failure():

    engine = CaptureEngine(
        max_duration=2,
        interface="TestInterface"
    )

    with (
        patch(
            "endpoint_agent.capture.capture_engine.FlowSession",
            FakeFlowSession
        ),
        patch(
            "endpoint_agent.capture.capture_engine.AsyncSniffer",
            side_effect=FakeSniffer
        ),
        patch(
            "endpoint_agent.capture.capture_engine.time.sleep"
        ),
        patch(
            "endpoint_agent.capture.capture_engine.feature_extractor.extract_flows",
            side_effect=FeatureExtractionError(
                "Simulated feature extraction failure"
            )
        ),
        patch.object(
            engine,
            "_resolve_interface",
            return_value="TestInterface"
        )
    ):

        result = engine.capture()

    assert result["status"] == "feature_extraction_error"
    assert result["flows"] is None
    assert result["flow_count"] == 0
    assert result["captured_packets"] == 25

    assert "Feature extraction failed" in result["message"]

    print("PASS: Feature extraction failures are handled correctly.")


def test_interface_detection_failure():

    engine = CaptureEngine(max_duration=2)

    with patch.object(
        engine,
        "_resolve_interface",
        side_effect=RuntimeError(
            "Simulated interface detection failure"
        )
    ):

        result = engine.capture()

    assert result["status"] == "interface_unavailable"
    assert result["flows"] is None
    assert result["flow_count"] == 0

    assert "Interface detection failed" in result["message"]

    print("PASS: Interface detection failures are handled correctly.")


def test_capture_lock():

    engine = CaptureEngine(
        max_duration=2,
        interface="TestInterface"
    )

    engine._capture_lock.acquire()

    try:
        result = engine.capture()

    finally:
        engine._capture_lock.release()

    assert result["status"] == "capture_busy"
    assert result["flows"] is None
    assert result["flow_count"] == 0

    assert "already running" in result["message"]

    print("PASS: Concurrent capture attempts are rejected.")


def test_capture_recovers_after_failure():

    engine = CaptureEngine(
        max_duration=2,
        interface="TestInterface"
    )

    with (
        patch(
            "endpoint_agent.capture.capture_engine.FlowSession",
            FakeFlowSession
        ),
        patch(
            "endpoint_agent.capture.capture_engine.AsyncSniffer",
            side_effect=FakeSniffer
        ),
        patch(
            "endpoint_agent.capture.capture_engine.time.sleep"
        ),
        patch(
            "endpoint_agent.capture.capture_engine.feature_extractor.extract_flows",
            side_effect=[
                RuntimeError("Simulated extraction failure"),
                create_flows(count=1)
            ]
        ),
        patch.object(
            engine,
            "_resolve_interface",
            return_value="TestInterface"
        )
    ):

        first_result = engine.capture()
        second_result = engine.capture()

    assert first_result["status"] == "capture_processing_error"
    assert first_result["flows"] is None

    assert second_result["status"] == "success"
    assert second_result["flow_count"] == 1
    assert len(second_result["flows"][0]) == FEATURE_COUNT

    print("PASS: Capture engine recovers after a failed capture.")


def main():

    logging.disable(logging.CRITICAL)

    print("\nRunning capture engine tests...\n")

    tests = [
        test_invalid_capture_durations,
        test_successful_capture,
        test_no_flows_captured,
        test_feature_extraction_failure,
        test_interface_detection_failure,
        test_capture_lock,
        test_capture_recovers_after_failure,
    ]

    try:

        for test in tests:
            test()

    finally:
        logging.disable(logging.NOTSET)

    print("\nAll 7 capture engine tests passed.\n")


if __name__ == "__main__":
    main()
