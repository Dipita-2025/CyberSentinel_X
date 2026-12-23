from scapy.all import sniff

# Your Wi-Fi network interface
NETWORK_INTERFACE = r"\Device\NPF_{11529C8A-D8D3-4B11-8A9C-EAC9D6D2DCDB}"


def capture_packets():

    print("Starting live network capture...")
    print("Capturing packets. Press CTRL + C to stop.")

    try:
        sniff(
            iface=NETWORK_INTERFACE,
            prn=lambda packet: print(packet.summary()),
            store=False
        )

    except KeyboardInterrupt:
        print("\nNetwork capture stopped.")

    except Exception as error:
        print("Capture error:", error)


if __name__ == "__main__":
    capture_packets()