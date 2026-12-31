
import asyncio
import math

from endpoint_agent.assessment.capture_scheduler import (
    CaptureScheduler,
)


FEATURE_COUNT = 70


def create_flows(count=2):
    return [
        [float(index) for index in range(FEATURE_COUNT)]
        for _ in range(count)
    ]


def create_scheduler():
    return CaptureScheduler(capture_duration=5)


async def test_successful_capture():

    scheduler = create_scheduler()
    capture_count = 0

    def fake_capture():
        nonlocal capture_count
        capture_count += 1

        return {
            "status": "success",
            "flows": create_flows(2),
        }

    scheduler.capture_engine.capture = fake_capture

    result = await scheduler.request_assessment()

    assert result["status"] == "success"
    assert result["flow_count"] == 2
    assert len(result["flows"]) == 2
    assert all(
        len(flow) == FEATURE_COUNT
        for flow in result["flows"]
    )
    assert capture_count == 1

    print("PASS: Successful on-demand capture.")


async def test_concurrent_requests():

    scheduler = create_scheduler()
    capture_count = 0

    def fake_capture():
        nonlocal capture_count
        capture_count += 1

        import time
        time.sleep(0.2)

        return {
            "status": "success",
            "flows": create_flows(3),
        }

    scheduler.capture_engine.capture = fake_capture

    results = await asyncio.gather(
        *[
            scheduler.request_assessment()
            for _ in range(5)
        ]
    )

    assert capture_count == 1
    assert len(results) == 5

    assert all(
        result["status"] == "success"
        for result in results
    )

    assert all(
        result["flow_count"] == 3
        for result in results
    )

    print("PASS: Concurrent requests share one capture.")


async def test_subsequent_request_starts_fresh_capture():

    scheduler = create_scheduler()
    capture_count = 0

    def fake_capture():
        nonlocal capture_count
        capture_count += 1

        return {
            "status": "success",
            "flows": create_flows(1),
        }

    scheduler.capture_engine.capture = fake_capture

    first = await scheduler.request_assessment()
    second = await scheduler.request_assessment()

    assert first["status"] == "success"
    assert second["status"] == "success"
    assert capture_count == 2

    print("PASS: Subsequent request starts a fresh capture.")


async def test_failed_capture():

    scheduler = create_scheduler()

    def fake_capture():
        return {
            "status": "unavailable",
            "message": "Simulated capture failure.",
        }

    scheduler.capture_engine.capture = fake_capture

    result = await scheduler.request_assessment()

    assert result["status"] == "unavailable"
    assert result["flows"] is None
    assert result["flow_count"] == 0

    print("PASS: Failed capture handled correctly.")


async def test_invalid_feature_count():

    scheduler = create_scheduler()

    invalid_flows = create_flows(1)
    invalid_flows[0].pop()

    def fake_capture():
        return {
            "status": "success",
            "flows": invalid_flows,
        }

    scheduler.capture_engine.capture = fake_capture

    result = await scheduler.request_assessment()

    assert result["status"] == "unavailable"
    assert result["flows"] is None

    print("PASS: Invalid feature count rejected.")


async def test_non_finite_feature():

    scheduler = create_scheduler()

    flows = create_flows(1)
    flows[0][10] = math.nan

    def fake_capture():
        return {
            "status": "success",
            "flows": flows,
        }

    scheduler.capture_engine.capture = fake_capture

    result = await scheduler.request_assessment()

    assert result["status"] == "unavailable"

    print("PASS: Non-finite feature rejected.")


def test_invalid_capture_duration():

    invalid_durations = [0, -1, 6, 10]

    for duration in invalid_durations:

        try:
            CaptureScheduler(capture_duration=duration)

        except ValueError:
            continue

        raise AssertionError(
            f"Invalid duration {duration} was accepted."
        )

    print("PASS: Invalid capture durations rejected.")


async def run_async_tests():

    await test_successful_capture()
    await test_concurrent_requests()
    await test_subsequent_request_starts_fresh_capture()
    await test_failed_capture()
    await test_invalid_feature_count()
    await test_non_finite_feature()


def main():

    print("\nRunning on-demand capture scheduler tests...\n")

    test_invalid_capture_duration()

    asyncio.run(run_async_tests())

    print("\nAll capture scheduler tests passed.")


if __name__ == "__main__":
    main()
