
import asyncio
import logging
import math
import time

from typing import Optional, Sequence

from ..capture.capture_engine import CaptureEngine


logger = logging.getLogger("cybersentinel.agent.capture")


# =========================================================
# CAPTURE CONFIGURATION
# =========================================================

EXPECTED_FEATURE_COUNT = 70
MAX_CAPTURE_DURATION = 5


# =========================================================
# CAPTURE SCHEDULER
# =========================================================

class CaptureScheduler:
    """
    Coordinates on-demand network capture requests.

    Responsibilities:
    - Execute packet capture through CaptureEngine.
    - Extract and validate 70-feature flow vectors.
    - Share simultaneous capture requests.
    - Return captured features to the WebSocket client.

    This scheduler does NOT:
    - Calculate device trust.
    - Calculate network trust.
    - Calculate IP reputation.
    - Perform ML inference.
    - Make access decisions.
    - Maintain network assessment versions.
    - Perform continuous packet monitoring.
    """

    def __init__(self, capture_duration: int = 5):

        if not 1 <= capture_duration <= MAX_CAPTURE_DURATION:
            raise ValueError(
                "Capture duration must be between 1 and 5 seconds."
            )

        self.capture_duration = capture_duration

        self.capture_engine = CaptureEngine(
            max_duration=self.capture_duration
        )

        # Coordinates simultaneous capture requests.
        self._capture_lock = asyncio.Lock()

        # Holds the currently running capture task.
        self._capture_task: Optional[asyncio.Task] = None

    # =====================================================
    # FEATURE VALIDATION
    # =====================================================

    @staticmethod
    def validate_flows(
        flows: Sequence
    ) -> list[list[float]]:
        """
        Validate captured flow feature vectors.

        Every flow must contain exactly 70 finite numerical
        features in the trained model's expected order.
        """

        if not isinstance(flows, (list, tuple)) or not flows:
            raise ValueError(
                "No network flows were produced."
            )

        validated_flows = []

        for index, flow in enumerate(flows):

            if not isinstance(flow, (list, tuple)):
                raise ValueError(
                    f"Flow {index} is not a valid feature sequence."
                )

            if len(flow) != EXPECTED_FEATURE_COUNT:
                raise ValueError(
                    f"Flow {index} contains {len(flow)} features; "
                    f"expected {EXPECTED_FEATURE_COUNT}."
                )

            validated_flow = []

            for feature_index, feature in enumerate(flow):

                if isinstance(feature, bool):
                    raise ValueError(
                        f"Flow {index}, feature {feature_index}: "
                        "Boolean values are invalid."
                    )

                try:

                    value = float(feature)

                except (TypeError, ValueError, OverflowError) as exc:

                    raise ValueError(
                        f"Flow {index}, feature {feature_index}: "
                        "Invalid numerical value."
                    ) from exc

                if not math.isfinite(value):
                    raise ValueError(
                        f"Flow {index}, feature {feature_index}: "
                        "Non-finite value detected."
                    )

                validated_flow.append(value)

            validated_flows.append(validated_flow)

        return validated_flows

    # =====================================================
    # CAPTURE EXECUTION
    # =====================================================

    async def _perform_capture(self) -> dict:
        """
        Execute one packet capture operation.

        CaptureEngine performs packet collection and feature
        extraction. This method validates the resulting data.
        """

        try:

            logger.info(
                "Starting on-demand network capture. "
                "Duration: %s seconds.",
                self.capture_duration
            )

            started_at = time.monotonic()

            # Run blocking Scapy/CICFlowMeter operations
            # outside the asyncio event loop.
            result = await asyncio.to_thread(
                self.capture_engine.capture
            )

            elapsed = time.monotonic() - started_at

            logger.info(
                "Network capture processing completed in %.2f seconds.",
                elapsed
            )

            if not isinstance(result, dict):
                raise TypeError(
                    "Invalid capture engine response."
                )

            if result.get("status") != "success":
                raise RuntimeError(
                    result.get(
                        "message",
                        "Network capture failed."
                    )
                )

            # Validate the extracted model features.
            flows = self.validate_flows(
                result.get("flows")
            )

            logger.info(
                "Successfully extracted %s valid network flows.",
                len(flows)
            )

            return {
                "status": "success",
                "flows": flows,
                "flow_count": len(flows),
                "message": (
                    "Network capture completed successfully."
                )
            }

        except asyncio.CancelledError:
            logger.warning(
                "Network capture task was cancelled."
            )
            raise

        except Exception:

            logger.exception(
                "Network capture or feature validation failed."
            )

            return {
                "status": "unavailable",
                "flows": None,
                "flow_count": 0,
                "message": "Network capture failed."
            }

    # =====================================================
    # ON-DEMAND CAPTURE REQUEST
    # =====================================================

    async def request_assessment(self) -> dict:
        """
        Request network evidence for an access assessment.

        If multiple requests arrive while a capture is already
        running, they share that capture operation.

        A subsequent request after completion starts a fresh
        capture. No persistent evidence cache is maintained.
        """

        async with self._capture_lock:

            if (
                self._capture_task is None
                or self._capture_task.done()
            ):

                logger.info(
                    "Creating a new on-demand capture task."
                )

                self._capture_task = asyncio.create_task(
                    self._perform_capture()
                )

            else:

                logger.info(
                    "Joining an existing network capture task."
                )

            task = self._capture_task

        try:

            # Shield prevents cancellation of an individual
            # WebSocket request from cancelling shared capture.
            result = await asyncio.shield(task)

            return result

        finally:

            # Clear the completed task only if it is still
            # the active shared task.
            if task.done():

                async with self._capture_lock:

                    if self._capture_task is task:
                        self._capture_task = None


# =========================================================
# SHARED CAPTURE SCHEDULER
# =========================================================

capture_scheduler = CaptureScheduler(
    capture_duration=5
)
