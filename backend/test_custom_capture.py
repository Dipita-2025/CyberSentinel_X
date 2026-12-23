import time
from pathlib import Path

from scapy.all import sniff

from custom_flow_session import CustomFlowSession


# Input PCAP file
PCAP_PATH = (
    Path(__file__).parent
    / "uploads"
    / "pvfs2-sample.pcap"
)

# Output CSV file
OUTPUT_PATH = (
    Path(__file__).parent.parent
    / "data"
    / "processed"
    / "custom_flows_test.csv"
)


def test_custom_capture():

    print("Starting custom PCAP capture...")

    # Create custom flow session
    session = CustomFlowSession(
        output_mode="csv",
        output=str(OUTPUT_PATH)
    )

    # Read packets from the PCAP file
    sniff(
    offline=str(PCAP_PATH),
    prn=session.process,
    store=False
)

    # Collect remaining flows after reading the file
    session.garbage_collect(time.time() + 300)

    print("PCAP processing completed!")
    print("Output file:", OUTPUT_PATH)


if __name__ == "__main__":
    test_custom_capture()