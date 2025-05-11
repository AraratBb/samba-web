"""
Ubuntu-specific implementation of the Samba service.
"""

import logging
from typing import Optional

from django.db import transaction

from ..models import SambaDirectory, SambaGroup, SambaUser, ServerConnection
from .base import SambaService
from .exceptions import (
    CommandExecutionError,
    DirectoryCreationError,
    GroupCreationError,
    GroupModificationError,
    UserCreationError,
    UserModificationError,
)

logger = logging.getLogger(__name__)


class Ubuntu24SambaService(SambaService):
    """
    Ubuntu 24.04 specific implementation of the Samba service.

    This class implements the abstract methods defined in SambaService
    specifically for Ubuntu 24.04.
    """

    def __init__(self, server_connection: ServerConnection):
        """Initialize the Ubuntu 24.04 Samba service."""
        super().__init__(server_connection)
        logger.info("Initialized Ubuntu24SambaService for %s", server_connection)

    @transaction.atomic
    def create_group(self, group_name: str, description: Optional[str] = None) -> SambaGroup:
        """
        Create a Samba group on the Ubuntu server.

        Args:
            group_name: The name of the group to create.
            description: Optional description for the group.

        Returns:
            The created SambaGroup model instance.

        Raises:
            GroupCreationError: If group creation fails.
        """
        logger.info("Creating Samba group '%s'", group_name)

        try:
            # Check if group already exists in the database
            existing_group = SambaGroup.objects.filter(
                server_connection=self.server_connection, name=group_name
            ).first()

            if existing_group:
                logger.info("Group '%s' already exists in database, returning existing group", group_name)
                return existing_group

            # Check if system group already exists
            try:
                _, stdout, _ = self.execute_command(f"getent group {group_name}")
                if stdout:
                    logger.warning("Group '%s' already exists on system", group_name)
            except CommandExecutionError:
                # Group doesn't exist, create it
                logger.info("Creating system group '%s'", group_name)
                self.execute_command(f"sudo groupadd {group_name}")

            # Create the group in Samba (if needed)
            logger.info("Creating Samba group '%s'", group_name)

            # Create the group model instance
            group = SambaGroup.objects.create(
                server_connection=self.server_connection, name=group_name, description=description
            )

            logger.info("Successfully created Samba group '%s'", group_name)
            return group

        except CommandExecutionError as e:
            logger.error("Failed to create group '%s': %s", group_name, str(e))
            raise GroupCreationError(f"Failed to create group '{group_name}': {str(e)}") from e
        except Exception as e:
            logger.error("Unexpected error creating group '%s': %s", group_name, str(e))
            raise GroupCreationError(f"Unexpected error creating group '{group_name}': {str(e)}") from e

    @transaction.atomic
    def create_user(
        self, username: str, password: str, full_name: Optional[str] = None, description: Optional[str] = None
    ) -> SambaUser:
        """
        Create a Samba user on the Ubuntu server.

        Args:
            username: The username for the new user.
            password: The password for the new user.
            full_name: Optional full name for the user.
            description: Optional description for the user.

        Returns:
            The created SambaUser model instance.

        Raises:
            UserCreationError: If user creation fails.
        """
        logger.info("Creating Samba user '%s'", username)

        try:
            # Check if user already exists
            try:
                _, stdout, _ = self.execute_command(f"getent passwd {username}")
                if stdout:
                    logger.warning("User '%s' already exists", username)
            except CommandExecutionError:
                # User doesn't exist, create it
                logger.info("Creating system user '%s'", username)
                gecos = f'"{full_name}"' if full_name else '""'
                self.execute_command(f"sudo useradd -m -s /bin/bash -c {gecos} {username}")

            # Set the user's password
            logger.info("Setting password for user '%s'", username)
            # Use echo to pipe the password to passwd
            self.execute_command(f"echo '{username}:{password}' | sudo chpasswd")

            # Create the Samba user
            logger.info("Creating Samba user '%s'", username)
            # Use smbpasswd to add the user to Samba
            # First, create a temporary file with the password
            temp_file = f"/tmp/smbpasswd_{username}"
            self.execute_command(f"echo -e '{password}\\n{password}' > {temp_file}")
            # Add the user to Samba
            self.execute_command(f"sudo smbpasswd -a {username} -s < {temp_file}")
            # Enable the Samba user
            self.execute_command(f"sudo smbpasswd -e {username}")
            # Remove the temporary file
            self.execute_command(f"rm {temp_file}")

            # Create the user model instance
            user = SambaUser.objects.create(
                server_connection=self.server_connection,
                username=username,
                password=password,  # Note: In a real application, consider encrypting this
                full_name=full_name,
                description=description,
            )

            logger.info("Successfully created Samba user '%s'", username)
            return user

        except CommandExecutionError as e:
            logger.error("Failed to create user '%s': %s", username, str(e))
            raise UserCreationError(f"Failed to create user '{username}': {str(e)}") from e
        except Exception as e:
            logger.error("Unexpected error creating user '%s': %s", username, str(e))
            raise UserCreationError(f"Unexpected error creating user '{username}': {str(e)}") from e

    def add_user_to_group(self, user: SambaUser, group: SambaGroup) -> None:
        """
        Add a user to a group on the Ubuntu server.

        Args:
            user: The SambaUser to add to the group.
            group: The SambaGroup to add the user to.

        Raises:
            UserModificationError: If adding the user to the group fails.
            GroupModificationError: If the group doesn't exist.
        """
        logger.info("Adding user '%s' to group '%s'", user.username, group.name)

        try:
            # Check if group exists
            try:
                self.execute_command(f"getent group {group.name}")
            except CommandExecutionError as e:
                logger.error("Group '%s' does not exist", group.name)
                raise GroupModificationError(f"Group '{group.name}' does not exist") from e

            # Add user to group
            self.execute_command(f"sudo usermod -a -G {group.name} {user.username}")

            # Update the model relationship
            if user not in group.members.all():
                group.members.add(user)
                group.save()

            logger.info("Successfully added user '%s' to group '%s'", user.username, group.name)

        except CommandExecutionError as e:
            logger.error("Failed to add user '%s' to group '%s': %s", user.username, group.name, str(e))
            error_msg = f"Failed to add user '{user.username}' to group '{group.name}': {str(e)}"
            raise UserModificationError(error_msg) from e
        except Exception as e:
            logger.error("Unexpected error adding user '%s' to group '%s': %s", user.username, group.name, str(e))
            raise UserModificationError(
                f"Unexpected error adding user '{user.username}' to group '{group.name}': {str(e)}"
            ) from e

    @transaction.atomic
    def create_directory(
        self,
        path: str,
        name: str,
        description: Optional[str] = None,
        default_permission: str = SambaDirectory.READ_ONLY,
        is_public: bool = False,
        allowed_users: Optional[list[SambaUser]] = None,
        allowed_groups: Optional[list[SambaGroup]] = None,
    ) -> SambaDirectory:
        """
        Create a Samba directory on the Ubuntu server.

        Args:
            path: The absolute path of the directory on the server.
            name: The share name for this directory.
            description: Optional description for the directory.
            default_permission: Default permission for the directory.
            is_public: Whether the directory is accessible to all users.
            allowed_users: List of users allowed to access the directory.
            allowed_groups: List of groups allowed to access the directory.

        Returns:
            The created SambaDirectory model instance.

        Raises:
            DirectoryCreationError: If directory creation fails.
            DirectoryPermissionError: If setting permissions fails.
        """
        logger.info("Creating Samba directory '%s' with share name '%s'", path, name)

        try:
            # Create the directory if it doesn't exist
            self.execute_command(f"sudo mkdir -p {path}")

            # Verify the directory was created
            _, stdout, _ = self.execute_command(f"sudo test -d {path} && echo 'Directory exists'")
            if "Directory exists" not in stdout:
                logger.error("Failed to create directory '%s'", path)
                raise DirectoryCreationError(f"Failed to create directory '{path}': Directory does not exist after creation")

            # Set appropriate permissions based on the access level
            if is_public:
                logger.info("Setting public permissions for directory '%s'", path)
                self.execute_command(f"sudo chmod 0777 {path}")
            else:
                logger.info("Setting restricted permissions for directory '%s'", path)
                # Set base permissions
                self.execute_command(f"sudo chmod 0770 {path}")

                # Set ownership
                # First, determine the primary group to use
                primary_group = None
                if allowed_groups and len(allowed_groups) > 0:
                    primary_group = allowed_groups[0].name

                # Set ownership
                if primary_group:
                    logger.info("Setting ownership of directory '%s' to root:%s", path, primary_group)
                    self.execute_command(f"sudo chown root:{primary_group} {path}")
                else:
                    logger.info("Setting ownership of directory '%s' to root:root", path)
                    self.execute_command(f"sudo chown root:root {path}")

            # Update the Samba configuration
            logger.info("Adding share '%s' to Samba configuration", name)

            # Create a temporary file with the share configuration
            share_config = f"""
[{name}]
    path = {path}
    comment = {description or name}
    browseable = yes
    """

            if is_public:
                share_config += """
    guest ok = yes
    read only = no
    create mask = 0777
    directory mask = 0777
    """
                # Log the share configuration for debugging
                logger.info("Share configuration for public directory: %s", share_config)
            else:
                # Set read/write permissions based on default_permission
                if default_permission == SambaDirectory.READ_ONLY:
                    share_config += """
    read only = yes
    """
                elif default_permission == SambaDirectory.READ_WRITE:
                    share_config += """
    read only = no
    create mask = 0770
    directory mask = 0770
    """
                elif default_permission == SambaDirectory.FULL_ACCESS:
                    share_config += """
    read only = no
    create mask = 0770
    directory mask = 0770
    """

                # Add user/group restrictions
                valid_users = []
                if allowed_users:
                    valid_users.extend([user.username for user in allowed_users])

                if allowed_groups:
                    valid_users.extend([f"@{group.name}" for group in allowed_groups])

                if valid_users:
                    share_config += f"""
    valid users = {' '.join(valid_users)}
    """

            # Write the configuration to a temporary file
            temp_file = f"/tmp/smb_share_{name}"
            self.execute_command(f"echo '{share_config}' > {temp_file}")

            # Append the configuration to smb.conf
            self.execute_command(f"sudo bash -c 'cat {temp_file} >> /etc/samba/smb.conf'")

            # Remove the temporary file
            self.execute_command(f"rm {temp_file}")

            # Validate the configuration
            self.validate_samba_config()

            # Restart Samba services
            restart_success = self.restart_samba_services()
            if not restart_success:
                logger.warning("Failed to restart Samba services after creating directory '%s', but continuing", path)

            # Create the directory model instance
            directory = SambaDirectory.objects.create(
                server_connection=self.server_connection,
                path=path,
                name=name,
                description=description,
                default_permission=default_permission,
                is_public=is_public,
            )

            # Add allowed users and groups
            if allowed_users:
                directory.allowed_users.set(allowed_users)

            if allowed_groups:
                directory.allowed_groups.set(allowed_groups)

            logger.info("Successfully created Samba directory '%s' with share name '%s'", path, name)
            return directory

        except CommandExecutionError as e:
            logger.error("Failed to create directory '%s': %s", path, str(e))
            raise DirectoryCreationError(f"Failed to create directory '{path}': {str(e)}") from e
        except Exception as e:
            logger.error("Unexpected error creating directory '%s': %s", path, str(e))
            raise DirectoryCreationError(f"Unexpected error creating directory '{path}': {str(e)}") from e
