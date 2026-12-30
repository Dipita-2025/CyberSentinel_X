
from concurrent.futures import (
    Future,
    ThreadPoolExecutor,
    TimeoutError as FutureTimeoutError,
)
from threading import Lock


# Maximum number of device assessments running simultaneously.
MAX_CONCURRENT_ASSESSMENTS = 4

# Maximum time an access request waits for an assessment.
DEFAULT_ASSESSMENT_TIMEOUT = 15.0


# Dedicated workers for device assessments.
# This executor is independent of continuous network capture.
_assessment_executor = ThreadPoolExecutor(
    max_workers=MAX_CONCURRENT_ASSESSMENTS,
    thread_name_prefix="device-assessment",
)

# Tracks assessments using (username, device_id) as the key.
_assessments: dict[tuple[str, str], Future] = {}

# Protects the assessment registry from concurrent access.
_assessment_lock = Lock()


def _get_assessment_key(username: str, device_id: str):
    """Create a consistent key for a user's device assessment."""

    if not username or not username.strip():
        raise ValueError("Username is required.")

    if not device_id or not device_id.strip():
        raise ValueError("Device ID is required.")

    return username.strip(), device_id.strip()


def schedule_device_assessment(
    username: str,
    device_id: str,
    assessment_function,
    *args,
    force: bool = False,
    **kwargs,
) -> Future:
    """
    Schedule a device assessment without blocking the caller.

    If an assessment for the same user and device is already
    running, reuse its Future instead of starting another one.

    Set force=True when a new assessment is explicitly required
    after a previous assessment has completed.
    """

    if not callable(assessment_function):
        raise TypeError("assessment_function must be callable.")

    key = _get_assessment_key(username, device_id)

    with _assessment_lock:

        existing_future = _assessments.get(key)

        if existing_future is not None:

            # Reuse an assessment that is still running.
            if not existing_future.done():
                return existing_future

            # Reuse the previous result unless reassessment
            # was explicitly requested.
            if not force:
                return existing_future

        future = _assessment_executor.submit(
            assessment_function,
            *args,
            **kwargs,
        )

        _assessments[key] = future

        return future


def get_device_assessment_future(
    username: str,
    device_id: str,
):
    """Retrieve an existing assessment Future, if available."""

    key = _get_assessment_key(username, device_id)

    with _assessment_lock:
        return _assessments.get(key)


def wait_for_device_assessment(
    username: str,
    device_id: str,
    timeout: float = DEFAULT_ASSESSMENT_TIMEOUT,
):
    """
    Wait for a scheduled device assessment.

    Returns a structured result instead of treating timeout
    or processing failures as successful assessments.
    """

    if timeout <= 0:
        raise ValueError("Assessment timeout must be positive.")

    future = get_device_assessment_future(
        username,
        device_id,
    )

    if future is None:
        return {
            "status": "not_scheduled",
            "message": "No device assessment has been scheduled.",
            "result": None,
        }

    try:
        result = future.result(timeout=timeout)

        return {
            "status": "completed",
            "message": "Device assessment completed.",
            "result": result,
        }

    except FutureTimeoutError:
        return {
            "status": "pending",
            "message": "Device assessment is still running.",
            "result": None,
        }

    except Exception as error:
        return {
            "status": "failed",
            "message": "Device assessment failed.",
            "error": str(error),
            "result": None,
        }


def clear_device_assessment(
    username: str,
    device_id: str,
):
    """
    Remove a completed assessment from the in-memory registry.

    Running assessments cannot be removed through this function.
    """

    key = _get_assessment_key(username, device_id)

    with _assessment_lock:

        future = _assessments.get(key)

        if future is None:
            return False

        if not future.done():
            return False

        del _assessments[key]

        return True
