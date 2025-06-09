import logging
from typing import Optional

import paramiko  # Note: This requires 'paramiko' to be installed

from ..models import SambaGroup, SambaShare, SambaUser, ServerConnection
from .exceptions import (
    AuthenticationError,
    CommandExecutionError,
    SambaSoftwareNotFoundError,
    SSHConnectionError,
)
from .ubuntu_group import UbuntuGroupService
from .ubuntu_share import UbuntuShareService
from .ubuntu_system import UbuntuSystemService
from .ubuntu_user import UbuntuUserService

logger = logging.getLogger(__name__)


class CommandResult:
    """
    Represents the result of a command execution.

    This class provides a convenient way to access the stdout, stderr, and
    return code of a command execution, as well as methods to mimic string
    behavior for backward compatibility.
    """

    def __init__(self, stdout: str, stderr: str, return_code: int):
        """
        Initialize the CommandResult.

        Args:
            stdout: The standard output of the command.
            stderr: The standard error of the command.
            return_code: The return code of the command.
        """
        self.stdout = stdout
        self.stderr = stderr
        self.return_code = return_code

    def __str__(self):
        """Return the stdout as a string."""
        return self.stdout

    def __bool__(self):
        """Return True if stdout is not empty."""
        return bool(self.stdout)

    def strip(self):
        """Mimic the string strip method."""
        return self.stdout.strip()

    def split(self, *args, **kwargs):
        """Mimic the string split method."""
        return self.stdout.split(*args, **kwargs)


class Ubuntu24SambaService:
    """
    Facade class that delegates to specialized service classes for Ubuntu 24.04.
    This class provides SSH connectivity and command execution capabilities,
    and delegates to specialized service classes for user, group, share, and system operations.
    """

    def __init__(self, server_connection: ServerConnection):
        """
        Initialize the Ubuntu24SambaService.

        Args:
            server_connection: The ServerConnection instance to use.
        """
        self.server_connection = server_connection
        self.ssh_client = None
        self.connected = False
        self.user_service = UbuntuUserService(self)
        self.group_service = UbuntuGroupService(self)
        self.share_service = UbuntuShareService(self)
        self.system_service = UbuntuSystemService(self)
        logger.info("Initialized Ubuntu24SambaService for %s", server_connection)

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

    def execute_command(self, command: str, get_pty: bool = False, max_retries: int = 2) -> CommandResult:
        """
        Execute a command on the server.

        Args:
            command: The command to execute.
            get_pty: Whether to request a pseudo-terminal for the command.
            max_retries: Maximum number of retries for the command.

        Returns:
            CommandResult: The result of the command execution.

        Raises:
            SSHConnectionError: If not connected to the server.
            CommandExecutionError: If the command execution fails.
        """
        if not self.ssh_client or not self.connected:
            logger.error("Not connected to %s", self.server_connection.host)
            raise SSHConnectionError("Not connected to server")

        retries = 0
        while retries <= max_retries:
            try:
                logger.debug("Executing command on %s: %s", self.server_connection.host, command)
                stdin, stdout, stderr = self.ssh_client.exec_command(command, get_pty=get_pty)

                stdout_str = stdout.read().decode("utf-8")
                stderr_str = stderr.read().decode("utf-8")

                # https://stackoverflow.com/a/38540137/1886653
                exit_status = stdout.channel.recv_exit_status()

                if exit_status != 0:
                    error_msg = f"Command '{command}' failed with exit status {exit_status}: {stderr_str}"
                    logger.warning(error_msg)
                    if retries < max_retries:
                        logger.info("Retrying command (attempt %d/%d)", retries + 1, max_retries)
                        retries += 1
                        continue
                    raise CommandExecutionError(error_msg)

                logger.debug("Command executed successfully on %s", self.server_connection.host)
                return CommandResult(stdout_str, stderr_str, exit_status)

            except paramiko.SSHException as e:
                if retries < max_retries:
                    logger.warning("SSH error, reconnecting and retrying (attempt %d/%d)", retries + 1, max_retries)
                    self.disconnect()
                    self.connect()
                    retries += 1
                    continue
                logger.error("SSH error executing command on %s: %s", self.server_connection.host, str(e))
                raise CommandExecutionError(f"SSH error: {str(e)}") from e
            except Exception as e:
                if retries < max_retries:
                    logger.warning("Error, retrying command (attempt %d/%d)", retries + 1, max_retries)
                    retries += 1
                    continue
                logger.error("Error executing command on %s: %s", self.server_connection.host, str(e))
                raise CommandExecutionError(f"Command execution error: {str(e)}") from e

    def check_samba_installed(self) -> None:
        """
        Check if Samba is installed on the server.

        Raises:
            SambaSoftwareNotFoundError: If Samba is not installed.
        """
        logger.info("Checking if Samba is installed on %s", self.server_connection.host)

        try:
            # Check if smbd is installed
            try:
                self.execute_command("which smbd")
            except CommandExecutionError:
                logger.error("smbd not found on %s", self.server_connection.host)
                raise SambaSoftwareNotFoundError("smbd not found. Please install Samba.") from None

            # Check if smbpasswd is installed
            try:
                self.execute_command("which smbpasswd")
            except CommandExecutionError:
                logger.error("smbpasswd not found on %s", self.server_connection.host)
                raise SambaSoftwareNotFoundError("smbpasswd not found. Please install Samba.") from None

            logger.info("Samba is installed on %s", self.server_connection.host)

        except SambaSoftwareNotFoundError:
            raise
        except Exception as e:
            logger.error("Error checking if Samba is installed on %s: %s", self.server_connection.host, str(e))
            raise SambaSoftwareNotFoundError(f"Error checking if Samba is installed: {str(e)}") from e

    def restart_samba_services(self) -> bool:
        """
        Restart Samba services on the server.

        Returns:
            bool: True if the services were restarted successfully, False otherwise.
        """
        logger.info("Restarting Samba services on %s", self.server_connection.host)

        # For testing environments, we'll try to restart but not fail if it doesn't work
        success = False

        try:
            # Try systemctl first (for systemd-based systems)
            try:
                self.execute_command("sudo systemctl restart smbd nmbd")
                logger.info("Restarted Samba services using systemctl on %s", self.server_connection.host)
                success = True
                return success
            except CommandExecutionError as e:
                if "systemctl: command not found" in str(e):
                    logger.debug("systemctl not found, trying service command")
                else:
                    logger.warning("Failed to restart Samba services using systemctl: %s", str(e))

            # Try service command (for SysV init systems)
            try:
                self.execute_command("sudo service smbd restart")
                self.execute_command("sudo service nmbd restart")
                logger.info("Restarted Samba services using service command on %s", self.server_connection.host)
                success = True
                return success
            except CommandExecutionError as e:
                if "service: command not found" in str(e):
                    logger.debug("service command not found, trying direct init scripts")
                else:
                    logger.warning("Failed to restart Samba services using service command: %s", str(e))

            # Try direct init scripts
            try:
                self.execute_command("sudo /etc/init.d/smbd restart")
                self.execute_command("sudo /etc/init.d/nmbd restart")
                logger.info("Restarted Samba services using init scripts on %s", self.server_connection.host)
                success = True
                return success
            except CommandExecutionError as e:
                logger.warning("Failed to restart Samba services using init scripts: %s", str(e))

            # If we got here, all restart methods failed
            logger.warning(
                "All methods to restart Samba services on %s failed. Continuing anyway for testing purposes.",
                self.server_connection.host,
            )
            return success

        except Exception as e:
            logger.error("Unexpected error restarting Samba services on %s: %s", self.server_connection.host, str(e))
            # Don't raise an exception, just return False
            return success

    def validate_samba_config(self) -> bool:
        """
        Validate the Samba configuration on the server.

        Returns:
            bool: True if the configuration is valid, False otherwise.

        Raises:
            CommandExecutionError: If validating the configuration fails.
        """
        logger.info("Validating Samba configuration on %s", self.server_connection.host)

        try:
            self.execute_command("testparm -s")
            logger.info("Samba configuration is valid on %s", self.server_connection.host)
            return True
        except CommandExecutionError as e:
            logger.warning("Samba configuration is invalid on %s: %s", self.server_connection.host, str(e))
            return False
        except Exception as e:
            logger.error("Error validating Samba configuration on %s: %s", self.server_connection.host, str(e))
            raise CommandExecutionError(f"Error validating Samba configuration: {str(e)}") from e

    # User-related methods

    def create_user(
        self, username: str, password: str, full_name: Optional[str] = None, description: Optional[str] = None
    ) -> SambaUser:
        """
        Create a new Samba user.

        Args:
            username: The username for the new user.
            password: The password for the new user.
            full_name: The full name of the user (optional).
            description: A description of the user (optional).

        Returns:
            The created SambaUser instance.
        """
        return self.user_service.create_user(username, password, full_name, description)

    def delete_user(self, user: SambaUser) -> None:
        """
        Delete a Samba user.

        Args:
            user: The SambaUser instance to delete.
        """
        self.user_service.delete_user(user)

    def modify_user(
        self,
        user: SambaUser,
        password: Optional[str] = None,
        full_name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> SambaUser:
        """
        Modify a Samba user.

        Args:
            user: The SambaUser instance to modify.
            password: The new password for the user (optional).
            full_name: The new full name for the user (optional).
            description: The new description for the user (optional).

        Returns:
            The updated SambaUser instance.
        """
        return self.user_service.modify_user(user, password, full_name, description)

    def get_users(self) -> list[SambaUser]:
        """
        Get all Samba users.

        Returns:
            A list of SambaUser instances.
        """
        return self.user_service.get_users()

    # Group-related methods

    def create_group(self, group_name: str, description: Optional[str] = None) -> SambaGroup:
        """
        Create a new Samba group.

        Args:
            group_name: The name for the new group.
            description: A description of the group (optional).

        Returns:
            The created SambaGroup instance.
        """
        return self.group_service.create_group(group_name, description)

    def delete_group(self, group: SambaGroup) -> None:
        """
        Delete a Samba group.

        Args:
            group: The SambaGroup instance to delete.
        """
        self.group_service.delete_group(group)

    def modify_group(self, group: SambaGroup, description: Optional[str] = None) -> SambaGroup:
        """
        Modify a Samba group.

        Args:
            group: The SambaGroup instance to modify.
            description: The new description for the group (optional).

        Returns:
            The updated SambaGroup instance.
        """
        return self.group_service.modify_group(group, description)

    def get_groups(self) -> list[SambaGroup]:
        """
        Get all Samba groups.

        Returns:
            A list of SambaGroup instances.
        """
        return self.group_service.get_groups()

    def add_user_to_group(self, user: SambaUser, group: SambaGroup) -> None:
        """
        Add a user to a group.

        Args:
            user: The SambaUser instance to add to the group.
            group: The SambaGroup instance to add the user to.
        """
        self.group_service.add_user_to_group(user, group)

    def remove_user_from_group(self, user: SambaUser, group: SambaGroup) -> None:
        """
        Remove a user from a group.

        Args:
            user: The SambaUser instance to remove from the group.
            group: The SambaGroup instance to remove the user from.
        """
        self.group_service.remove_user_from_group(user, group)

    # Share-related methods

    def create_share(
        self,
        path: str,
        name: str,
        description: Optional[str] = None,
        default_permission: str = SambaShare.Permission.READ_ONLY,
        is_public: bool = False,
        allowed_users: Optional[list[SambaUser]] = None,
        allowed_groups: Optional[list[SambaGroup]] = None,
        write_allowed_users: Optional[list[SambaUser]] = None,
        write_allowed_groups: Optional[list[SambaGroup]] = None,
        veto_files: Optional[str] = None,
        delete_veto_files: bool = False,
    ) -> SambaShare:
        """
        Create a new Samba share.

        Args:
            path: The absolute path of the directory on the server.
            name: The share name for this directory.
            description: A description of the share (optional).
            default_permission: The default permission for this share.
            is_public: Whether this share is accessible to all users.
            allowed_users: Users allowed to access this share (optional).
            allowed_groups: Groups allowed to access this share (optional).
            write_allowed_users: Users allowed to write to this share when permission is READ_WRITE (optional).
            write_allowed_groups: Groups allowed to write to this share when permission is READ_WRITE (optional).
            veto_files: File extensions to be vetoed, e.g., '/*.exe/*.bat/*.mp3/' (optional).
            delete_veto_files: Whether to delete veto files when they are created or accessed (optional).

        Returns:
            The created SambaShare instance.
        """
        return self.share_service.create_share(
            path, name, description, default_permission, is_public, allowed_users, allowed_groups,
            write_allowed_users, write_allowed_groups, veto_files, delete_veto_files
        )

    def delete_directory(self, share: SambaShare) -> None:
        """
        Delete a Samba share.

        Args:
            share: The SambaShare instance to delete.
        """
        self.share_service.delete_directory(share)

    def modify_directory(
        self,
        share: SambaShare,
        description: Optional[str] = None,
        default_permission: Optional[str] = None,
        is_public: Optional[bool] = None,
        allowed_users: Optional[list[SambaUser]] = None,
        allowed_groups: Optional[list[SambaGroup]] = None,
        write_allowed_users: Optional[list[SambaUser]] = None,
        write_allowed_groups: Optional[list[SambaGroup]] = None,
        veto_files: Optional[str] = None,
        delete_veto_files: Optional[bool] = None,
    ) -> SambaShare:
        """
        Modify a Samba share.

        Args:
            share: The SambaShare instance to modify.
            description: The new description for the share (optional).
            default_permission: The new default permission for the share (optional).
            is_public: Whether this share is accessible to all users (optional).
            allowed_users: Users allowed to access this share (optional).
            allowed_groups: Groups allowed to access this share (optional).
            write_allowed_users: Users allowed to write to this share when permission is READ_WRITE (optional).
            write_allowed_groups: Groups allowed to write to this share when permission is READ_WRITE (optional).
            veto_files: File extensions to be vetoed, e.g., '/*.exe/*.bat/*.mp3/' (optional).
            delete_veto_files: Whether to delete veto files when they are created or accessed (optional).

        Returns:
            The updated SambaShare instance.
        """
        return self.share_service.modify_directory(
            share, description, default_permission, is_public, allowed_users, allowed_groups,
            write_allowed_users, write_allowed_groups, veto_files, delete_veto_files
        )

    def get_shares(self) -> list[SambaShare]:
        """
        Get all Samba shares.

        Returns:
            A list of SambaShare instances.
        """
        return self.share_service.get_shares()

    def get_directory_details(self, share: SambaShare) -> dict:
        """
        Get details of a Samba share.

        Args:
            share: The SambaShare instance to get details for.

        Returns:
            A dictionary containing details of the share.
        """
        return self.share_service.get_directory_details(share)

    # System-related methods

    def get_service_status(self) -> dict:
        """
        Get the status of the Samba service.

        Returns:
            A dictionary containing the status of the Samba service.
        """
        return self.system_service.get_service_status()

    def get_connected_sessions(self) -> list[dict]:
        """
        Get all connected Samba sessions.

        Returns:
            A list of dictionaries containing information about connected sessions.
        """
        return self.system_service.get_connected_sessions()

    def get_resource_usage(self) -> dict:
        """
        Get resource usage information.

        Returns:
            A dictionary containing resource usage information.
        """
        return self.system_service.get_resource_usage()

    def get_logs(self, lines: int = 100, service: str = "smbd") -> list[str]:
        """
        Get Samba service logs.

        Args:
            lines: The number of log lines to retrieve.
            service: The service to get logs for (smbd or nmbd).

        Returns:
            A list of log lines.
        """
        return self.system_service.get_logs(lines, service)

    def get_samba_config(self) -> str:
        """
        Get the Samba configuration file content.

        Returns:
            The content of the Samba configuration file.
        """
        return self.system_service.get_samba_config()

    def get_file_tree(self, share: SambaShare) -> str:
        """
        Get the file tree of a share using the 'tree' command.

        Args:
            share: The SambaShare object.

        Returns:
            The file tree as a string.
        """
        return self.share_service.get_file_tree(share)

    def create_share_zip(self, share: SambaShare) -> str:
        """
        Create a zip archive of a share directory, ignoring hidden files.

        Args:
            share: The SambaShare object.

        Returns:
            The path to the local zip file.
        """
        return self.share_service.create_share_zip(share)
