import logging
from abc import ABC, abstractmethod
from typing import Optional

from .exceptions import CommandExecutionError

logger = logging.getLogger(__name__)


class SambaCommand(ABC):
    """Base class for Samba commands."""

    @abstractmethod
    def execute(self) -> str:
        """
        Execute the command.

        Returns:
            The command output.

        Raises:
            CommandExecutionError: If the command execution fails.
        """
        pass


class SSHCommand(SambaCommand):
    """Command for executing SSH commands."""

    def __init__(self, ssh_client, command: str, get_pty: bool = False):
        """
        Initialize the SSHCommand.

        Args:
            ssh_client: The SSH client to use for command execution.
            command: The command to execute.
            get_pty: Whether to request a pseudo-terminal for the command.
        """
        self.ssh_client = ssh_client
        self.command = command
        self.get_pty = get_pty

    def execute(self) -> str:
        """
        Execute the SSH command.

        Returns:
            The command output.

        Raises:
            CommandExecutionError: If the command execution fails.
        """
        logger.debug("Executing SSH command: %s", self.command)

        try:
            # Execute the command
            stdin, stdout, stderr = self.ssh_client.exec_command(self.command, get_pty=self.get_pty)

            # Get the command output
            output = stdout.read().decode("utf-8")
            error = stderr.read().decode("utf-8")

            # Check if the command failed
            exit_status = stdout.channel.recv_exit_status()
            if exit_status != 0:
                error_message = error.strip() if error.strip() else f"Command exited with status {exit_status}"
                logger.error("SSH command failed: %s\nError: %s", self.command, error_message)
                raise CommandExecutionError(f"Command failed: {error_message}")

            logger.debug("SSH command output: %s", output)
            return output

        except Exception as e:
            logger.exception("SSH command execution failed: %s", self.command)
            raise CommandExecutionError(f"Failed to execute command: {str(e)}") from e


class CommandExecutor:
    """Executor for Samba commands."""

    def __init__(self, ssh_client):
        """
        Initialize the CommandExecutor.

        Args:
            ssh_client: The SSH client to use for command execution.
        """
        self.ssh_client = ssh_client

    def execute_ssh_command(self, command: str, get_pty: bool = False) -> str:
        """
        Execute an SSH command.

        Args:
            command: The command to execute.
            get_pty: Whether to request a pseudo-terminal for the command.

        Returns:
            The command output.

        Raises:
            CommandExecutionError: If the command execution fails.
        """
        ssh_command = SSHCommand(self.ssh_client, command, get_pty)
        return ssh_command.execute()


# Concrete command classes for specific operations


class CreateUserCommand(SambaCommand):
    """Command for creating a Samba user."""

    def __init__(self, executor: CommandExecutor, username: str, password: str, full_name: Optional[str] = None):
        """
        Initialize the CreateUserCommand.

        Args:
            executor: The CommandExecutor to use for command execution.
            username: The username for the new user.
            password: The password for the new user.
            full_name: The full name of the user (optional).
        """
        self.executor = executor
        self.username = username
        self.password = password
        self.full_name = full_name

    def execute(self) -> str:
        """
        Execute the command to create a Samba user.

        Returns:
            The command output.

        Raises:
            CommandExecutionError: If the command execution fails.
        """
        logger.info("Creating Samba user: %s", self.username)

        # Check if user already exists
        try:
            self.executor.execute_ssh_command(f"id {self.username}")
            raise CommandExecutionError(f"User {self.username} already exists")
        except CommandExecutionError:
            # This is expected if the user doesn't exist
            pass

        # Create system user
        useradd_cmd = "useradd -m -s /bin/bash"
        if self.full_name:
            useradd_cmd += f" -c '{self.full_name}'"
        useradd_cmd += f" {self.username}"

        self.executor.execute_ssh_command(useradd_cmd)

        # Set password
        self.executor.execute_ssh_command(f"echo -e '{self.password}\n{self.password}' | passwd {self.username}")

        # Add to Samba
        self.executor.execute_ssh_command(f"echo -e '{self.password}\n{self.password}' | smbpasswd -a {self.username}")

        # Enable Samba user
        return self.executor.execute_ssh_command(f"smbpasswd -e {self.username}")


class GetServiceStatusCommand(SambaCommand):
    """Command for getting the Samba service status."""

    def __init__(self, executor: CommandExecutor):
        """
        Initialize the GetServiceStatusCommand.

        Args:
            executor: The CommandExecutor to use for command execution.
        """
        self.executor = executor

    def execute(self) -> dict:
        """
        Execute the command to get the Samba service status.

        Returns:
            A dictionary containing the service status.

        Raises:
            CommandExecutionError: If the command execution fails.
        """
        logger.info("Getting Samba service status")

        # Check if smbd is running
        try:
            smbd_status = self.executor.execute_ssh_command("systemctl is-active smbd")
            smbd_running = smbd_status.strip() == "active"
        except Exception:
            smbd_running = False

        # Check if nmbd is running
        try:
            nmbd_status = self.executor.execute_ssh_command("systemctl is-active nmbd")
            nmbd_running = nmbd_status.strip() == "active"
        except Exception:
            nmbd_running = False

        return {
            "smbd_running": smbd_running,
            "nmbd_running": nmbd_running,
            "status": (
                "running" if smbd_running and nmbd_running else "partial" if smbd_running or nmbd_running else "stopped"
            ),
        }
