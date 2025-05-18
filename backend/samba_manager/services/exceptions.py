"""
Custom exceptions for Samba service operations.
"""


class SambaServiceException(Exception):
    """Base exception for all Samba service operations."""

    pass


class ConnectionException(SambaServiceException):
    """Base exception for connection-related errors."""

    pass


class SSHConnectionError(ConnectionException):
    """Exception raised when SSH connection fails."""

    pass


class AuthenticationError(ConnectionException):
    """Exception raised when authentication fails."""

    pass


class SambaException(SambaServiceException):
    """Base exception for Samba-related errors."""

    pass


class SambaSoftwareNotFoundError(SambaException):
    """Exception raised when Samba software is not found on the server."""

    pass


class SambaConfigurationError(SambaException):
    """Exception raised when there's an error in Samba configuration."""

    pass


class UserException(SambaServiceException):
    """Base exception for user-related errors."""

    pass


class UserCreationError(UserException):
    """Exception raised when user creation fails."""

    pass


class UserModificationError(UserException):
    """Exception raised when user modification fails."""

    pass


class UserDeletionError(UserException):
    """Exception raised when user deletion fails."""

    pass


class GroupException(SambaServiceException):
    """Base exception for group-related errors."""

    pass


class GroupCreationError(GroupException):
    """Exception raised when group creation fails."""

    pass


class GroupModificationError(GroupException):
    """Exception raised when group modification fails."""

    pass


class GroupDeletionError(GroupException):
    """Exception raised when group deletion fails."""

    pass


class DirectoryException(SambaServiceException):
    """Base exception for directory-related errors."""

    pass


class DirectoryCreationError(DirectoryException):
    """Exception raised when directory creation fails."""

    pass


class DirectoryPermissionError(DirectoryException):
    """Exception raised when setting directory permissions fails."""

    pass


class DirectoryModificationError(DirectoryException):
    """Exception raised when directory modification fails."""

    pass


class DirectoryDeletionError(DirectoryException):
    """Exception raised when directory deletion fails."""

    pass


class MonitoringException(SambaServiceException):
    """Base exception for monitoring-related errors."""

    pass


class ServiceStatusError(MonitoringException):
    """Exception raised when getting service status fails."""

    pass


class SessionsInfoError(MonitoringException):
    """Exception raised when getting sessions information fails."""

    pass


class ResourceUsageError(MonitoringException):
    """Exception raised when getting resource usage information fails."""

    pass


class LogsAccessError(MonitoringException):
    """Exception raised when accessing logs fails."""

    pass


class CommandExecutionError(SambaServiceException):
    """Exception raised when a command execution fails."""

    def __init__(self, command, return_code=None, stdout=None, stderr=None):
        self.command = command
        self.return_code = return_code
        self.stdout = stdout
        self.stderr = stderr

        if return_code is not None:
            message = f"Command '{command}' failed with return code {return_code}.\nStdout: {stdout}\nStderr: {stderr}"
        else:
            message = command  # In this case, command is actually the error message

        super().__init__(message)
