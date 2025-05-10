# This module contains service classes for interacting with Samba servers.

from .base import SambaService
from .exceptions import (
    AuthenticationError,
    CommandExecutionError,
    ConnectionException,
    DirectoryCreationError,
    DirectoryException,
    DirectoryPermissionError,
    GroupCreationError,
    GroupDeletionError,
    GroupException,
    GroupModificationError,
    SambaConfigurationError,
    SambaException,
    SambaServiceException,
    SambaSoftwareNotFoundError,
    SSHConnectionError,
    UserCreationError,
    UserDeletionError,
    UserException,
    UserModificationError,
)
from .factory import UnsupportedDistributionError, get_samba_service
from .ubuntu import Ubuntu24SambaService

__all__ = [
    "SambaService",
    "Ubuntu24SambaService",
    "get_samba_service",
    "SambaServiceException",
    "ConnectionException",
    "SSHConnectionError",
    "AuthenticationError",
    "SambaException",
    "SambaSoftwareNotFoundError",
    "SambaConfigurationError",
    "UserException",
    "UserCreationError",
    "UserModificationError",
    "UserDeletionError",
    "GroupException",
    "GroupCreationError",
    "GroupModificationError",
    "GroupDeletionError",
    "DirectoryException",
    "DirectoryCreationError",
    "DirectoryPermissionError",
    "CommandExecutionError",
    "UnsupportedDistributionError",
]
