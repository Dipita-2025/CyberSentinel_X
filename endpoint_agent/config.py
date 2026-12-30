
import os
from pathlib import Path
from dataclasses import dataclass
from urllib.parse import urlparse
from dotenv import load_dotenv


# Load endpoint_agent/.env
AGENT_ROOT = Path(__file__).resolve().parent
ENV_FILE = AGENT_ROOT / ".env"

load_dotenv(ENV_FILE)


@dataclass(frozen=True)
class AgentConfig:
    backend_url: str
    websocket_url: str

    device_id: str
    agent_token: str

    heartbeat_interval: int = 20
    reconnect_initial_delay: int = 2
    reconnect_max_delay: int = 60

    max_capture_duration: int = 5
    expected_feature_count: int = 70


def load_config() -> AgentConfig:

    backend_url = os.getenv(
        "CYBERSENTINEL_BACKEND_URL",
        "http://127.0.0.1:8000"
    ).strip().rstrip("/")

    parsed_url = urlparse(backend_url)

    if parsed_url.scheme not in ("http", "https"):
        raise ValueError(
            "Backend URL must use http or https."
        )

    if not parsed_url.netloc:
        raise ValueError("Invalid backend URL.")

    if parsed_url.username or parsed_url.password:
        raise ValueError(
            "Credentials must not be embedded in the backend URL."
        )

    websocket_scheme = (
        "wss" if parsed_url.scheme == "https" else "ws"
    )

    websocket_url = (
        f"{websocket_scheme}://{parsed_url.netloc}/agent/ws"
    )

    return AgentConfig(
        backend_url=backend_url,
        websocket_url=websocket_url,
        device_id=os.getenv(
            "CYBERSENTINEL_DEVICE_ID", ""
        ).strip(),
        agent_token=os.getenv(
            "CYBERSENTINEL_AGENT_TOKEN", ""
        ).strip(),
    )


config = load_config()
