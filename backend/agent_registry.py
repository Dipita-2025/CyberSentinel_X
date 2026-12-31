
import asyncio
import uuid

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket


# =========================================================
# NETWORK CAPTURE CONFIGURATION
# =========================================================

MAX_CAPTURE_DURATION = 5

# Maximum time allowed for sending the request and receiving
# the agent's processed feature response.
DEFAULT_CAPTURE_TIMEOUT = 25.0


# =========================================================
# AGENT CONNECTION
# =========================================================

@dataclass
class AgentConnection:

    device_id: str
    websocket: WebSocket

    connected_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    last_heartbeat: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    pending_requests: dict[str, asyncio.Future] = field(
        default_factory=dict
    )

    pending_request_types: dict[str, str] = field(
        default_factory=dict
    )

    send_lock: asyncio.Lock = field(
        default_factory=asyncio.Lock
    )


# =========================================================
# AGENT REGISTRY
# =========================================================

class AgentRegistry:

    def __init__(self):

        self._agents: dict[str, AgentConnection] = {}

        self._registry_lock = asyncio.Lock()

        # Prevent duplicate simultaneous captures for the
        # same device, user and application.
        self._capture_tasks: dict[
            tuple[str, str, str],
            asyncio.Task
        ] = {}

        self._capture_tasks_lock = asyncio.Lock()

    # =====================================================
    # CONNECTION REGISTRATION
    # =====================================================

    async def register(
        self,
        device_id: str,
        websocket: WebSocket
    ) -> AgentConnection:

        self._validate_device_id(device_id)

        connection = AgentConnection(
            device_id=device_id,
            websocket=websocket
        )

        async with self._registry_lock:

            existing = self._agents.get(device_id)

            self._agents[device_id] = connection

        if existing is not None:

            self._fail_pending_requests(
                existing,
                ConnectionError(
                    "Agent connection replaced by a new connection."
                )
            )

            try:
                await existing.websocket.close(
                    code=4001,
                    reason="Agent reconnected"
                )
            except Exception:
                pass

        return connection

    # =====================================================
    # CONNECTION REMOVAL
    # =====================================================

    async def unregister(
        self,
        device_id: str,
        websocket: WebSocket
    ):

        async with self._registry_lock:

            connection = self._agents.get(device_id)

            # Do not remove a newer connection when an older
            # WebSocket disconnects.
            if (
                connection is None
                or connection.websocket is not websocket
            ):
                return

            self._agents.pop(device_id, None)

        self._fail_pending_requests(
            connection,
            ConnectionError("Agent disconnected.")
        )

    @staticmethod
    def _fail_pending_requests(
        connection: AgentConnection,
        error: Exception
    ):

        pending = list(
            connection.pending_requests.values()
        )

        connection.pending_requests.clear()
        connection.pending_request_types.clear()

        for future in pending:

            if not future.done():
                future.set_exception(error)

    # =====================================================
    # CONNECTION STATUS
    # =====================================================

    async def get_agent(
        self,
        device_id: str
    ) -> AgentConnection | None:

        async with self._registry_lock:
            return self._agents.get(device_id)

    async def is_connected(
        self,
        device_id: str
    ) -> bool:

        return await self.get_agent(device_id) is not None

    async def get_connected_agents(self):

        async with self._registry_lock:

            return {
                device_id: {
                    "connected_at": connection.connected_at.isoformat(),
                    "last_heartbeat": connection.last_heartbeat.isoformat()
                }
                for device_id, connection in self._agents.items()
            }

    # =====================================================
    # HEARTBEAT
    # =====================================================

    async def update_heartbeat(
        self,
        device_id: str
    ) -> bool:

        connection = await self.get_agent(device_id)

        if connection is None:
            return False

        connection.last_heartbeat = datetime.now(timezone.utc)

        return True

    # =====================================================
    # VALIDATION
    # =====================================================

    @staticmethod
    def _validate_device_id(device_id: str):

        if (
            not isinstance(device_id, str)
            or not device_id.strip()
            or len(device_id) > 128
        ):
            raise ValueError("Invalid device ID")

    @staticmethod
    def _validate_timeout(timeout: float):

        if (
            isinstance(timeout, bool)
            or not isinstance(timeout, (int, float))
            or not 1 <= timeout <= 60
        ):
            raise ValueError("Invalid capture request timeout")

    @staticmethod
    def _validate_username(username: str):

        if (
            not isinstance(username, str)
            or not username.strip()
            or len(username) > 128
        ):
            raise ValueError("Invalid username")

    @staticmethod
    def _validate_application(application: str):

        if (
            not isinstance(application, str)
            or not application.strip()
            or len(application) > 256
        ):
            raise ValueError("Invalid application")

    # =====================================================
    # SHARED REQUEST SENDER
    # =====================================================

    async def _send_request(
        self,
        device_id: str,
        command: dict[str, Any],
        expected_response_type: str,
        timeout: float
    ) -> dict[str, Any]:

        connection = await self.get_agent(device_id)

        if connection is None:
            raise ConnectionError(
                f"No connected agent found for device: {device_id}"
            )

        request_id = str(uuid.uuid4())

        command["request_id"] = request_id
        command["device_id"] = device_id

        loop = asyncio.get_running_loop()

        result_future = loop.create_future()

        connection.pending_requests[request_id] = result_future

        connection.pending_request_types[request_id] = (
            expected_response_type
        )

        try:

            async with asyncio.timeout(timeout):

                async with connection.send_lock:

                    current = await self.get_agent(device_id)

                    if current is not connection:
                        raise ConnectionError(
                            "Agent connection changed before capture request."
                        )

                    await connection.websocket.send_json(command)

                result = await result_future

            if not isinstance(result, dict):
                raise ValueError("Invalid agent response")

            if result.get("type") != expected_response_type:
                raise ValueError("Unexpected agent response type")

            if result.get("request_id") != request_id:
                raise ValueError("Request ID mismatch")

            if result.get("device_id") != device_id:
                raise ValueError("Device ID mismatch")

            return result

        finally:

            connection.pending_requests.pop(
                request_id,
                None
            )

            connection.pending_request_types.pop(
                request_id,
                None
            )

            if not result_future.done():
                result_future.cancel()

    # =====================================================
    # NETWORK CAPTURE REQUEST
    # =====================================================

    async def request_capture(
        self,
        device_id: str,
        username: str,
        application: str,
        timeout: float = DEFAULT_CAPTURE_TIMEOUT
    ) -> dict[str, Any]:

        self._validate_device_id(device_id)
        self._validate_username(username)
        self._validate_application(application)
        self._validate_timeout(timeout)

        # Separate capture operations for different users
        # and applications.
        task_key = (
            device_id,
            username,
            application
        )

        async with self._capture_tasks_lock:

            existing_task = self._capture_tasks.get(task_key)

            if (
                existing_task is not None
                and not existing_task.done()
            ):

                task = existing_task

            else:

                task = asyncio.create_task(
                    self._perform_capture(
                        device_id=device_id,
                        username=username,
                        application=application,
                        timeout=float(timeout)
                    )
                )

                self._capture_tasks[task_key] = task

        try:

            return await asyncio.shield(task)

        finally:

            async with self._capture_tasks_lock:

                if (
                    self._capture_tasks.get(task_key) is task
                    and task.done()
                ):
                    self._capture_tasks.pop(
                        task_key,
                        None
                    )

    async def _perform_capture(
        self,
        device_id: str,
        username: str,
        application: str,
        timeout: float
    ) -> dict[str, Any]:

        command = {
            "type": "capture_request",
            "username": username,
            "application": application,
            "duration_seconds": MAX_CAPTURE_DURATION
        }

        return await self._send_request(
            device_id=device_id,
            command=command,
            expected_response_type="capture_result",
            timeout=timeout
        )

    # =====================================================
    # RESPONSE HANDLING
    # =====================================================

    async def handle_capture_result(
        self,
        device_id: str,
        message: dict[str, Any]
    ) -> bool:

        if not isinstance(message, dict):
            return False

        if message.get("type") != "capture_result":
            return False

        if message.get("device_id") != device_id:
            return False

        request_id = message.get("request_id")

        if (
            not isinstance(request_id, str)
            or not request_id
        ):
            return False

        connection = await self.get_agent(device_id)

        if connection is None:
            return False

        expected_type = connection.pending_request_types.get(
            request_id
        )

        if expected_type != "capture_result":
            return False

        future = connection.pending_requests.get(request_id)

        if future is None or future.done():
            return False

        future.set_result(message)

        return True


# =========================================================
# SHARED REGISTRY INSTANCE
# =========================================================

agent_registry = AgentRegistry()
