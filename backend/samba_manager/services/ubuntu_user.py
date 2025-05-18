import logging
from typing import TYPE_CHECKING, Optional

from django.db import transaction

from ..models import SambaUser
from .exceptions import (
    CommandExecutionError,
    UserCreationError,
    UserDeletionError,
    UserModificationError,
)
from .service_classes import UserService

logger = logging.getLogger(__name__)

if TYPE_CHECKING:
    from .ubuntu_facade import Ubuntu24SambaService  # Avoid circular import


class UbuntuUserService(UserService):
    """Implementation of UserService for Ubuntu 24.04."""

    def __init__(self, samba_service: "Ubuntu24SambaService"):
        """
        Initialize the UbuntuUserService.

        Args:
            samba_service: The Ubuntu24SambaService instance to use for command execution.
        """
        self.samba_service = samba_service
        self.server_connection = samba_service.server_connection

    def create_user(
        self, username: str, password: str, full_name: Optional[str] = None, description: Optional[str] = None
    ) -> SambaUser:
        """
        Create a new Samba user on Ubuntu 24.04.

        Args:
            username: The username for the new user.
            password: The password for the new user.
            full_name: The full name of the user (optional).
            description: A description of the user (optional).

        Returns:
            The created SambaUser instance.

        Raises:
            UserCreationError: If the user creation fails.
        """
        logger.info("Creating Samba user %s on %s", username, self.server_connection.host)

        try:
            # Check if user already exists
            try:
                self.samba_service.execute_command(f"id {username}")
                raise UserCreationError(f"User {username} already exists")
            except CommandExecutionError:
                # This is expected if the user doesn't exist
                pass

            # Create system user
            useradd_cmd = "useradd -m -s /bin/bash"
            if full_name:
                useradd_cmd += f" -c '{full_name}'"
            useradd_cmd += f" {username}"

            self.samba_service.execute_command(f"sudo {useradd_cmd}")

            # Set password
            self.samba_service.execute_command(f"echo -e '{password}\n{password}' | sudo passwd {username}")

            # Add to Samba
            self.samba_service.execute_command(f"echo -e '{password}\n{password}' | sudo smbpasswd -a {username}")

            # Enable Samba user
            self.samba_service.execute_command(f"sudo smbpasswd -e {username}")

            # Create SambaUser in database
            with transaction.atomic():
                samba_user = SambaUser.objects.create(
                    server_connection=self.server_connection,
                    username=username,
                    password=password,  # Note: In a real app, this should be encrypted
                    full_name=full_name,
                    description=description,
                )

            logger.info("Successfully created Samba user %s on %s", username, self.server_connection.host)
            return samba_user

        except Exception as e:
            logger.exception("Failed to create Samba user %s on %s: %s", username, self.server_connection.host, str(e))
            # Try to clean up if user was partially created
            try:
                self.samba_service.execute_command(f"sudo smbpasswd -x {username}")
            except Exception:
                pass

            try:
                self.samba_service.execute_command(f"sudo userdel -r {username}")
            except Exception:
                pass

            raise UserCreationError(f"Failed to create user {username}: {str(e)}") from e

    def delete_user(self, user: SambaUser) -> None:
        """
        Delete a Samba user on Ubuntu 24.04.

        Args:
            user: The SambaUser instance to delete.

        Raises:
            UserDeletionError: If the user deletion fails.
        """
        logger.info("Deleting Samba user %s on %s", user.username, self.server_connection.host)

        try:
            # Remove from Samba
            self.samba_service.execute_command(f"sudo smbpasswd -x {user.username}")

            # Delete system user
            self.samba_service.execute_command(f"sudo userdel -r {user.username}")

            # Delete from database
            user.delete()

            logger.info("Successfully deleted Samba user %s on %s", user.username, self.server_connection.host)

        except Exception as e:
            logger.exception(
                "Failed to delete Samba user %s on %s: %s", user.username, self.server_connection.host, str(e)
            )
            raise UserDeletionError(f"Failed to delete user {user.username}: {str(e)}") from e

    def modify_user(
        self,
        user: SambaUser,
        password: Optional[str] = None,
        full_name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> SambaUser:
        """
        Modify a Samba user on Ubuntu 24.04.

        Args:
            user: The SambaUser instance to modify.
            password: The new password for the user (optional).
            full_name: The new full name for the user (optional).
            description: The new description for the user (optional).

        Returns:
            The updated SambaUser instance.

        Raises:
            UserModificationError: If the user modification fails.
        """
        logger.info("Modifying Samba user %s on %s", user.username, self.server_connection.host)

        try:
            # Update password if provided
            if password:
                self.samba_service.execute_command(f"echo -e '{password}\n{password}' | sudo passwd {user.username}")
                self.samba_service.execute_command(f"echo -e '{password}\n{password}' | sudo smbpasswd {user.username}")
                user.password = password

            # Update full name if provided
            if full_name is not None and full_name != user.full_name:
                self.samba_service.execute_command(f"sudo usermod -c '{full_name}' {user.username}")
                user.full_name = full_name

            # Update description if provided
            if description is not None:
                user.description = description

            # Save changes to database
            user.save()

            logger.info("Successfully modified Samba user %s on %s", user.username, self.server_connection.host)
            return user

        except Exception as e:
            logger.exception(
                "Failed to modify Samba user %s on %s: %s", user.username, self.server_connection.host, str(e)
            )
            raise UserModificationError(f"Failed to modify user {user.username}: {str(e)}") from e

    def get_users(self) -> list[SambaUser]:
        """
        Get all Samba users on Ubuntu 24.04.

        Returns:
            A list of SambaUser instances.
        """
        logger.info("Getting Samba users on %s", self.server_connection.host)

        # Get users from database
        return list(SambaUser.objects.filter(server_connection=self.server_connection))
