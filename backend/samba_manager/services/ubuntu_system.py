import json
import logging
import re
from typing import TYPE_CHECKING

from .exceptions import (
    LogsAccessError,
    ServiceStatusError,
    SessionsInfoError,
)
from .service_classes import SystemService

if TYPE_CHECKING:
    from .ubuntu_facade import Ubuntu24SambaService  # Avoid circular import

logger = logging.getLogger(__name__)


class UbuntuSystemService(SystemService):
    """Implementation of SystemService for Ubuntu 24.04."""

    def __init__(self, samba_service: "Ubuntu24SambaService"):
        """
        Initialize the UbuntuSystemService.

        Args:
            samba_service: The Ubuntu24SambaService instance to use for command execution.
        """
        self.samba_service = samba_service
        self.server_connection = samba_service.server_connection

    def get_service_status(self) -> dict:
        """
        Get the status of the Samba service on Ubuntu 24.04.

        Returns:
            A dictionary containing the status of the Samba service.

        Raises:
            ServiceStatusError: If getting the service status fails.
        """
        logger.info("Getting Samba service status on %s", self.server_connection.host)

        try:
            # Check if smbd is running
            try:
                smbd_status = self.samba_service.execute_command("sudo systemctl is-active smbd")
                smbd_running = smbd_status.strip() == "active"
            except Exception:
                smbd_running = False

            # Check if nmbd is running
            try:
                nmbd_status = self.samba_service.execute_command("sudo systemctl is-active nmbd")
                nmbd_running = nmbd_status.strip() == "active"
            except Exception:
                nmbd_running = False

            # Get smbd version
            try:
                version_output = self.samba_service.execute_command("smbd --version")
                version_match = re.search(r"Version\s+(\S+)", version_output)
                version = version_match.group(1) if version_match else "Unknown"
            except Exception:
                version = "Unknown"

            # Get smbd uptime
            try:
                if smbd_running:
                    pid_output = self.samba_service.execute_command("pidof smbd")
                    if pid_output.strip():
                        # Get the first PID (main process)
                        pid = pid_output.strip().split()[0]
                        # Get process start time
                        start_time_output = self.samba_service.execute_command(f"ps -o lstart= -p {pid}")
                        uptime = start_time_output.strip()
                    else:
                        uptime = "Unknown"
                else:
                    uptime = "Not running"
            except Exception:
                uptime = "Unknown"

            # Get smbd configuration
            try:
                config_output = self.samba_service.execute_command("testparm -s")
                config = config_output
            except Exception:
                config = "Unable to retrieve configuration"

            # Get listening ports
            try:
                ports_output = self.samba_service.execute_command("netstat -tuln | grep -E '(139|445)'")
                ports = ports_output.strip().split("\n") if ports_output.strip() else []
            except Exception:
                ports = []

            return {
                "smbd_running": smbd_running,
                "nmbd_running": nmbd_running,
                "version": version,
                "uptime": uptime,
                "config": config,
                "ports": ports,
                "status": (
                    "running"
                    if smbd_running and nmbd_running
                    else "partial" if smbd_running or nmbd_running else "stopped"
                ),
            }

        except Exception as e:
            logger.exception("Failed to get Samba service status on %s: %s", self.server_connection.host, str(e))
            raise ServiceStatusError(f"Failed to get service status: {str(e)}") from e

    def get_connected_sessions(self) -> list[dict]:
        """
        Get all connected Samba sessions on Ubuntu 24.04 using JSON output format.

        Returns:
            A list of dictionaries containing information about connected sessions.

        Raises:
            SessionsInfoError: If getting the connected sessions fails.
        """
        logger.info("Getting connected Samba sessions on %s", self.server_connection.host)

        try:
            # Get connected sessions using smbstatus with JSON output
            try:
                sessions_output = self.samba_service.execute_command("sudo smbstatus --json", get_pty=True)

                # Parse the JSON output
                try:
                    # Convert CommandResult to string explicitly
                    sessions_output_str = str(sessions_output)
                    smbstatus_data = json.loads(sessions_output_str)

                    # Extract sessions and tcons (tree connections)
                    sessions_data = smbstatus_data.get("sessions", {})
                    tcons_data = smbstatus_data.get("tcons", {})

                    # Transform the data into the expected format
                    sessions = []

                    # Process each session
                    for session_id, session_info in sessions_data.items():
                        # Create a session object with the required fields
                        session = {
                            "pid": session_info.get("server_id", {}).get("pid", ""),
                            "username": session_info.get("username", ""),
                            "groupname": session_info.get("groupname", ""),
                            "group": session_info.get("groupname", ""),  # For backward compatibility
                            "machine": session_info.get("remote_machine", ""),
                            "protocol_version": session_info.get("session_dialect", ""),
                            "encryption": session_info.get("encryption", {}).get("degree", "none"),
                            "signing": session_info.get("signing", {}).get("degree", "none"),
                            "shares": [],
                        }

                        # Find tree connections (shares) for this session
                        for _tcon_id, tcon_info in tcons_data.items():
                            if tcon_info.get("session_id") == session_id:
                                # Add share information
                                session["shares"].append(
                                    {
                                        "name": tcon_info.get("service", ""),
                                        # Default permission, actual permissions are more complex in JSON
                                        "permissions": "RW",
                                        "connected_at": tcon_info.get("connected_at", ""),
                                        "encryption": tcon_info.get("encryption", {}).get("degree", "none"),
                                        "signing": tcon_info.get("signing", {}).get("degree", "none"),
                                    }
                                )

                        sessions.append(session)

                    return sessions

                except json.JSONDecodeError as e:
                    logger.error("Failed to parse JSON output from smbstatus: %s", str(e))
                    raise SessionsInfoError(f"Failed to parse JSON output: {str(e)}") from e

            except Exception as e:
                # Check if the error is due to root privileges
                if "smbstatus only works as root" in str(e):
                    logger.warning("smbstatus requires root privileges on %s", self.server_connection.host)
                    return [
                        {
                            "error": "Permission denied",
                            "message": "The smbstatus command requires root privileges. "
                            "Please run the command with sudo or as root.",
                            "shares": [],
                        }
                    ]
                # Check if the error is due to JSON format not being supported
                elif "unrecognized option" in str(e) and "--json" in str(e):
                    logger.warning(
                        "smbstatus --json not supported on %s, falling back to text format", self.server_connection.host
                    )
                    return self._get_connected_sessions_text_format()
                else:
                    # Re-raise the exception for other errors
                    raise

        except Exception as e:
            logger.exception("Failed to get connected Samba sessions on %s: %s", self.server_connection.host, str(e))
            raise SessionsInfoError(f"Failed to get connected sessions: {str(e)}") from e

    def _get_connected_sessions_text_format(self) -> list[dict]:
        """
        Get all connected Samba sessions using text output format (fallback method).

        Returns:
            A list of dictionaries containing information about connected sessions.

        Raises:
            SessionsInfoError: If getting the connected sessions fails.
        """
        logger.info("Getting connected Samba sessions using text format on %s", self.server_connection.host)

        try:
            sessions_output = self.samba_service.execute_command("sudo smbstatus -S")

            # Parse the output to extract session information
            sessions = []
            current_session = None
            header_found = False

            for line in sessions_output.split("\n"):
                line = line.strip()

                # Skip empty lines and non-relevant headers
                if not line or line.startswith("-----") or line.startswith("Samba version"):
                    continue

                # Identify the header line (contains column names)
                if line.startswith("PID"):
                    header_found = True
                    continue

                # Skip lines until we find the header
                if not header_found:
                    continue

                # Check if this is a new session
                if not line.startswith("\t"):
                    # If we have a current session, add it to the list
                    if current_session:
                        sessions.append(current_session)

                    # Start a new session
                    parts = line.split()
                    if len(parts) >= 7:
                        current_session = {
                            "pid": parts[0],
                            "username": parts[1],
                            "group": parts[2],
                            "machine": parts[3],
                            "protocol_version": parts[4],
                            "encryption": parts[5],
                            "signing": parts[6],
                            "shares": [],
                        }
                # If this is a share entry for the current session
                elif current_session:
                    parts = line.split()
                    if len(parts) >= 2:
                        current_session["shares"].append({"name": parts[0], "permissions": parts[1]})

            # Add the last session if there is one
            if current_session:
                sessions.append(current_session)

            return sessions

        except Exception as e:
            logger.exception(
                "Failed to get connected Samba sessions using text format on %s: %s",
                self.server_connection.host,
                str(e),
            )
            raise SessionsInfoError(f"Failed to get connected sessions: {str(e)}") from e

    def get_resource_usage(self) -> dict:
        """
        Get resource usage information on Ubuntu 24.04.

        Returns:
            A dictionary containing resource usage information.

        Raises:
            ResourceUsageError: If getting the resource usage fails.
        """
        logger.info("Getting resource usage on %s", self.server_connection.host)

        # Initialize with default values
        result = {
            "cpu": {"usage": 0.0, "unit": "%"},
            "memory": {"total": 0, "used": 0, "usage": 0.0, "unit": "MB"},
            "disk": {"total": "0G", "used": "0G", "usage": 0.0, "unit": "%"},
            "processes": {"smbd": 0, "nmbd": 0},
            "network": "Network statistics not available",
        }

        try:
            # Get CPU usage
            try:
                cpu_output = self.samba_service.execute_command("top -bn1 | grep 'Cpu(s)' | awk '{print $2 + $4}'")
                result["cpu"]["usage"] = float(cpu_output.strip())
            except Exception as e:
                logger.warning("Failed to get CPU usage: %s", str(e))
                # Keep default value

            # Get memory usage
            try:
                mem_output = self.samba_service.execute_command("free -m | grep Mem")
                mem_parts = mem_output.split()
                if len(mem_parts) >= 3:
                    mem_total = int(mem_parts[1])
                    mem_used = int(mem_parts[2])
                    mem_usage = (mem_used / mem_total) * 100 if mem_total > 0 else 0
                    result["memory"] = {"total": mem_total, "used": mem_used, "usage": mem_usage, "unit": "MB"}
            except Exception as e:
                logger.warning("Failed to get memory usage: %s", str(e))
                # Keep default value

            # Get disk usage
            try:
                disk_output = self.samba_service.execute_command("df -h / | tail -1")
                disk_parts = disk_output.split()
                if len(disk_parts) >= 5:
                    result["disk"] = {
                        "total": disk_parts[1],
                        "used": disk_parts[2],
                        "usage": float(disk_parts[4].replace("%", "")),
                        "unit": "%",
                    }
            except Exception as e:
                logger.warning("Failed to get disk usage: %s", str(e))
                # Keep default value

            # Get Samba process information
            try:
                smbd_processes = self.samba_service.execute_command("ps aux | grep smbd | grep -v grep")
                nmbd_processes = self.samba_service.execute_command("ps aux | grep nmbd | grep -v grep")

                # Count Samba processes
                smbd_count = len(smbd_processes.strip().split("\n")) if smbd_processes.strip() else 0
                nmbd_count = len(nmbd_processes.strip().split("\n")) if nmbd_processes.strip() else 0

                result["processes"] = {"smbd": smbd_count, "nmbd": nmbd_count}
            except Exception as e:
                logger.warning("Failed to get Samba process information: %s", str(e))
                # Keep default value

            # Get network statistics
            try:
                # Try using netstat first
                net_output = self.samba_service.execute_command("netstat -s | grep -A 10 'Tcp:'")
                result["network"] = net_output
            except Exception as e:
                # Check if netstat is not installed
                if "netstat: command not found" in str(e):
                    logger.warning(
                        "netstat command not found on %s, trying alternative commands", self.server_connection.host
                    )
                    try:
                        # Try using ss command as an alternative
                        net_output = self.samba_service.execute_command("ss -s")
                        result["network"] = net_output
                    except Exception:
                        # If ss also fails, try using /proc/net/tcp
                        try:
                            net_output = self.samba_service.execute_command("cat /proc/net/tcp | wc -l")
                            result["network"] = (
                                f"TCP connections: {int(net_output.strip()) - 1}"  # Subtract header line
                            )
                        except Exception:
                            # If all alternatives fail, keep the default message
                            pass
                else:
                    logger.warning("Failed to get network statistics: %s", str(e))
                    # Keep default value

            return result

        except Exception as e:
            logger.exception("Failed to get resource usage on %s: %s", self.server_connection.host, str(e))
            # Instead of raising an exception, return the default values
            return result

    def get_logs(self, lines: int = 100, service: str = "smbd") -> list[str]:
        """
        Get Samba service logs on Ubuntu 24.04.

        Args:
            lines: The number of log lines to retrieve.
            service: The service to get logs for (smbd or nmbd).

        Returns:
            A list of log lines.

        Raises:
            LogsAccessError: If getting the logs fails.
        """
        logger.info("Getting %s logs on %s (last %d lines)", service, self.server_connection.host, lines)

        try:
            # Validate service parameter
            if service not in ["smbd", "nmbd"]:
                raise LogsAccessError(f"Invalid service: {service}. Must be 'smbd' or 'nmbd'.")

            # Get logs using journalctl
            logs_output = self.samba_service.execute_command(f"sudo journalctl -u {service} -n {lines}")

            # Split the output into lines
            log_lines = logs_output.strip().split("\n")

            return log_lines

        except Exception as e:
            logger.exception("Failed to get %s logs on %s: %s", service, self.server_connection.host, str(e))
            raise LogsAccessError(f"Failed to get {service} logs: {str(e)}") from e
