import logging
from typing import Dict, List, Optional

from ..models import SambaGroup, SambaShare, SambaUser, ServerConnection
from .base import SambaService
from .ubuntu_group import UbuntuGroupService
from .ubuntu_share import UbuntuShareService
from .ubuntu_system import UbuntuSystemService
from .ubuntu_user import UbuntuUserService

logger = logging.getLogger(__name__)


class Ubuntu24SambaService(SambaService):
    """
    Facade class that delegates to specialized service classes for Ubuntu 24.04.
    This class implements the SambaService interface and delegates to the specialized
    service classes for user, group, share, and system operations.
    """

    def __init__(self, server_connection: ServerConnection):
        """
        Initialize the Ubuntu24SambaService.

        Args:
            server_connection: The ServerConnection instance to use.
        """
        super().__init__(server_connection)
        self.user_service = UbuntuUserService(self)
        self.group_service = UbuntuGroupService(self)
        self.share_service = UbuntuShareService(self)
        self.system_service = UbuntuSystemService(self)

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

    def get_users(self) -> List[SambaUser]:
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

    def get_groups(self) -> List[SambaGroup]:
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
        default_permission: str = SambaShare.READ_ONLY,
        is_public: bool = False,
        allowed_users: Optional[List[SambaUser]] = None,
        allowed_groups: Optional[List[SambaGroup]] = None,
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

        Returns:
            The created SambaShare instance.
        """
        return self.share_service.create_share(
            path, name, description, default_permission, is_public, allowed_users, allowed_groups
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
        allowed_users: Optional[List[SambaUser]] = None,
        allowed_groups: Optional[List[SambaGroup]] = None,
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

        Returns:
            The updated SambaShare instance.
        """
        return self.share_service.modify_directory(
            share, description, default_permission, is_public, allowed_users, allowed_groups
        )

    def get_shares(self) -> List[SambaShare]:
        """
        Get all Samba shares.

        Returns:
            A list of SambaShare instances.
        """
        return self.share_service.get_shares()

    def get_directory_details(self, share: SambaShare) -> Dict:
        """
        Get details of a Samba share.

        Args:
            share: The SambaShare instance to get details for.

        Returns:
            A dictionary containing details of the share.
        """
        return self.share_service.get_directory_details(share)

    # System-related methods

    def get_service_status(self) -> Dict:
        """
        Get the status of the Samba service.

        Returns:
            A dictionary containing the status of the Samba service.
        """
        return self.system_service.get_service_status()

    def get_connected_sessions(self) -> List[Dict]:
        """
        Get all connected Samba sessions.

        Returns:
            A list of dictionaries containing information about connected sessions.
        """
        return self.system_service.get_connected_sessions()

    def get_resource_usage(self) -> Dict:
        """
        Get resource usage information.

        Returns:
            A dictionary containing resource usage information.
        """
        return self.system_service.get_resource_usage()

    def get_logs(self, lines: int = 100, service: str = "smbd") -> List[str]:
        """
        Get Samba service logs.

        Args:
            lines: The number of log lines to retrieve.
            service: The service to get logs for (smbd or nmbd).

        Returns:
            A list of log lines.
        """
        return self.system_service.get_logs(lines, service)
