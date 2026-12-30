
import math
from typing import Sequence

from scapy.layers.inet import TCP


# =========================================================
# MODEL FEATURE CONFIGURATION
# =========================================================

# Exact feature order expected by the trained XGBoost model.
FEATURE_COLUMNS = [
    "Destination Port",
    "Flow Duration",
    "Total Fwd Packets",
    "Total Backward Packets",
    "Total Length of Fwd Packets",
    "Total Length of Bwd Packets",
    "Fwd Packet Length Max",
    "Fwd Packet Length Min",
    "Fwd Packet Length Mean",
    "Fwd Packet Length Std",
    "Bwd Packet Length Max",
    "Bwd Packet Length Min",
    "Bwd Packet Length Mean",
    "Bwd Packet Length Std",
    "Flow Bytes/s",
    "Flow Packets/s",
    "Flow IAT Mean",
    "Flow IAT Std",
    "Flow IAT Max",
    "Flow IAT Min",
    "Fwd IAT Total",
    "Fwd IAT Mean",
    "Fwd IAT Std",
    "Fwd IAT Max",
    "Fwd IAT Min",
    "Bwd IAT Total",
    "Bwd IAT Mean",
    "Bwd IAT Std",
    "Bwd IAT Max",
    "Bwd IAT Min",
    "Fwd PSH Flags",
    "Fwd URG Flags",
    "Fwd Header Length",
    "Bwd Header Length",
    "Fwd Packets/s",
    "Bwd Packets/s",
    "Min Packet Length",
    "Max Packet Length",
    "Packet Length Mean",
    "Packet Length Std",
    "Packet Length Variance",
    "FIN Flag Count",
    "SYN Flag Count",
    "RST Flag Count",
    "PSH Flag Count",
    "ACK Flag Count",
    "URG Flag Count",
    "CWE Flag Count",
    "ECE Flag Count",
    "Down/Up Ratio",
    "Average Packet Size",
    "Avg Fwd Segment Size",
    "Avg Bwd Segment Size",
    "Fwd Header Length.1",
    "Subflow Fwd Packets",
    "Subflow Fwd Bytes",
    "Subflow Bwd Packets",
    "Subflow Bwd Bytes",
    "Init_Win_bytes_forward",
    "Init_Win_bytes_backward",
    "act_data_pkt_fwd",
    "min_seg_size_forward",
    "Active Mean",
    "Active Std",
    "Active Max",
    "Active Min",
    "Idle Mean",
    "Idle Std",
    "Idle Max",
    "Idle Min",
]


EXPECTED_FEATURE_COUNT = 70


# =========================================================
# CICFLOWMETER FEATURE MAPPING
# =========================================================

FEATURE_MAPPING = {
    "Destination Port": "dst_port",
    "Flow Duration": "flow_duration",
    "Total Fwd Packets": "tot_fwd_pkts",
    "Total Backward Packets": "tot_bwd_pkts",
    "Total Length of Fwd Packets": "totlen_fwd_pkts",
    "Total Length of Bwd Packets": "totlen_bwd_pkts",
    "Fwd Packet Length Max": "fwd_pkt_len_max",
    "Fwd Packet Length Min": "fwd_pkt_len_min",
    "Fwd Packet Length Mean": "fwd_pkt_len_mean",
    "Fwd Packet Length Std": "fwd_pkt_len_std",
    "Bwd Packet Length Max": "bwd_pkt_len_max",
    "Bwd Packet Length Min": "bwd_pkt_len_min",
    "Bwd Packet Length Mean": "bwd_pkt_len_mean",
    "Bwd Packet Length Std": "bwd_pkt_len_std",
    "Flow Bytes/s": "flow_byts_s",
    "Flow Packets/s": "flow_pkts_s",
    "Flow IAT Mean": "flow_iat_mean",
    "Flow IAT Std": "flow_iat_std",
    "Flow IAT Max": "flow_iat_max",
    "Flow IAT Min": "flow_iat_min",
    "Fwd IAT Total": "fwd_iat_tot",
    "Fwd IAT Mean": "fwd_iat_mean",
    "Fwd IAT Std": "fwd_iat_std",
    "Fwd IAT Max": "fwd_iat_max",
    "Fwd IAT Min": "fwd_iat_min",
    "Bwd IAT Total": "bwd_iat_tot",
    "Bwd IAT Mean": "bwd_iat_mean",
    "Bwd IAT Std": "bwd_iat_std",
    "Bwd IAT Max": "bwd_iat_max",
    "Bwd IAT Min": "bwd_iat_min",
    "Fwd PSH Flags": "fwd_psh_flags",
    "Fwd URG Flags": "fwd_urg_flags",
    "Fwd Header Length": "fwd_header_len",
    "Bwd Header Length": "bwd_header_len",
    "Fwd Packets/s": "fwd_pkts_s",
    "Bwd Packets/s": "bwd_pkts_s",
    "Min Packet Length": "pkt_len_min",
    "Max Packet Length": "pkt_len_max",
    "Packet Length Mean": "pkt_len_mean",
    "Packet Length Std": "pkt_len_std",
    "Packet Length Variance": "pkt_len_var",
    "FIN Flag Count": "fin_flag_cnt",
    "SYN Flag Count": "syn_flag_cnt",
    "RST Flag Count": "rst_flag_cnt",
    "PSH Flag Count": "psh_flag_cnt",
    "ACK Flag Count": "ack_flag_cnt",
    "URG Flag Count": "urg_flag_cnt",
    "ECE Flag Count": "ece_flag_cnt",
    "Down/Up Ratio": "down_up_ratio",
    "Average Packet Size": "pkt_size_avg",
    "Avg Fwd Segment Size": "fwd_seg_size_avg",
    "Avg Bwd Segment Size": "bwd_seg_size_avg",
    "Fwd Header Length.1": "fwd_header_len",
    "Subflow Fwd Packets": "subflow_fwd_pkts",
    "Subflow Fwd Bytes": "subflow_fwd_byts",
    "Subflow Bwd Packets": "subflow_bwd_pkts",
    "Subflow Bwd Bytes": "subflow_bwd_byts",
    "Init_Win_bytes_forward": "init_fwd_win_byts",
    "Init_Win_bytes_backward": "init_bwd_win_byts",
    "act_data_pkt_fwd": "fwd_act_data_pkts",
    "min_seg_size_forward": "fwd_seg_size_min",
    "Active Mean": "active_mean",
    "Active Std": "active_std",
    "Active Max": "active_max",
    "Active Min": "active_min",
    "Idle Mean": "idle_mean",
    "Idle Std": "idle_std",
    "Idle Max": "idle_max",
    "Idle Min": "idle_min",
}


# =========================================================
# TIME FEATURE CONFIGURATION
# =========================================================

# CICFlowMeter 0.5.0 produces these time values in seconds.
# CICIDS2017 training data uses microseconds for these features.
TIME_FEATURES = {
    "Flow Duration",
    "Flow IAT Mean",
    "Flow IAT Std",
    "Flow IAT Max",
    "Flow IAT Min",
    "Fwd IAT Total",
    "Fwd IAT Mean",
    "Fwd IAT Std",
    "Fwd IAT Max",
    "Fwd IAT Min",
    "Bwd IAT Total",
    "Bwd IAT Mean",
    "Bwd IAT Std",
    "Bwd IAT Max",
    "Bwd IAT Min",
    "Active Mean",
    "Active Std",
    "Active Max",
    "Active Min",
    "Idle Mean",
    "Idle Std",
    "Idle Max",
    "Idle Min",
}

TIME_CONVERSION_FACTOR = 1_000_000


# =========================================================
# FEATURE EXTRACTION EXCEPTION
# =========================================================

class FeatureExtractionError(Exception):
    """Raised when a network flow cannot produce valid model features."""


# =========================================================
# FEATURE EXTRACTOR
# =========================================================

class FeatureExtractor:
    """
    Converts CICFlowMeter flows into the exact 70-feature
    format required by the trained XGBoost model.

    Responsibilities:
    - Extract flow statistics.
    - Calculate TCP CWR flag count.
    - Map CICFlowMeter fields to model features.
    - Convert time units.
    - Validate numerical values.
    - Preserve exact model feature ordering.

    This class does not perform ML inference or security
    trust calculations.
    """

    def __init__(self):

        if len(FEATURE_COLUMNS) != EXPECTED_FEATURE_COUNT:
            raise RuntimeError(
                f"Expected {EXPECTED_FEATURE_COUNT} features, "
                f"got {len(FEATURE_COLUMNS)}."
            )

        if len(FEATURE_MAPPING) != 69:
            raise RuntimeError(
                "Feature mapping configuration is incomplete."
            )

        if (
            set(FEATURE_MAPPING) | {"CWE Flag Count"}
            != set(FEATURE_COLUMNS)
        ):
            raise RuntimeError(
                "Feature mapping does not match model columns."
            )

        if not TIME_FEATURES.issubset(set(FEATURE_COLUMNS)):
            raise RuntimeError(
                "Time feature configuration contains unknown columns."
            )

    # -----------------------------------------------------
    # TCP CWR FLAG COUNT
    # -----------------------------------------------------

    @staticmethod
    def _count_cwr(flow) -> int:
        """
        Count TCP CWR flags directly from original Scapy packets.

        CWR flag bit = 0x80.
        """

        try:

            packets = getattr(flow, "packets", None)

            if not isinstance(packets, (list, tuple)):
                raise FeatureExtractionError(
                    "CICFlowMeter flow does not contain packet records."
                )

            cwr_count = 0

            for packet_record in packets:

                if not isinstance(packet_record, (list, tuple)):
                    raise FeatureExtractionError(
                        "Invalid CICFlowMeter packet record."
                    )

                if len(packet_record) != 2:
                    raise FeatureExtractionError(
                        "Invalid CICFlowMeter packet record structure."
                    )

                packet, _direction = packet_record

                if packet is None:
                    raise FeatureExtractionError(
                        "Missing original packet."
                    )

                if not packet.haslayer(TCP):
                    continue

                tcp_flags = int(packet[TCP].flags)

                if tcp_flags & 0x80:
                    cwr_count += 1

            return cwr_count

        except FeatureExtractionError:
            raise

        except Exception as exc:
            raise FeatureExtractionError(
                "Could not independently calculate TCP CWR flag count."
            ) from exc

    # -----------------------------------------------------
    # NUMERICAL VALIDATION
    # -----------------------------------------------------

    @staticmethod
    def _validate_value(name: str, value) -> float:
        """Convert a feature to a finite floating-point number."""

        if isinstance(value, bool):
            raise FeatureExtractionError(
                f"{name}: Boolean feature is not allowed."
            )

        try:

            numeric_value = float(value)

        except (TypeError, ValueError, OverflowError) as exc:

            raise FeatureExtractionError(
                f"{name}: Invalid numeric value."
            ) from exc

        if not math.isfinite(numeric_value):
            raise FeatureExtractionError(
                f"{name}: Non-finite feature value."
            )

        return numeric_value

    # -----------------------------------------------------
    # TIME UNIT CONVERSION
    # -----------------------------------------------------

    @staticmethod
    def _convert_time_unit(name: str, value: float) -> float:
        """
        Convert CICFlowMeter time values from seconds
        to microseconds.
        """

        if name not in TIME_FEATURES:
            return value

        converted_value = (
            value * TIME_CONVERSION_FACTOR
        )

        if not math.isfinite(converted_value):
            raise FeatureExtractionError(
                f"{name}: Invalid value after time conversion."
            )

        return converted_value

    # -----------------------------------------------------
    # SINGLE FLOW EXTRACTION
    # -----------------------------------------------------

    def extract_flow(self, flow) -> list[float]:
        """Extract one flow as an ordered 70-feature vector."""

        if (
            flow is None
            or not callable(getattr(flow, "get_data", None))
        ):
            raise FeatureExtractionError(
                "Invalid CICFlowMeter flow object."
            )

        try:

            raw_data = flow.get_data()

        except Exception as exc:

            raise FeatureExtractionError(
                "CICFlowMeter failed to calculate flow statistics."
            ) from exc

        if not isinstance(raw_data, dict):
            raise FeatureExtractionError(
                "CICFlowMeter returned invalid flow statistics."
            )

        # Independently calculate TCP CWR count.
        raw_data["cwr_flag_count"] = self._count_cwr(flow)

        features = []

        # Preserve exact trained-model feature order.
        for model_name in FEATURE_COLUMNS:

            if model_name == "CWE Flag Count":

                raw_value = raw_data["cwr_flag_count"]

            else:

                cic_name = FEATURE_MAPPING[model_name]

                if cic_name not in raw_data:
                    raise FeatureExtractionError(
                        f"Missing CICFlowMeter field: {cic_name}"
                    )

                raw_value = raw_data[cic_name]

            numeric_value = self._validate_value(
                model_name,
                raw_value
            )

            numeric_value = self._convert_time_unit(
                model_name,
                numeric_value
            )

            features.append(numeric_value)

        if len(features) != EXPECTED_FEATURE_COUNT:
            raise FeatureExtractionError(
                f"Expected {EXPECTED_FEATURE_COUNT} features, "
                f"extracted {len(features)}."
            )

        return features

    # -----------------------------------------------------
    # MULTIPLE FLOW EXTRACTION
    # -----------------------------------------------------

    def extract_flows(
        self,
        flows: Sequence
    ) -> list[list[float]]:
        """Extract multiple independent flows."""

        if not isinstance(flows, (list, tuple)) or not flows:
            raise FeatureExtractionError(
                "At least one flow is required."
            )

        extracted_flows = []

        for flow in flows:

            extracted_flows.append(
                self.extract_flow(flow)
            )

        return extracted_flows


# =========================================================
# SHARED FEATURE EXTRACTOR INSTANCE
# =========================================================

feature_extractor = FeatureExtractor()
