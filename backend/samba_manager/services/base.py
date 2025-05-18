"""
Base service class for interacting with Samba servers.
"""

import logging
from abc import ABC, abstractmethod
from typing import Optional

import paramiko  # Note: This requires 'paramiko' to be installed

from ..models import SambaGroup, SambaShare, SambaUser, ServerConnection
from .exceptions import (
    AuthenticationError,
    CommandExecutionError,
    SambaSoftwareNotFoundError,
    SSHConnectionError,
)

logger = logging.getLogger(__name__)


class CommandResult:
    """
    A class that represents the result of a command execution.

    This class behaves like both a tuple (for unpacking) and a string (for direct use),
    making it compatible with both usage patterns in the codebase.
    """

    def __init__(self, return_code: int, stdout: str, stderr: str):
        """
        Initialize the CommandResult.

        Args:
            return_code: The return code of the command.
            stdout: The standard output of the command.
            stderr: The standard error of the command.
        """
        self.return_code = return_code
        self.stdout = stdout
        self.stderr = stderr

    def __iter__(self):
        """Allow unpacking as a tuple."""
        yield self.return_code
        yield self.stdout
        yield self.stderr

    def __str__(self):
        """Return the stdout when used as a string."""
        return self.stdout

    def __repr__(self):
        """Return a string representation of the CommandResult."""
        return f"CommandResult(return_code={self.return_code}, stdout='{self.stdout}', stderr='{self.stderr}')"

    def strip(self):
        """Mimic the string strip method."""
        return self.stdout.strip()

    def split(self, *args, **kwargs):
        """Mimic the string split method."""
        return self.stdout.split(*args, **kwargs)


class SambaService(ABC):
    """
    Base class for Samba server management.

    This class provides the interface and common functionality for managing
    Samba servers across different Linux distributions.
    """

    def __init__(self, server_connection: ServerConnection):
        """
        Initialize the Samba service with a server connection.

        Args:
            server_connection: The ServerConnection model instance containing
                               connection details.
        """
        self.server_connection = server_connection
        self.ssh_client = None
        self.connected = False
        logger.info("Initialized SambaService for %s", server_connection)

    def __enter__(self):
        """Context manager entry point - connects to the server."""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit point - disconnects from the server."""
        self.disconnect()

    def connect(self) -> None:
        """
        Connect to the server using SSH.

        Raises:
            SSHConnectionError: If connection fails.
            AuthenticationError: If authentication fails.
        """
        if self.connected:
            logger.debug("Already connected to %s", self.server_connection.host)
            return

        logger.info("Connecting to %s", self.server_connection.host)
        try:
            self.ssh_client = paramiko.SSHClient()
            self.ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

            # Parse host and port
            host_parts = self.server_connection.host.split(":")
            host = host_parts[0]
            port = int(host_parts[1]) if len(host_parts) > 1 else 22

            # Connect using either password or SSH key
            if self.server_connection.use_ssh_key and self.server_connection.ssh_key:
                logger.debug("Using SSH key authentication for %s:%s", host, port)
                key_file = paramiko.RSAKey.from_private_key(file_obj=self.server_connection.ssh_key)
                self.ssh_client.connect(
                    hostname=host, port=port, username=self.server_connection.username, pkey=key_file
                )
            else:
                logger.debug("Using password authentication for %s:%s", host, port)
                self.ssh_client.connect(
                    hostname=host,
                    port=port,
                    username=self.server_connection.username,
                    password=self.server_connection.password,
                )

            self.connected = True
            logger.info("Successfully connected to %s", self.server_connection.host)

            # Check if Samba is installed
            self.check_samba_installed()

        except paramiko.AuthenticationException as e:
            logger.error("Authentication failed for %s: %s", self.server_connection.host, str(e))
            raise AuthenticationError(f"Authentication failed: {str(e)}") from e
        except paramiko.SSHException as e:
            logger.error("SSH connection failed for %s: %s", self.server_connection.host, str(e))
            raise SSHConnectionError(f"SSH connection failed: {str(e)}") from e
        except Exception as e:
            logger.error("Connection failed for %s: %s", self.server_connection.host, str(e))
            raise SSHConnectionError(f"Connection failed: {str(e)}") from e

    def disconnect(self) -> None:
        """Disconnect from the server."""
        if self.ssh_client and self.connected:
            logger.info("Disconnecting from %s", self.server_connection.host)
            self.ssh_client.close()
            self.connected = False

    def execute_command(self, command: str, get_pty: bool = False, max_retries: int = 2) -> tuple[int, str, str]:
        """
        Execute a command on the server.

        Args:
            command: The command to execute.
            get_pty: Whether to allocate a pseudo-terminal.
            max_retries: Maximum number of connection retries.

        Returns:
            Tuple containing (return_code, stdout, stderr).

        Raises:
            SSHConnectionError: If not connected to the server after retries.
            CommandExecutionError: If the command execution fails.
        """
        retries = 0
        while retries <= max_retries:
            try:
                # Check if we're connected, and try to connect if not
                if not self.connected or not self.ssh_client:
                    logger.info("Not connected to server, attempting to connect...")
                    self.connect()

                logger.debug("Executing command: %s", command)
                stdin, stdout, stderr = self.ssh_client.exec_command(command, get_pty=get_pty)
                return_code = stdout.channel.recv_exit_status()

                stdout_str = stdout.read().decode("utf-8").strip()
                stderr_str = stderr.read().decode("utf-8").strip()

                logger.debug("Command '%s' returned code %d", command, return_code)
                logger.debug("stdout: %s", stdout_str)

                if stderr_str:
                    logger.debug("stderr: %s", stderr_str)

                if return_code != 0:
                    logger.error("Command '%s' failed with return code %d", command, return_code)
                    raise CommandExecutionError(command, return_code, stdout_str, stderr_str)

                # Create a CommandResult object that can be used both as a tuple and as a string
                return CommandResult(return_code, stdout_str, stderr_str)

            except (paramiko.SSHException, paramiko.AuthenticationException, SSHConnectionError) as e:
                # If we get a connection error, try to reconnect
                logger.warning("SSH connection error: %s. Retry %d of %d", str(e), retries + 1, max_retries)
                self.connected = False
                self.ssh_client = None
                retries += 1

                if retries > max_retries:
                    logger.error("Failed to connect to server after %d retries", max_retries)
                    error_msg = f"Failed to connect to server after {max_retries} retries: {str(e)}"
                    raise SSHConnectionError(error_msg) from e

                # Wait a bit before retrying
                import time

                time.sleep(1)
            except Exception as e:
                # For other exceptions, just raise them
                logger.error("Error executing command: %s", str(e))
                raise

    def check_samba_installed(self) -> bool:
        """
        Check if Samba and smbclient are installed on the server.

        Returns:
            True if both are installed, False otherwise.

        Raises:
            SambaSoftwareNotFoundError: If Samba or smbclient is not installed.
        """
        logger.info("Checking if Samba and smbclient are installed")

        try:
            # Check for smbd
            _, stdout, _ = self.execute_command("which smbd")
            smbd_path = stdout.strip()
            logger.info("Found smbd at %s", smbd_path)

            # Check for smbclient
            _, stdout, _ = self.execute_command("which smbclient")
            smbclient_path = stdout.strip()
            logger.info("Found smbclient at %s", smbclient_path)

            return True
        except CommandExecutionError as e:
            logger.error("Samba software not found: %s", str(e))
            raise SambaSoftwareNotFoundError("Samba or smbclient is not installed on the server") from e

    def restart_samba_services(self) -> bool:
        """
        Restart Samba services (smbd and nmbd).

        Returns:
            bool: True if services were restarted successfully, False otherwise.
        """
        logger.info("Restarting Samba services")
        try:
            self.execute_command("sudo systemctl restart smbd nmbd")
            logger.info("Samba services restarted successfully")
            return True
        except CommandExecutionError as e:
            logger.warning("Failed to restart Samba services: %s", str(e))
            # Try to get more information about the failure
            try:
                _, smbd_status, _ = self.execute_command("sudo systemctl status smbd")
                logger.warning("smbd status: %s", smbd_status)
            except Exception:
                pass

            try:
                _, nmbd_status, _ = self.execute_command("sudo systemctl status nmbd")
                logger.warning("nmbd status: %s", nmbd_status)
            except Exception:
                pass

            # Continue execution even if services failed to restart
            return False

    def validate_samba_config(self) -> bool:
        """
        Validate Samba configuration using testparm.

        Returns:
            True if configuration is valid, False otherwise.

        Raises:
            CommandExecutionError: If validation fails.
        """
        logger.info("Validating Samba configuration")
        self.execute_command("sudo testparm -s")
        logger.info("Samba configuration is valid")
        return True

    @abstractmethod
    def create_group(self, group_name: str, description: Optional[str] = None) -> SambaGroup:
        """
        Create a Samba group on the server.

        Args:
            group_name: The name of the group to create.
            description: Optional description for the group.

        Returns:
            The created SambaGroup model instance.
        """
        pass

    @abstractmethod
    def create_user(
        self, username: str, password: str, full_name: Optional[str] = None, description: Optional[str] = None
    ) -> SambaUser:
        """
        Create a Samba user on the server.

        Args:
            username: The username for the new user.
            password: The password for the new user.
            full_name: Optional full name for the user.
            description: Optional description for the user.

        Returns:
            The created SambaUser model instance.
        """
        pass

    @abstractmethod
    def add_user_to_group(self, user: SambaUser, group: SambaGroup) -> None:
        """
        Add a user to a group.

        Args:
            user: The SambaUser to add to the group.
            group: The SambaGroup to add the user to.
        """
        pass

    @abstractmethod
    def create_share(
        self,
        path: str,
        name: str,
        description: Optional[str] = None,
        default_permission: str = SambaShare.Permission.READ_ONLY,
        is_public: bool = False,
        allowed_users: Optional[list[SambaUser]] = None,
        allowed_groups: Optional[list[SambaGroup]] = None,
    ) -> SambaShare:
        """
        Create a Samba directory on the server.

        Args:
            path: The absolute path of the directory on the server.
            name: The share name for this directory.
            description: Optional description for the directory.
            default_permission: Default permission for the directory.
            is_public: Whether the directory is accessible to all users.
            allowed_users: List of users allowed to access the directory.
            allowed_groups: List of groups allowed to access the directory.

        Returns:
            The created SambaShare model instance.
        """
        pass
