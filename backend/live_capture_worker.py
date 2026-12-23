
import time
from pathlib import Path

from scapy.all import AsyncSniffer, conf

try:
    from .custom_flow_session import CustomFlowSession
except ImportError:
    from custom_flow_session import CustomFlowSession

from cicflowmeter.sniffer import _start_periodic_gc

def get_network_interface():

    interfaces = []

    for interface in conf.ifaces.values():

        name = interface.name
        ip_address = interface.ip
        network_name = interface.network_name

        if not ip_address:
            continue

        if ip_address.startswith("127.") or ip_address.startswith("169.254."):
            continue

        if not network_name:
            continue

        name_lower = name.lower()

        if any(word in name_lower for word in [
            "vmware",
            "virtual",
            "bluetooth",
            "loopback",
            "wan miniport"
        ]):
            continue

        interfaces.append({
            "name": name,
            "ip": ip_address,
            "network_name": network_name
        })

    if not interfaces:
        raise RuntimeError("No suitable active network interface found.")

    if len(interfaces) > 1:
        raise RuntimeError(
            "Multiple suitable network interfaces found. "
            "Automatic selection is ambiguous: "
            + str(interfaces)
        )

    selected = interfaces[0]

    print("Selected network interface:", selected["name"])
    print("Interface IP:", selected["ip"])

    return selected["network_name"]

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
        iface=get_network_interface(),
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