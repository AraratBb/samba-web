import logging
from typing import TYPE_CHECKING, Optional

from django.db import transaction

from ..models import SambaGroup, SambaUser
from .exceptions import (
    CommandExecutionError,
    GroupCreationError,
    GroupDeletionError,
    GroupModificationError,
)
from .service_classes import GroupService

if TYPE_CHECKING:
    from .ubuntu_facade import Ubuntu24SambaService  # Avoid circular import

logger = logging.getLogger(__name__)


class UbuntuGroupService(GroupService):
    """Implementation of GroupService for Ubuntu 24.04."""

    def __init__(self, samba_service: "Ubuntu24SambaService"):
        """
        Initialize the UbuntuGroupService.

        Args:
            samba_service: The Ubuntu24SambaService instance to use for command execution.
        """
        self.samba_service = samba_service
        self.server_connection = samba_service.server_connection

    def create_group(self, group_name: str, description: Optional[str] = None) -> SambaGroup:
        """
        Create a new Samba group on Ubuntu 24.04.

        Args:
            group_name: The name for the new group.
            description: A description of the group (optional).

        Returns:
            The created SambaGroup instance.

        Raises:
            GroupCreationError: If the group creation fails.
        """
        logger.info("Creating Samba group %s on %s", group_name, self.server_connection.host)

        try:
            # Check if group already exists
            try:
                self.samba_service.execute_command(f"getent group {group_name}")
                raise GroupCreationError(f"Group {group_name} already exists")
            except CommandExecutionError:
                # This is expected if the group doesn't exist
                pass

            # Create system group
            self.samba_service.execute_command(f"sudo groupadd {group_name}")

            # Create SambaGroup in database
            with transaction.atomic():
                samba_group = SambaGroup.objects.create(
                    server_connection=self.server_connection,
                    name=group_name,
                    description=description,
                )

            logger.info("Successfully created Samba group %s on %s", group_name, self.server_connection.host)
            return samba_group

        except Exception as e:
            logger.exception(
                "Failed to create Samba group %s on %s: %s", group_name, self.server_connection.host, str(e)
            )
            # Try to clean up if group was partially created
            try:
                self.samba_service.execute_command(f"sudo groupdel {group_name}")
            except Exception:
                pass

            raise GroupCreationError(f"Failed to create group {group_name}: {str(e)}") from e

    def delete_group(self, group: SambaGroup) -> None:
        """
        Delete a Samba group on Ubuntu 24.04.

        Args:
            group: The SambaGroup instance to delete.

        Raises:
            GroupDeletionError: If the group deletion fails.
        """
        logger.info("Deleting Samba group %s on %s", group.name, self.server_connection.host)

        try:
            # Delete system group
            self.samba_service.execute_command(f"sudo groupdel {group.name}")

            # Delete from database
            group.delete()

            logger.info("Successfully deleted Samba group %s on %s", group.name, self.server_connection.host)

        except Exception as e:
            logger.exception(
                "Failed to delete Samba group %s on %s: %s", group.name, self.server_connection.host, str(e)
            )
            raise GroupDeletionError(f"Failed to delete group {group.name}: {str(e)}") from e

    def modify_group(self, group: SambaGroup, description: Optional[str] = None) -> SambaGroup:
        """
        Modify a Samba group on Ubuntu 24.04.

        Args:
            group: The SambaGroup instance to modify.
            description: The new description for the group (optional).

        Returns:
            The updated SambaGroup instance.

        Raises:
            GroupModificationError: If the group modification fails.
        """
        logger.info("Modifying Samba group %s on %s", group.name, self.server_connection.host)

        try:
            # Update description if provided
            if description is not None:
                group.description = description
                group.save()

            logger.info("Successfully modified Samba group %s on %s", group.name, self.server_connection.host)
            return group

        except Exception as e:
            logger.exception(
                "Failed to modify Samba group %s on %s: %s", group.name, self.server_connection.host, str(e)
            )
            raise GroupModificationError(f"Failed to modify group {group.name}: {str(e)}") from e

    def get_groups(self) -> list[SambaGroup]:
        """
        Get all Samba groups on Ubuntu 24.04.

        Returns:
            A list of SambaGroup instances.
        """
        logger.info("Getting Samba groups on %s", self.server_connection.host)

        # Get groups from database
        return list(SambaGroup.objects.filter(server_connection=self.server_connection))

    def add_user_to_group(self, user: SambaUser, group: SambaGroup) -> None:
        """
        Add a user to a group on Ubuntu 24.04.

        Args:
            user: The SambaUser instance to add to the group.
            group: The SambaGroup instance to add the user to.

        Raises:
            GroupModificationError: If adding the user to the group fails.
        """
        logger.info("Adding user %s to group %s on %s", user.username, group.name, self.server_connection.host)

        try:
            # Add user to system group
            self.samba_service.execute_command(f"sudo usermod -a -G {group.name} {user.username}")

            # Add user to group in database
            if user not in group.members.all():
                group.members.add(user)

            logger.info(
                "Successfully added user %s to group %s on %s", user.username, group.name, self.server_connection.host
            )

        except Exception as e:
            logger.exception(
                "Failed to add user %s to group %s on %s: %s",
                user.username,
                group.name,
                self.server_connection.host,
                str(e),
            )
            raise GroupModificationError(f"Failed to add user {user.username} to group {group.name}: {str(e)}") from e

    def remove_user_from_group(self, user: SambaUser, group: SambaGroup) -> None:
        """
        Remove a user from a group on Ubuntu 24.04.

        Args:
            user: The SambaUser instance to remove from the group.
            group: The SambaGroup instance to remove the user from.

        Raises:
            GroupModificationError: If removing the user from the group fails.
        """
        logger.info("Removing user %s from group %s on %s", user.username, group.name, self.server_connection.host)

        try:
            # Remove user from group in database first (this is safer and doesn't depend on system commands)
            if user in group.members.all():
                group.members.remove(user)

            # Try to remove the user from the system group
            try:
                # Get all groups the user is in using a more reliable method
                groups_output = self.samba_service.execute_command(f"id -Gn {user.username}")
                groups_list = [g.strip() for g in groups_output.strip().split()]

                # Remove the group from the list if it exists
                if group.name in groups_list:
                    groups_list.remove(group.name)

                # Set the new groups for the user
                if groups_list:
                    groups_str = ",".join(groups_list)
                    self.samba_service.execute_command(f"sudo usermod -G {groups_str} {user.username}")
                else:
                    # If no groups left, use gpasswd to remove from the specific group
                    self.samba_service.execute_command(f"sudo gpasswd -d {user.username} {group.name}")
            except Exception as e:
                # Log the error but don't fail the operation if the database update succeeded
                logger.warning(
                    "Failed to remove user %s from system group %s on %s: %s",
                    user.username,
                    group.name,
                    self.server_connection.host,
                    str(e),
                )

            logger.info(
                "Successfully removed user %s from group %s on %s",
                user.username,
                group.name,
                self.server_connection.host,
            )

        except Exception as e:
            logger.exception(
                "Failed to remove user %s from group %s on %s: %s",
                user.username,
                group.name,
                self.server_connection.host,
                str(e),
            )
            error_msg = f"Failed to remove user {user.username} from group {group.name}: {str(e)}"
            raise GroupModificationError(error_msg) from e
