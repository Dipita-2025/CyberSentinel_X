
import logging
import os
import re
import tempfile
import threading
import time

from pathlib import Path
from typing import Optional

from scapy.all import AsyncSniffer, get_if_list
from cicflowmeter.flow_session import FlowSession

try:
    from .feature_extractor import (
        feature_extractor,
        FeatureExtractionError,
    )
    from ..monitoring.network_monitor import network_monitor

except ImportError:
    from feature_extractor import (
        feature_extractor,
        FeatureExtractionError,
    )
    from monitoring.network_monitor import network_monitor


logger = logging.getLogger("cybersentinel.agent.capture")


class CaptureEngine:

    def __init__(
        self,
        max_duration: int = 5,
        interface: Optional[str] = None,
    ):
        if not 1 <= max_duration <= 5:
            raise ValueError(
                "Capture duration must be between 1 and 5 seconds."
            )

        self.max_duration = max_duration
        self.interface = interface
        self._capture_lock = threading.Lock()

    @staticmethod
    def _normalize_guid(value: str) -> str:
        if not isinstance(value, str):
            return ""

        return re.sub(r"[^a-f0-9]", "", value.casefold())

    @staticmethod
    def _normalize_npcap_name(value: str) -> str:
        return value.strip().casefold()

    def _resolve_windows_interface(self, active_interface):

        from scapy.arch.windows import get_windows_if_list

        adapters = get_windows_if_list()
        available_interfaces = get_if_list()

        windows_matches = [
            adapter
            for adapter in adapters
            if str(adapter.get("name") or "").casefold()
            == active_interface.casefold()
        ]

        if len(windows_matches) != 1:
            raise RuntimeError(
                "Could not uniquely identify Windows adapter "
                f"{active_interface!r}. "
                f"Matches found: {len(windows_matches)}"
            )

        adapter = windows_matches[0]
        adapter_guid = adapter.get("guid")

        if not adapter_guid:
            raise RuntimeError(
                "Windows adapter GUID is unavailable."
            )

        expected_guid = self._normalize_guid(adapter_guid)

        if not expected_guid:
            raise RuntimeError("Windows adapter GUID is invalid.")

        expected_npcap = (
            rf"\Device\NPF_{{{adapter_guid.strip('{}')}}}"
        )

        available_map = {
            self._normalize_npcap_name(name): name
            for name in available_interfaces
        }

        resolved = available_map.get(
            self._normalize_npcap_name(expected_npcap)
        )

        if resolved:
            return resolved

        guid_matches = []

        for interface_name in available_interfaces:

            if not interface_name.casefold().startswith(
                r"\device\npf_"
            ):
                continue

            npcap_guid = interface_name.split("_", 1)[-1]

            if self._normalize_guid(npcap_guid) == expected_guid:
                guid_matches.append(interface_name)

        if len(guid_matches) == 1:
            return guid_matches[0]

        raise RuntimeError(
            "Could not match the active Windows adapter to an "
            "Npcap interface. "
            f"Adapter={active_interface!r}, "
            f"GUID={adapter_guid!r}, "
            f"Available Npcap interfaces={available_interfaces!r}"
        )

    def _resolve_interface(self):

        if self.interface and self.interface.startswith(
            r"\Device\NPF_"
        ):

            available = {
                name.casefold(): name
                for name in get_if_list()
            }

            resolved = available.get(self.interface.casefold())

            if not resolved:
                raise RuntimeError(
                    "Configured Npcap interface is unavailable."
                )

            return resolved

        snapshot = network_monitor.get_snapshot()

        if not isinstance(snapshot, dict):
            raise RuntimeError(
                "Network monitor returned invalid interface information."
            )

        active_interface = (
            self.interface
            or snapshot.get("active_interface", "")
        )

        available_network_interfaces = (
            snapshot.get("interfaces", ())
        )

        if not active_interface:
            raise RuntimeError(
                "Active network interface could not be detected."
            )

        if (
            not self.interface
            and active_interface not in available_network_interfaces
        ):
            raise RuntimeError(
                "Detected interface is not present in the active "
                "network interface list."
            )

        if os.name == "nt":

            resolved = self._resolve_windows_interface(
                active_interface
            )

            logger.info(
                "Resolved Windows adapter %s to Npcap interface %s",
                active_interface,
                resolved,
            )

            return resolved

        available_interfaces = get_if_list()

        available_map = {
            name.casefold(): name
            for name in available_interfaces
        }

        resolved = available_map.get(active_interface.casefold())

        if not resolved:
            raise RuntimeError(
                f"Scapy interface {active_interface!r} is unavailable."
            )

        return resolved

    def capture(self):

        if not self._capture_lock.acquire(blocking=False):
            return self._unavailable(
                "Another capture is already running.",
                status="capture_busy",
            )

        pipeline_started = time.perf_counter()

        sniffer = None
        session = None
        captured_packets = 0
        result = None

        try:

            try:
                active_interface = self._resolve_interface()

            except Exception as exc:

                logger.exception(
                    "Network interface resolution failed."
                )

                return self._unavailable(
                    f"Interface detection failed: {exc}",
                    status="interface_unavailable",
                )

            logger.info(
                "Starting packet capture on %s for %s seconds.",
                active_interface,
                self.max_duration,
            )

            with tempfile.TemporaryDirectory(
                prefix="cybersentinel_capture_"
            ) as temp_dir:

                output_file = Path(temp_dir) / "flows.csv"

                try:
                    session = FlowSession(
                        output_mode="csv",
                        output=str(output_file),
                        fields=None,
                        verbose=False,
                    )

                except Exception as exc:
                    return self._unavailable(
                        f"Flow session initialization failed: {exc}",
                        status="flow_session_error",
                    )

                try:
                    sniffer = AsyncSniffer(
                        iface=active_interface,
                        prn=session.process,
                        store=False,
                    )

                    sniffer.start()

                except Exception as exc:
                    return self._unavailable(
                        f"Packet capture startup failed: {exc}",
                        status="capture_start_error",
                    )

                try:
                    time.sleep(self.max_duration)

                finally:

                    if sniffer is not None:
                        try:
                            if sniffer.running:
                                sniffer.stop()

                        except Exception as exc:
                            result = self._unavailable(
                                f"Could not stop packet capture: {exc}",
                                captured_packets,
                                status="capture_stop_error",
                            )

                        finally:
                            sniffer = None

                captured_packets = session.packets_count

                logger.info(
                    "Packets captured: %s",
                    captured_packets,
                )

                if result is None and captured_packets == 0:
                    result = self._unavailable(
                        "No network packets were observed during "
                        "the capture window. Generate network traffic "
                        "and retry.",
                        captured_packets,
                        status="no_traffic_detected",
                    )

                if result is None:

                    try:
                        flows = list(session.get_flows())

                        if not flows:
                            result = self._unavailable(
                                "Packets were captured, but no TCP or "
                                "UDP flows were produced.",
                                captured_packets,
                                status="no_tcp_udp_flows",
                            )

                        else:

                            feature_vectors = (
                                feature_extractor.extract_flows(flows)
                            )

                            if not feature_vectors:
                                result = self._unavailable(
                                    "Flows were captured, but no usable "
                                    "feature vectors were produced.",
                                    captured_packets,
                                    status="no_valid_features",
                                )

                            else:
                                result = {
                                    "status": "success",
                                    "flows": feature_vectors,
                                    "captured_packets": captured_packets,
                                    "flow_count": len(feature_vectors),
                                    "interface": active_interface,
                                    "message": (
                                        "Capture completed successfully."
                                    ),
                                }

                    except FeatureExtractionError as exc:
                        result = self._unavailable(
                            f"Feature extraction failed: {exc}",
                            captured_packets,
                            status="feature_extraction_error",
                        )

                    except Exception as exc:
                        result = self._unavailable(
                            f"Capture processing failed: {exc}",
                            captured_packets,
                            status="capture_processing_error",
                        )

                try:
                    session.flush_flows()

                except Exception as exc:
                    result = self._unavailable(
                        f"Could not finalize flow session: {exc}",
                        captured_packets,
                        status="flow_finalization_error",
                    )

            logger.info(
                "Total capture pipeline completed in %.2f seconds.",
                time.perf_counter() - pipeline_started,
            )

            return result or self._unavailable(
                "Capture did not produce a result.",
                captured_packets,
            )

        except Exception as exc:

            logger.exception("Unexpected capture engine error.")

            return self._unavailable(
                f"Capture engine error: {exc}",
                captured_packets,
                status="capture_engine_error",
            )

        finally:

            if sniffer is not None:

                try:
                    if sniffer.running:
                        sniffer.stop()

                except Exception:
                    logger.exception(
                        "Final sniffer cleanup failed."
                    )

            self._capture_lock.release()

    @staticmethod
    def _unavailable(
        message,
        captured_packets=0,
        status="unavailable",
    ):

        return {
            "status": status,
            "flows": None,
            "message": message,
            "captured_packets": captured_packets,
            "flow_count": 0,
        }


capture_engine = CaptureEngine(max_duration=5)
