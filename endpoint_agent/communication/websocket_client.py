
import asyncio
import json
import logging
import random

from websockets.asyncio.client import connect

from ..config import config
from ..assessment.capture_scheduler import capture_scheduler


logger = logging.getLogger("cybersentinel.agent.websocket")


class AgentWebSocketClient:
    """
    Maintains authenticated communication with the CyberSentinel
    backend and handles on-demand network capture requests.

    The endpoint agent is responsible only for:
    - Packet capture.
    - CICFlowMeter flow processing.
    - 70-feature extraction.
    - Returning network evidence to the backend.

    All security assessments and access decisions are performed
    exclusively by the backend.
    """

    def __init__(self):

        self.websocket = None
        self.running = False

        self.heartbeat_interval = config.heartbeat_interval

        self.reconnect_initial_delay = (
            config.reconnect_initial_delay
        )

        self.reconnect_max_delay = (
            config.reconnect_max_delay
        )

        self._send_lock = asyncio.Lock()

        # Track concurrent WebSocket request handlers.
        self._handler_tasks = set()

    # =====================================================
    # SAFE MESSAGE SENDING
    # =====================================================

    async def send_message(self, message):
        """
        Send a JSON message through the active WebSocket.

        NaN and Infinity are prohibited in outgoing messages.
        """

        if self.websocket is None:
            raise ConnectionError(
                "WebSocket is not connected."
            )

        payload = json.dumps(
            message,
            allow_nan=False
        )

        async with self._send_lock:

            websocket = self.websocket

            if websocket is None:
                raise ConnectionError(
                    "WebSocket is not connected."
                )

            await websocket.send(payload)

    # =====================================================
    # CONNECTION
    # =====================================================

    async def connect(self):
        """
        Establish an authenticated connection with the backend.
        """

        if not config.device_id or not config.agent_token:
            raise ValueError(
                "Agent device ID or authentication token is missing."
            )

        headers = {
            "X-Device-ID": config.device_id,
            "X-Agent-Token": config.agent_token,
        }

        self.websocket = await connect(
            config.websocket_url,
            additional_headers=headers,
            open_timeout=10,
            close_timeout=5,
            ping_interval=20,
            ping_timeout=20,
            max_size=2 * 1024 * 1024,
        )

        logger.info(
            "Connected to CyberSentinel backend. Device=%s",
            config.device_id
        )

    # =====================================================
    # HEARTBEAT
    # =====================================================

    async def send_heartbeat(self):
        """
        Periodically notify the backend that the agent
        connection is active.
        """

        while self.running and self.websocket is not None:

            await self.send_message({
                "type": "heartbeat",
                "device_id": config.device_id,
            })

            await asyncio.sleep(
                self.heartbeat_interval
            )

    # =====================================================
    # CAPTURE REQUEST VALIDATION
    # =====================================================

    @staticmethod
    def validate_capture_request(message):
        """
        Validate a capture request received from the backend.

        The backend selects the agent. The agent independently
        verifies the request's device ID and capture duration.
        """

        if not isinstance(message, dict):
            return False

        request_id = message.get("request_id")
        requested_device = message.get("device_id")
        duration = message.get("duration_seconds")

        username = message.get("username")
        application = message.get("application")

        # Request ID validation.
        if (
            not isinstance(request_id, str)
            or not request_id.strip()
            or len(request_id) > 128
        ):
            return False

        # Device identity validation.
        if requested_device != config.device_id:
            return False

        # Only the configured five-second capture is accepted.
        if (
            isinstance(duration, bool)
            or not isinstance(duration, (int, float))
            or duration != 5
        ):
            return False

        # Username validation.
        if (
            not isinstance(username, str)
            or not username.strip()
            or len(username) > 256
        ):
            return False

        # Application validation.
        if (
            not isinstance(application, str)
            or not application.strip()
            or len(application) > 256
        ):
            return False

        return True

    # =====================================================
    # CAPTURE REQUEST HANDLING
    # =====================================================

    async def handle_capture_request(self, message):
        """
        Execute an on-demand capture request.

        The scheduler coordinates simultaneous capture requests.
        It returns feature vectors extracted by CaptureEngine.
        """

        if not self.validate_capture_request(message):

            logger.warning(
                "Rejected invalid network capture request."
            )

            return

        request_id = message["request_id"]

        username = message["username"]
        application = message["application"]

        logger.info(
            "Network capture requested. "
            "Request=%s User=%s Application=%s",
            request_id,
            username,
            application,
        )

        try:

            # No device posture or network state assessment.
            # Only on-demand packet capture and feature extraction.
            result = await capture_scheduler.request_assessment()

            if not isinstance(result, dict):
                raise TypeError(
                    "Invalid capture scheduler response."
                )

            status = result.get("status")

            if status not in ("success", "unavailable"):
                raise ValueError(
                    "Unexpected capture result status."
                )

            response = {
                "type": "capture_result",
                "request_id": request_id,
                "device_id": config.device_id,
                "status": status,
                "flows": result.get("flows"),
                "flow_count": result.get("flow_count", 0),
                "message": result.get("message"),
            }

            # Ensure the response can be serialized safely.
            json.dumps(
                response,
                allow_nan=False
            )

        except asyncio.CancelledError:

            logger.warning(
                "Capture request handler cancelled. Request=%s",
                request_id,
            )

            raise

        except Exception:

            logger.exception(
                "Network capture failed. Request=%s",
                request_id,
            )

            response = {
                "type": "capture_result",
                "request_id": request_id,
                "device_id": config.device_id,
                "status": "unavailable",
                "flows": None,
                "flow_count": 0,
                "message": "Network capture failed.",
            }

        # Send the result to the backend.
        try:

            logger.info(
                "Sending capture result. "
                "Request=%s Status=%s FlowCount=%s",
                request_id,
                response["status"],
                response["flow_count"],
            )

            await self.send_message(response)

            logger.info(
                "Capture result sent successfully. Request=%s",
                request_id,
            )

        except asyncio.CancelledError:
            raise

        except Exception:

            logger.exception(
                "Failed to send capture result. Request=%s",
                request_id,
            )

            raise

    # =====================================================
    # MESSAGE DISPATCH
    # =====================================================

    async def _handle_message(self, message):
        """
        Dispatch supported backend messages.

        Only capture_request is supported.
        """

        try:

            if not isinstance(message, dict):
                logger.warning(
                    "Rejected non-object backend message."
                )
                return

            message_type = message.get("type")

            if message_type == "capture_request":

                await self.handle_capture_request(message)

            else:

                logger.warning(
                    "Received unsupported backend message: %s",
                    message_type,
                )

        except asyncio.CancelledError:
            raise

        except Exception:

            logger.exception(
                "WebSocket message handler failed."
            )

    # =====================================================
    # MESSAGE LISTENER
    # =====================================================

    async def listen(self):
        """
        Listen for backend messages.

        Each capture request runs in its own asyncio task,
        allowing heartbeat and other requests to continue.
        """

        if self.websocket is None:
            raise ConnectionError(
                "WebSocket is not connected."
            )

        websocket = self.websocket

        async for raw_message in websocket:

            try:

                message = json.loads(raw_message)

            except (json.JSONDecodeError, TypeError):

                logger.warning(
                    "Received invalid backend JSON message."
                )

                continue

            if not isinstance(message, dict):

                logger.warning(
                    "Received unsupported backend message format."
                )

                continue

            task = asyncio.create_task(
                self._handle_message(message)
            )

            self._handler_tasks.add(task)

            task.add_done_callback(
                self._handler_tasks.discard
            )

    # =====================================================
    # CONNECTION SESSION
    # =====================================================

    async def run_session(self):
        """
        Manage one WebSocket connection session.

        Starts heartbeat and message listening concurrently.
        """

        await self.connect()

        heartbeat_task = asyncio.create_task(
            self.send_heartbeat()
        )

        try:

            await self.listen()

        finally:

            # Stop heartbeat.
            heartbeat_task.cancel()

            await asyncio.gather(
                heartbeat_task,
                return_exceptions=True,
            )

            # Stop request handlers belonging to this session.
            handler_tasks = list(
                self._handler_tasks
            )

            for task in handler_tasks:
                task.cancel()

            if handler_tasks:

                await asyncio.gather(
                    *handler_tasks,
                    return_exceptions=True,
                )

            self._handler_tasks.clear()

            # Close the current connection.
            websocket = self.websocket

            self.websocket = None

            if websocket is not None:

                try:
                    await websocket.close()

                except Exception:

                    logger.exception(
                        "Error closing WebSocket connection."
                    )

    # =====================================================
    # AUTOMATIC RECONNECTION
    # =====================================================

    async def start(self):
        """
        Maintain the backend connection with exponential
        reconnect delay and random jitter.
        """

        self.running = True

        delay = self.reconnect_initial_delay

        while self.running:

            try:

                logger.info(
                    "Connecting to CyberSentinel backend..."
                )

                await self.run_session()

                # Reset backoff after a normal session exit.
                delay = self.reconnect_initial_delay

            except asyncio.CancelledError:

                logger.info(
                    "Agent WebSocket client stopped."
                )

                raise

            except Exception:

                logger.exception(
                    "Agent WebSocket connection failed."
                )

            if not self.running:
                break

            retry_delay = min(
                delay + random.uniform(
                    0,
                    delay * 0.2
                ),
                self.reconnect_max_delay,
            )

            logger.warning(
                "Reconnecting in %.1f seconds.",
                retry_delay,
            )

            await asyncio.sleep(
                retry_delay
            )

            delay = min(
                delay * 2,
                self.reconnect_max_delay,
            )

    # =====================================================
    # STOP
    # =====================================================

    async def stop(self):
        """
        Gracefully stop the WebSocket client.
        """

        self.running = False

        websocket = self.websocket

        if websocket is not None:

            await websocket.close()


# =========================================================
# SHARED CLIENT INSTANCE
# =========================================================

agent_websocket_client = AgentWebSocketClient()
