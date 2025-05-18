from abc import ABC, abstractmethod
from typing import Optional

from ..models import SambaGroup, SambaShare, SambaUser


class UserService(ABC):
    """Base class for user-related operations."""

    @abstractmethod
    def create_user(
        self, username: str, password: str, full_name: Optional[str] = None, description: Optional[str] = None
    ) -> SambaUser:
        """Create a new Samba user."""
        pass

    @abstractmethod
    def delete_user(self, user: SambaUser) -> None:
        """Delete a Samba user."""
        pass

    @abstractmethod
    def modify_user(
        self,
        user: SambaUser,
        password: Optional[str] = None,
        full_name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> SambaUser:
        """Modify a Samba user."""
        pass

    @abstractmethod
    def get_users(self) -> list[SambaUser]:
        """Get all Samba users."""
        pass


class GroupService(ABC):
    """Base class for group-related operations."""

    @abstractmethod
    def create_group(self, group_name: str, description: Optional[str] = None) -> SambaGroup:
        """Create a new Samba group."""
        pass

    @abstractmethod
    def delete_group(self, group: SambaGroup) -> None:
        """Delete a Samba group."""
        pass

    @abstractmethod
    def modify_group(self, group: SambaGroup, description: Optional[str] = None) -> SambaGroup:
        """Modify a Samba group."""
        pass

    @abstractmethod
    def get_groups(self) -> list[SambaGroup]:
        """Get all Samba groups."""
        pass

    @abstractmethod
    def add_user_to_group(self, user: SambaUser, group: SambaGroup) -> None:
        """Add a user to a group."""
        pass

    @abstractmethod
    def remove_user_from_group(self, user: SambaUser, group: SambaGroup) -> None:
        """Remove a user from a group."""
        pass


class ShareService(ABC):
    """Base class for share-related operations."""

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
        """Create a new Samba share."""
        pass

    @abstractmethod
    def delete_directory(self, share: SambaShare) -> None:
        """Delete a Samba share."""
        pass

    @abstractmethod
    def modify_directory(
        self,
        share: SambaShare,
        description: Optional[str] = None,
        default_permission: Optional[str] = None,
        is_public: Optional[bool] = None,
        allowed_users: Optional[list[SambaUser]] = None,
        allowed_groups: Optional[list[SambaGroup]] = None,
    ) -> SambaShare:
        """Modify a Samba share."""
        pass

    @abstractmethod
    def get_shares(self) -> list[SambaShare]:
        """Get all Samba shares."""
        pass

    @abstractmethod
    def get_directory_details(self, share: SambaShare) -> dict:
        """Get details of a Samba share."""
        pass


class SystemService(ABC):
    """Base class for system-related operations."""

    @abstractmethod
    def get_service_status(self) -> dict:
        """Get the status of the Samba service."""
        pass

    @abstractmethod
    def get_connected_sessions(self) -> list[dict]:
        """Get all connected Samba sessions."""
        pass

    @abstractmethod
    def get_resource_usage(self) -> dict:
        """Get resource usage information."""
        pass

    @abstractmethod
    def get_logs(self, lines: int = 100, service: str = "smbd") -> list[str]:
        """Get Samba service logs."""
        pass
