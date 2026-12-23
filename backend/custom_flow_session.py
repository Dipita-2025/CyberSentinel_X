
from cicflowmeter.sniffer import FlowSession

try:
    from .active_idle import calculate_active_idle
    from .feature_mapper import map_features
    from .ml_model import predict_risk
    from .database import save_network_flow_log

except ImportError:
    from active_idle import calculate_active_idle
    from feature_mapper import map_features
    from ml_model import predict_risk
    from database import save_network_flow_log


class CustomFlowSession(FlowSession):

    def garbage_collect(self, latest_time):

        # Get all current flow keys
        with self._lock:
            keys = list(self.flows.keys())

        for key in keys:

            with self._lock:
                flow = self.flows.get(key)

                if flow is None:
                    continue

                # Check whether the flow is ready for collection
                if (
                    latest_time is not None
                    and latest_time - flow.latest_timestamp < 240
                    and flow.duration < 90
                ):
                    continue

                # Take a snapshot of packet timestamps
                packets = list(flow.packets)

                # Remove the collected flow
                del self.flows[key]

            # Extract original CICFlowMeter features
            data = flow.get_data(self.fields)

            # Get timestamps from captured packets
            packet_timestamps = [
                float(packet.time)
                for packet, direction in packets
            ]

            # Calculate corrected Active/Idle features
            active_idle = calculate_active_idle(packet_timestamps)

            # Replace original Active/Idle values
            data.update(active_idle)

            # Convert the flow into 70 ML features
            features = map_features(data)

            # Predict network flow risk using XGBoost
            ml_result = predict_risk(features)

            # Add prediction results to flow data
            data.update(ml_result)

            # Save network flow prediction in SQLite
            save_network_flow_log(
                src_ip=data.get("src_ip"),
                dst_ip=data.get("dst_ip"),
                src_port=data.get("src_port"),
                dst_port=data.get("dst_port"),
                protocol=str(data.get("protocol")),
                flow_duration=float(data.get("flow_duration", 0))
                    * 1_000_000,
                prediction=ml_result["prediction"],
                attack_probability=ml_result["attack_probability"],
                ml_risk=ml_result["ml_risk"]
            )

            # Display prediction
            print(
                "Flow Prediction:",
                ml_result["prediction"],
                "| Attack Probability:",
                ml_result["attack_probability"]
            )

            # Save flow and prediction into CSV
            self.output_writer.write(data)

            self.logger.debug(
                f"Flow collected! Remaining flows: {len(self.flows)}"
            )
