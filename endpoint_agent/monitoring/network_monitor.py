
import json
import logging
import platform
import re
import socket
import subprocess

logger = logging.getLogger("cybersentinel.agent.network")


class NetworkMonitor:
    """Discover the active network interface for packet capture."""

    @staticmethod
    def _run_command(command: list[str], timeout: float = 3.0) -> str:
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )

            if result.returncode != 0:
                logger.debug(
                    "Network command failed: %s | %s",
                    command[0],
                    result.stderr.strip(),
                )
                return ""

            return result.stdout.strip()

        except (subprocess.SubprocessError, OSError) as exc:
            logger.warning("Network discovery failed: %s", exc)
            return ""

    @staticmethod
    def get_local_ip() -> str:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.connect(("192.0.2.1", 80))
                return sock.getsockname()[0]
        except OSError:
            return ""

    
    def _get_windows_network_info(self):
        script = r"""
    $ErrorActionPreference = 'SilentlyContinue'

    $activeName = ''
    $gateway = ''



    $routes = @(
        Get-NetRoute -AddressFamily IPv4 `
            -DestinationPrefix '0.0.0.0/0' |
        Where-Object {
            $_.NextHop -ne '0.0.0.0'
        }
    )

    $rankedRoutes = @(
        foreach ($route in $routes) {

            $adapter = Get-NetAdapter `
                -InterfaceIndex $route.InterfaceIndex

            if ($null -eq $adapter -or $adapter.Status -ne 'Up') {
                continue
            }

            $ipInterface = Get-NetIPInterface `
                -AddressFamily IPv4 `
                -InterfaceIndex $route.InterfaceIndex

            $metric = [int]$route.RouteMetric

            if ($null -ne $ipInterface) {
                $metric += [int]$ipInterface.InterfaceMetric
            }

            [PSCustomObject]@{
                InterfaceIndex = [int]$route.InterfaceIndex
                Gateway = [string]$route.NextHop
                Metric = $metric
                Name = [string]$adapter.Name
            }
        }
    )

    $route = $rankedRoutes |
        Sort-Object Metric |
        Select-Object -First 1

    if ($null -ne $route) {
        $activeName = $route.Name
        $gateway = $route.Gateway
    }



    if ([string]::IsNullOrWhiteSpace($activeName)) {

        $configs = @(
            Get-NetIPConfiguration |
            Where-Object {
                $_.NetAdapter.Status -eq 'Up' -and
                $_.IPv4Address -and
                $_.IPv4Address.IPAddress -notlike '169.254.*'
            }
        )

        $config = $configs |
            Select-Object -First 1

        if ($null -ne $config) {
            $activeName = [string]$config.NetAdapter.Name

            if ($config.IPv4DefaultGateway) {
                $gateway = [string]$config.IPv4DefaultGateway.NextHop
            }
        }
    }



    $interfaces = @(
        Get-NetAdapter |
        Where-Object {
            $_.Status -eq 'Up'
        } |
        Select-Object -ExpandProperty Name |
        Sort-Object -Unique
    )

    [PSCustomObject]@{
        active_interface = $activeName
        gateway = $gateway
        interfaces = @($interfaces)
    } | ConvertTo-Json -Compress -Depth 4
    """

        output = self._run_command(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                script,
            ],
            timeout=15.0,
        )

        if not output:
            logger.error(
                "Windows network discovery returned no output."
            )
            return "", "", ()

        try:
            data = json.loads(output)

            if not isinstance(data, dict):
                return "", "", ()

            active_interface = str(
                data.get("active_interface") or ""
            ).strip()

            gateway = str(
                data.get("gateway") or ""
            ).strip()

            interfaces = data.get("interfaces") or []

            if isinstance(interfaces, str):
                interfaces = [interfaces]

            interfaces = tuple(sorted({
                str(item).strip()
                for item in interfaces
                if str(item).strip()
            }))

            # Ensure the selected adapter is included.
            if active_interface and active_interface not in interfaces:
                interfaces = tuple(sorted(
                    set(interfaces) | {active_interface}
                ))

            logger.info(
                "Windows network discovery: active=%s, gateway=%s, "
                "interfaces=%s",
                active_interface,
                gateway,
                interfaces,
            )

            return active_interface, gateway, interfaces

        except (ValueError, TypeError) as exc:
            logger.exception(
                "Could not parse Windows network information: %s",
                exc,
            )
            return "", "", ()

    def _get_linux_route(self):
        output = self._run_command(
            ["ip", "-4", "route", "show", "default"]
        )

        for line in output.splitlines():
            interface = re.search(r"\bdev\s+(\S+)", line)
            gateway = re.search(r"\bvia\s+(\S+)", line)

            if interface:
                return (
                    interface.group(1),
                    gateway.group(1) if gateway else "",
                )

        return "", ""

    def _get_linux_interfaces(self):
        output = self._run_command(
            ["ip", "-o", "link", "show", "up"]
        )

        interfaces = re.findall(
            r"^\d+:\s+([^:@]+)",
            output,
            re.MULTILINE,
        )

        return tuple(sorted(set(interfaces)))

    def _get_macos_route(self):
        output = self._run_command(
            ["route", "-n", "get", "default"]
        )

        interface = re.search(r"interface:\s*(\S+)", output)
        gateway = re.search(r"gateway:\s*(\S+)", output)

        return (
            interface.group(1) if interface else "",
            gateway.group(1) if gateway else "",
        )

    def _get_macos_interfaces(self):
        output = self._run_command(["ifconfig", "-l"])
        return tuple(sorted(set(output.split())))

    def get_active_interface(self) -> str:
        system = platform.system().lower()

        if system == "windows":
            interface, _, _ = self._get_windows_network_info()
            return interface

        if system == "linux":
            interface, _ = self._get_linux_route()
            return interface

        if system == "darwin":
            interface, _ = self._get_macos_route()
            return interface

        logger.warning("Unsupported operating system: %s", system)
        return ""

    def get_snapshot(self) -> dict:
        """Return current network details without maintaining assessment state."""
        system = platform.system().lower()

        gateway = ""
        interfaces = ()
        active_interface = ""

        if system == "windows":
            active_interface, gateway, interfaces = (
                self._get_windows_network_info()
            )
        elif system == "linux":
            active_interface, gateway = self._get_linux_route()
            interfaces = self._get_linux_interfaces()
        elif system == "darwin":
            active_interface, gateway = self._get_macos_route()
            interfaces = self._get_macos_interfaces()

        return {
            "hostname": socket.gethostname(),
            "local_ip": self.get_local_ip(),
            "default_gateway": gateway,
            "active_interface": active_interface,
            "interfaces": interfaces,
        }


network_monitor = NetworkMonitor()
