
import time
from pathlib import Path

from scapy.all import AsyncSniffer

try:
    from .custom_flow_session import CustomFlowSession
except ImportError:
    from custom_flow_session import CustomFlowSession

from cicflowmeter.sniffer import _start_periodic_gc

NETWORK_INTERFACE = r"\Device\NPF_{11529C8A-D8D3-4B11-8A9C-EAC9D6D2DCDB}"

OUTPUT_PATH = (
    Path(__file__).parent.parent
    / "data"
    / "processed"
    / "live_flows.csv"
)

def create_capture_session():

    # Create the output directory if it does not exist
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Create our custom CICFlowMeter session
    session = CustomFlowSession(
        output_mode="csv",
        output=str(OUTPUT_PATH)
    )

    return session

def start_live_capture():

    print("Starting automatic live network capture...")

    session = create_capture_session()
    _start_periodic_gc(session, interval=1.0)

    sniffer = AsyncSniffer(
        iface=NETWORK_INTERFACE,
        filter="ip and (tcp or udp)",
        prn=session.process,
        store=False
    )
    

    sniffer.start()

    print("Live network capture started successfully!")

    return sniffer, session

def stop_live_capture(sniffer, session):

    print("Stopping live network capture...")

    # Stop packet capturing
    if sniffer.running:
        sniffer.stop()

    # Stop the periodic garbage collector
    session._gc_stop.set()
    session._gc_thread.join(timeout=3)
        # Save any remaining flows
    session.garbage_collect(time.time() + 300)

    # Close the CSV file
    session.output_writer.file.close()

    print("All remaining flows saved.")
    print("Live network capture stopped.")