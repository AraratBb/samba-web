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
    DirectoryDeletionError,
    DirectoryModificationError,
    GroupCreationError,
    GroupDeletionError,
    GroupModificationError,
    LogsAccessError,
    ResourceUsageError,
    ServiceStatusError,
    SessionsInfoError,
    UserCreationError,
    UserDeletionError,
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

    @transaction.atomic
    def delete_user(self, user: SambaUser) -> None:
        """
        Delete a Samba user from the Ubuntu server.

        Args:
            user: The SambaUser to delete.

        Raises:
            UserDeletionError: If user deletion fails.
        """
        logger.info("Deleting Samba user '%s'", user.username)

        try:
            # Check if user exists in Samba
            try:
                _, stdout, _ = self.execute_command(f"sudo pdbedit -L | grep -q {user.username} && echo 'exists'")
                if "exists" in stdout:
                    # Remove user from Samba
                    logger.info("Removing user '%s' from Samba", user.username)
                    self.execute_command(f"sudo smbpasswd -x {user.username}")
                else:
                    logger.warning("User '%s' does not exist in Samba", user.username)
            except CommandExecutionError as e:
                logger.warning("Error checking if user exists in Samba: %s", e)

            # Check if user exists in system
            try:
                _, stdout, _ = self.execute_command(f"getent passwd {user.username} && echo 'exists'")
                if "exists" in stdout:
                    # Remove user from system
                    logger.info("Removing user '%s' from system", user.username)
                    self.execute_command(f"sudo userdel -r {user.username}")
                else:
                    logger.warning("User '%s' does not exist in system", user.username)
            except CommandExecutionError as e:
                logger.warning("Error checking if user exists in system: %s", e)

            # Delete from database
            user.delete()
            logger.info("Successfully deleted Samba user '%s'", user.username)

        except CommandExecutionError as e:
            logger.error("Failed to delete user '%s': %s", user.username, str(e))
            raise UserDeletionError(f"Failed to delete user '{user.username}': {str(e)}") from e
        except Exception as e:
            logger.error("Unexpected error deleting user '%s': %s", user.username, str(e))
            raise UserDeletionError(f"Unexpected error deleting user '{user.username}': {str(e)}") from e

    @transaction.atomic
    def modify_user(
        self,
        user: SambaUser,
        password: Optional[str] = None,
        full_name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> SambaUser:
        """
        Modify a Samba user on the Ubuntu server.

        Args:
            user: The SambaUser to modify.
            password: Optional new password for the user.
            full_name: Optional new full name for the user.
            description: Optional new description for the user.

        Returns:
            The modified SambaUser model instance.

        Raises:
            UserModificationError: If user modification fails.
        """
        logger.info("Modifying Samba user '%s'", user.username)

        try:
            # Check if user exists
            try:
                self.execute_command(f"getent passwd {user.username}")
            except CommandExecutionError as e:
                logger.error("User '%s' does not exist", user.username)
                raise UserModificationError(f"User '{user.username}' does not exist") from e

            # Update password if provided
            if password:
                logger.info("Updating password for user '%s'", user.username)
                # Use echo to pipe the password to passwd
                self.execute_command(f"echo '{user.username}:{password}' | sudo chpasswd")

                # Update Samba password
                temp_file = f"/tmp/smbpasswd_{user.username}"
                self.execute_command(f"echo -e '{password}\\n{password}' > {temp_file}")
                self.execute_command(f"sudo smbpasswd -a {user.username} -s < {temp_file}")
                self.execute_command(f"rm {temp_file}")

                # Update the model
                user.password = password

            # Update full name if provided
            if full_name:
                logger.info("Updating full name for user '%s'", user.username)
                gecos = f'"{full_name}"'
                self.execute_command(f"sudo usermod -c {gecos} {user.username}")

                # Update the model
                user.full_name = full_name

            # Update description if provided (only in the model, not on the system)
            if description:
                logger.info("Updating description for user '%s'", user.username)
                user.description = description

            # Save the model
            user.save()

            logger.info("Successfully modified Samba user '%s'", user.username)
            return user

        except CommandExecutionError as e:
            logger.error("Failed to modify user '%s': %s", user.username, str(e))
            raise UserModificationError(f"Failed to modify user '{user.username}': {str(e)}") from e
        except Exception as e:
            logger.error("Unexpected error modifying user '%s': %s", user.username, str(e))
            raise UserModificationError(f"Unexpected error modifying user '{user.username}': {str(e)}") from e

    def get_users(self) -> list[SambaUser]:
        """
        Get a list of all Samba users on the server.

        Returns:
            A list of SambaUser model instances.
        """
        logger.info("Getting list of Samba users")

        try:
            # Get users from database
            users = SambaUser.objects.filter(server_connection=self.server_connection)
            logger.info("Found %d Samba users in database", len(users))
            return list(users)
        except Exception as e:
            logger.error("Error getting Samba users: %s", str(e))
            return []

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

    def remove_user_from_group(self, user: SambaUser, group: SambaGroup) -> None:
        """
        Remove a user from a group on the Ubuntu server.

        Args:
            user: The SambaUser to remove from the group.
            group: The SambaGroup to remove the user from.

        Raises:
            UserModificationError: If removing the user from the group fails.
            GroupModificationError: If the group doesn't exist.
        """
        logger.info("Removing user '%s' from group '%s'", user.username, group.name)

        try:
            # Check if group exists
            try:
                self.execute_command(f"getent group {group.name}")
            except CommandExecutionError as e:
                logger.error("Group '%s' does not exist", group.name)
                raise GroupModificationError(f"Group '{group.name}' does not exist") from e

            # Check if user is in the group
            _, stdout, _ = self.execute_command(f"groups {user.username}")
            if group.name not in stdout:
                logger.warning("User '%s' is not in group '%s'", user.username, group.name)
                # Remove from model relationship if it exists
                if user in group.members.all():
                    group.members.remove(user)
                    group.save()
                return

            # Get current groups for user
            _, stdout, _ = self.execute_command(f"groups {user.username}")
            groups = stdout.split(":")[1].strip().split()

            # Remove the target group
            if group.name in groups:
                groups.remove(group.name)

            # If there are other groups, set them
            if groups:
                # Create a comma-separated list of groups
                groups_str = ",".join(groups)
                self.execute_command(f"sudo usermod -G {groups_str} {user.username}")
            else:
                # If no groups left, use usermod with empty group list
                self.execute_command(f"sudo usermod -G '' {user.username}")

            # Update the model relationship
            if user in group.members.all():
                group.members.remove(user)
                group.save()

            logger.info("Successfully removed user '%s' from group '%s'", user.username, group.name)

        except CommandExecutionError as e:
            logger.error("Failed to remove user '%s' from group '%s': %s", user.username, group.name, str(e))
            error_msg = f"Failed to remove user '{user.username}' from group '{group.name}': {str(e)}"
            raise UserModificationError(error_msg) from e
        except Exception as e:
            logger.error("Unexpected error removing user '%s' from group '%s': %s", user.username, group.name, str(e))
            raise UserModificationError(
                f"Unexpected error removing user '{user.username}' from group '{group.name}': {str(e)}"
            ) from e

    @transaction.atomic
    def delete_group(self, group: SambaGroup) -> None:
        """
        Delete a Samba group from the Ubuntu server.

        Args:
            group: The SambaGroup to delete.

        Raises:
            GroupDeletionError: If group deletion fails.
        """
        logger.info("Deleting Samba group '%s'", group.name)

        try:
            # Check if group exists
            try:
                _, stdout, _ = self.execute_command(f"getent group {group.name} && echo 'exists'")
                if "exists" in stdout:
                    # Remove group from system
                    logger.info("Removing group '%s' from system", group.name)
                    self.execute_command(f"sudo groupdel {group.name}")
                else:
                    logger.warning("Group '%s' does not exist in system", group.name)
            except CommandExecutionError as e:
                logger.warning("Error checking if group exists: %s", e)

            # Delete from database
            group.delete()
            logger.info("Successfully deleted Samba group '%s'", group.name)

        except CommandExecutionError as e:
            logger.error("Failed to delete group '%s': %s", group.name, str(e))
            raise GroupDeletionError(f"Failed to delete group '{group.name}': {str(e)}") from e
        except Exception as e:
            logger.error("Unexpected error deleting group '%s': %s", group.name, str(e))
            raise GroupDeletionError(f"Unexpected error deleting group '{group.name}': {str(e)}") from e

    @transaction.atomic
    def modify_group(self, group: SambaGroup, description: Optional[str] = None) -> SambaGroup:
        """
        Modify a Samba group on the Ubuntu server.

        Args:
            group: The SambaGroup to modify.
            description: Optional new description for the group.

        Returns:
            The modified SambaGroup model instance.

        Raises:
            GroupModificationError: If group modification fails.
        """
        logger.info("Modifying Samba group '%s'", group.name)

        try:
            # Check if group exists
            try:
                self.execute_command(f"getent group {group.name}")
            except CommandExecutionError as e:
                logger.error("Group '%s' does not exist", group.name)
                raise GroupModificationError(f"Group '{group.name}' does not exist") from e

            # Update description if provided (only in the model, not on the system)
            if description:
                logger.info("Updating description for group '%s'", group.name)
                group.description = description

            # Save the model
            group.save()

            logger.info("Successfully modified Samba group '%s'", group.name)
            return group

        except CommandExecutionError as e:
            logger.error("Failed to modify group '%s': %s", group.name, str(e))
            raise GroupModificationError(f"Failed to modify group '{group.name}': {str(e)}") from e
        except Exception as e:
            logger.error("Unexpected error modifying group '%s': %s", group.name, str(e))
            raise GroupModificationError(f"Unexpected error modifying group '{group.name}': {str(e)}") from e

    def get_groups(self) -> list[SambaGroup]:
        """
        Get a list of all Samba groups on the server.

        Returns:
            A list of SambaGroup model instances.
        """
        logger.info("Getting list of Samba groups")

        try:
            # Get groups from database
            groups = SambaGroup.objects.filter(server_connection=self.server_connection)
            logger.info("Found %d Samba groups in database", len(groups))
            return list(groups)
        except Exception as e:
            logger.error("Error getting Samba groups: %s", str(e))
            return []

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
                raise DirectoryCreationError(
                    f"Failed to create directory '{path}': Directory does not exist after creation"
                )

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

    @transaction.atomic
    def delete_directory(self, directory: SambaDirectory) -> None:
        """
        Delete a Samba directory from the Ubuntu server.

        Args:
            directory: The SambaDirectory to delete.

        Raises:
            DirectoryDeletionError: If directory deletion fails.
        """
        logger.info("Deleting Samba directory '%s' with share name '%s'", directory.path, directory.name)

        try:
            # Check if directory exists
            try:
                _, stdout, _ = self.execute_command(f"sudo test -d {directory.path} && echo 'exists'")
                if "exists" in stdout:
                    # Remove directory from system
                    logger.info("Removing directory '%s' from system", directory.path)
                    self.execute_command(f"sudo rm -rf {directory.path}")
                else:
                    logger.warning("Directory '%s' does not exist in system", directory.path)
            except CommandExecutionError as e:
                logger.warning("Error checking if directory exists: %s", e)
                # Try to remove anyway
                try:
                    self.execute_command(f"sudo rm -rf {directory.path}")
                except Exception as e2:
                    logger.warning("Error removing directory: %s", e2)

            # Remove from smb.conf
            try:
                # Check if the share exists in smb.conf
                _, stdout, _ = self.execute_command(
                    f"sudo grep -q '\\[{directory.name}\\]' /etc/samba/smb.conf && echo 'exists'"
                )
                if "exists" in stdout:
                    logger.info("Removing share '%s' from Samba configuration", directory.name)
                    self.execute_command(f"sudo sed -i '/\\[{directory.name}\\]/,/^$/d' /etc/samba/smb.conf")
                else:
                    logger.warning("Share '%s' does not exist in Samba configuration", directory.name)
            except CommandExecutionError as e:
                logger.warning("Error checking if share exists in smb.conf: %s", e)
                # Try to remove anyway
                try:
                    self.execute_command(f"sudo sed -i '/\\[{directory.name}\\]/,/^$/d' /etc/samba/smb.conf")
                except Exception as e2:
                    logger.warning("Error removing share from smb.conf: %s", e2)

            # Restart Samba services
            restart_success = self.restart_samba_services()
            if not restart_success:
                logger.warning(
                    "Failed to restart Samba services after deleting directory '%s', but continuing", directory.path
                )

            # Delete from database
            directory.delete()
            logger.info(
                "Successfully deleted Samba directory '%s' with share name '%s'", directory.path, directory.name
            )

        except CommandExecutionError as e:
            logger.error("Failed to delete directory '%s': %s", directory.path, str(e))
            raise DirectoryDeletionError(f"Failed to delete directory '{directory.path}': {str(e)}") from e
        except Exception as e:
            logger.error("Unexpected error deleting directory '%s': %s", directory.path, str(e))
            raise DirectoryDeletionError(f"Unexpected error deleting directory '{directory.path}': {str(e)}") from e

    @transaction.atomic
    def modify_directory(
        self,
        directory: SambaDirectory,
        description: Optional[str] = None,
        default_permission: Optional[str] = None,
        is_public: Optional[bool] = None,
        allowed_users: Optional[list[SambaUser]] = None,
        allowed_groups: Optional[list[SambaGroup]] = None,
    ) -> SambaDirectory:
        """
        Modify a Samba directory on the Ubuntu server.

        Args:
            directory: The SambaDirectory to modify.
            description: Optional new description for the directory.
            default_permission: Optional new default permission for the directory.
            is_public: Optional new public status for the directory.
            allowed_users: Optional new list of users allowed to access the directory.
            allowed_groups: Optional new list of groups allowed to access the directory.

        Returns:
            The modified SambaDirectory model instance.

        Raises:
            DirectoryModificationError: If directory modification fails.
        """
        logger.info("Modifying Samba directory '%s' with share name '%s'", directory.path, directory.name)

        try:
            # Check if directory exists
            try:
                _, stdout, _ = self.execute_command(f"sudo test -d {directory.path} && echo 'exists'")
                if "exists" not in stdout:
                    logger.error("Directory '%s' does not exist", directory.path)
                    raise DirectoryModificationError(f"Directory '{directory.path}' does not exist")
            except CommandExecutionError as e:
                logger.error("Error checking if directory exists: %s", e)
                raise DirectoryModificationError(f"Error checking if directory exists: {str(e)}") from e

            # Update the model with new values if provided
            if description is not None:
                directory.description = description

            if default_permission is not None:
                directory.default_permission = default_permission

            if is_public is not None:
                directory.is_public = is_public

                # Update permissions based on public status
                if is_public:
                    logger.info("Setting public permissions for directory '%s'", directory.path)
                    self.execute_command(f"sudo chmod 0777 {directory.path}")
                else:
                    logger.info("Setting restricted permissions for directory '%s'", directory.path)
                    self.execute_command(f"sudo chmod 0770 {directory.path}")

                    # Set ownership if allowed_groups is provided
                    if allowed_groups and len(allowed_groups) > 0:
                        primary_group = allowed_groups[0].name
                        logger.info("Setting ownership of directory '%s' to root:%s", directory.path, primary_group)
                        self.execute_command(f"sudo chown root:{primary_group} {directory.path}")

            # Update allowed users if provided
            if allowed_users is not None:
                directory.allowed_users.set(allowed_users)

            # Update allowed groups if provided
            if allowed_groups is not None:
                directory.allowed_groups.set(allowed_groups)

            # Save the model
            directory.save()

            # Update the Samba configuration
            logger.info("Updating share '%s' in Samba configuration", directory.name)

            # Create a temporary file with the share configuration
            share_config = f"""
[{directory.name}]
    path = {directory.path}
    comment = {directory.description or directory.name}
    browseable = yes
    """

            if directory.is_public:
                share_config += """
    guest ok = yes
    read only = no
    create mask = 0777
    directory mask = 0777
    """
            else:
                # Set read/write permissions based on default_permission
                if directory.default_permission == SambaDirectory.READ_ONLY:
                    share_config += """
    read only = yes
    """
                elif directory.default_permission == SambaDirectory.READ_WRITE:
                    share_config += """
    read only = no
    create mask = 0770
    directory mask = 0770
    """
                elif directory.default_permission == SambaDirectory.FULL_ACCESS:
                    share_config += """
    read only = no
    create mask = 0770
    directory mask = 0770
    """

                # Add user/group restrictions
                valid_users = []
                allowed_users_list = list(directory.allowed_users.all())
                if allowed_users_list:
                    valid_users.extend([user.username for user in allowed_users_list])

                allowed_groups_list = list(directory.allowed_groups.all())
                if allowed_groups_list:
                    valid_users.extend([f"@{group.name}" for group in allowed_groups_list])

                if valid_users:
                    share_config += f"""
    valid users = {' '.join(valid_users)}
    """

            # Remove the old share configuration
            try:
                self.execute_command(f"sudo sed -i '/\\[{directory.name}\\]/,/^$/d' /etc/samba/smb.conf")
            except CommandExecutionError as e:
                logger.warning("Error removing old share configuration: %s", e)

            # Write the new configuration to a temporary file
            temp_file = f"/tmp/smb_share_{directory.name}"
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
                logger.warning(
                    "Failed to restart Samba services after modifying directory '%s', but continuing", directory.path
                )

            logger.info(
                "Successfully modified Samba directory '%s' with share name '%s'", directory.path, directory.name
            )
            return directory

        except CommandExecutionError as e:
            logger.error("Failed to modify directory '%s': %s", directory.path, str(e))
            raise DirectoryModificationError(f"Failed to modify directory '{directory.path}': {str(e)}") from e
        except Exception as e:
            logger.error("Unexpected error modifying directory '%s': %s", directory.path, str(e))
            raise DirectoryModificationError(
                f"Unexpected error modifying directory '{directory.path}': {str(e)}"
            ) from e

    def get_directories(self) -> list[SambaDirectory]:
        """
        Get a list of all Samba directories on the server.

        Returns:
            A list of SambaDirectory model instances.
        """
        logger.info("Getting list of Samba directories")

        try:
            # Get directories from database
            directories = SambaDirectory.objects.filter(server_connection=self.server_connection)
            logger.info("Found %d Samba directories in database", len(directories))
            return list(directories)
        except Exception as e:
            logger.error("Error getting Samba directories: %s", str(e))
            return []

    def get_directory_details(self, directory: SambaDirectory) -> dict:
        """
        Get detailed information about a Samba directory.

        Args:
            directory: The SambaDirectory to get details for.

        Returns:
            A dictionary containing detailed information about the directory.

        Raises:
            DirectoryModificationError: If getting directory details fails.
        """
        logger.info("Getting details for Samba directory '%s' with share name '%s'", directory.path, directory.name)

        try:
            details = {
                "path": directory.path,
                "name": directory.name,
                "description": directory.description,
                "default_permission": directory.default_permission,
                "is_public": directory.is_public,
                "allowed_users": list(directory.allowed_users.all()),
                "allowed_groups": list(directory.allowed_groups.all()),
                "created_at": directory.created_at,
                "updated_at": directory.updated_at,
            }

            # Get additional information from the system
            try:
                # Get directory size
                _, stdout, _ = self.execute_command(f"sudo du -sh {directory.path} | cut -f1")
                details["size"] = stdout.strip()

                # Get directory permissions
                _, stdout, _ = self.execute_command(f"sudo stat -c '%a' {directory.path}")
                details["permissions"] = stdout.strip()

                # Get directory owner and group
                _, stdout, _ = self.execute_command(f"sudo stat -c '%U:%G' {directory.path}")
                owner, group = stdout.strip().split(":")
                details["owner"] = owner
                details["group"] = group

                # Get share configuration from smb.conf
                _, stdout, _ = self.execute_command(f"sudo grep -A 10 '\\[{directory.name}\\]' /etc/samba/smb.conf")
                details["smb_config"] = stdout.strip()
            except CommandExecutionError as e:
                logger.warning("Error getting additional directory details: %s", e)

            logger.info("Successfully got details for Samba directory '%s'", directory.path)
            return details

        except Exception as e:
            logger.error("Error getting details for directory '%s': %s", directory.path, str(e))
            raise DirectoryModificationError(f"Error getting details for directory '{directory.path}': {str(e)}") from e

    def get_service_status(self) -> dict:
        """
        Get the status of Samba services.

        Returns:
            A dictionary containing the status of Samba services.

        Raises:
            ServiceStatusError: If getting service status fails.
        """
        logger.info("Getting Samba service status")

        try:
            status = {
                "smbd": {
                    "active": False,
                    "status": "",
                    "pid": None,
                    "uptime": None,
                },
                "nmbd": {
                    "active": False,
                    "status": "",
                    "pid": None,
                    "uptime": None,
                },
            }

            # Get smbd status
            try:
                _, stdout, _ = self.execute_command("systemctl is-active smbd")
                status["smbd"]["active"] = stdout.strip() == "active"
                status["smbd"]["status"] = stdout.strip()

                # Get more details if active
                if status["smbd"]["active"]:
                    # Get PID
                    _, stdout, _ = self.execute_command("pidof smbd | tr ' ' '\\n' | head -n 1")
                    if stdout.strip():
                        status["smbd"]["pid"] = int(stdout.strip())

                        # Get uptime
                        _, stdout, _ = self.execute_command(f"ps -p {status['smbd']['pid']} -o etimes= -o etime=")
                        if stdout.strip():
                            parts = stdout.strip().split()
                            if len(parts) >= 2:
                                status["smbd"]["uptime"] = {
                                    "seconds": int(parts[0]),
                                    "human_readable": parts[1],
                                }
            except CommandExecutionError as e:
                logger.warning("Error getting smbd status: %s", e)

            # Get nmbd status
            try:
                _, stdout, _ = self.execute_command("systemctl is-active nmbd")
                status["nmbd"]["active"] = stdout.strip() == "active"
                status["nmbd"]["status"] = stdout.strip()

                # Get more details if active
                if status["nmbd"]["active"]:
                    # Get PID
                    _, stdout, _ = self.execute_command("pidof nmbd")
                    if stdout.strip():
                        status["nmbd"]["pid"] = int(stdout.strip())

                        # Get uptime
                        _, stdout, _ = self.execute_command(f"ps -p {status['nmbd']['pid']} -o etimes= -o etime=")
                        if stdout.strip():
                            parts = stdout.strip().split()
                            if len(parts) >= 2:
                                status["nmbd"]["uptime"] = {
                                    "seconds": int(parts[0]),
                                    "human_readable": parts[1],
                                }
            except CommandExecutionError as e:
                logger.warning("Error getting nmbd status: %s", e)

            # Get overall status
            status["overall"] = {
                "active": status["smbd"]["active"] and status["nmbd"]["active"],
                "message": (
                    "All services are running"
                    if (status["smbd"]["active"] and status["nmbd"]["active"])
                    else "Some services are not running"
                ),
            }

            logger.info("Successfully got Samba service status")
            return status

        except Exception as e:
            logger.error("Error getting Samba service status: %s", str(e))
            raise ServiceStatusError(f"Error getting Samba service status: {str(e)}") from e

    def get_connected_sessions(self) -> list[dict]:
        """
        Get information about connected Samba sessions.

        Returns:
            A list of dictionaries containing information about connected sessions.

        Raises:
            SessionsInfoError: If getting sessions information fails.
        """
        logger.info("Getting connected Samba sessions")

        try:
            sessions = []

            # Get connected sessions using smbstatus
            try:
                _, stdout, _ = self.execute_command("sudo smbstatus --json", get_pty=True)

                # If JSON output is supported
                if stdout.strip() and stdout.strip()[0] == "{":
                    import json

                    data = json.loads(stdout)

                    # Process sessions from JSON
                    if "sessions" in data:
                        for session in data["sessions"].values():
                            sessions.append(
                                {
                                    "username": session.get("username", "unknown"),
                                    "client": session.get("remote_machine", "unknown"),
                                    "encryption": session.get("encryption", "unknown"),
                                    "protocol": session.get("session_dialect", "unknown"),
                                    # todo: parse tcons
                                    # "connected_at": session.get("connected_at", "unknown"),
                                }
                            )
                else:
                    # Fallback to parsing text output
                    _, stdout, _ = self.execute_command("sudo smbstatus -b")
                    lines = stdout.strip().split("\n")

                    # Find the sessions section
                    session_section = False
                    for line in lines:
                        if "-------------------" in line:
                            session_section = True
                            continue

                        if session_section and line.strip() and not line.startswith("PID"):
                            parts = line.split()
                            if len(parts) >= 5:
                                sessions.append(
                                    {
                                        "username": parts[0],
                                        "client": parts[3],
                                        "protocol": parts[4] if len(parts) > 4 else "unknown",
                                        "connected_at": "unknown",
                                        "encryption": "unknown",
                                    }
                                )
            except CommandExecutionError as e:
                logger.warning("Error getting connected sessions: %s", e)

            logger.info("Found %d connected Samba sessions", len(sessions))
            return sessions

        except Exception as e:
            logger.error("Error getting connected Samba sessions: %s", str(e))
            raise SessionsInfoError(f"Error getting connected Samba sessions: {str(e)}") from e

    def get_resource_usage(self) -> dict:
        """
        Get resource usage information for Samba services.

        Returns:
            A dictionary containing resource usage information.

        Raises:
            ResourceUsageError: If getting resource usage information fails.
        """
        logger.info("Getting Samba resource usage")

        try:
            usage = {
                "cpu": {
                    "smbd": 0.0,
                    "nmbd": 0.0,
                    "total": 0.0,
                },
                "memory": {
                    "smbd": 0,
                    "nmbd": 0,
                    "total": 0,
                },
                "disk": {
                    "total": 0,
                    "used": 0,
                    "free": 0,
                    "usage_percent": 0.0,
                },
                "shares": {},
            }

            # Get CPU and memory usage for smbd
            try:
                _, stdout, _ = self.execute_command("pidof smbd | tr ' ' '\\n'")
                pids = stdout.strip().split()

                total_cpu = 0.0
                total_memory = 0

                for pid in pids:
                    if pid:
                        _, stdout, _ = self.execute_command(f"ps -p {pid} -o %cpu=,%mem=")
                        if stdout.strip():
                            parts = stdout.strip().split()
                            if len(parts) >= 2:
                                cpu = float(parts[0])
                                memory = float(parts[1])
                                total_cpu += cpu
                                total_memory += memory

                usage["cpu"]["smbd"] = total_cpu
                usage["memory"]["smbd"] = total_memory
            except CommandExecutionError as e:
                logger.warning("Error getting smbd resource usage: %s", e)

            # Get CPU and memory usage for nmbd
            try:
                _, stdout, _ = self.execute_command("pidof nmbd")
                pid = stdout.strip()

                if pid:
                    _, stdout, _ = self.execute_command(f"ps -p {pid} -o %cpu=,%mem=")
                    if stdout.strip():
                        parts = stdout.strip().split()
                        if len(parts) >= 2:
                            usage["cpu"]["nmbd"] = float(parts[0])
                            usage["memory"]["nmbd"] = float(parts[1])
            except CommandExecutionError as e:
                logger.warning("Error getting nmbd resource usage: %s", e)

            # Calculate totals
            usage["cpu"]["total"] = usage["cpu"]["smbd"] + usage["cpu"]["nmbd"]
            usage["memory"]["total"] = usage["memory"]["smbd"] + usage["memory"]["nmbd"]

            # Get disk usage for Samba directories
            try:
                directories = self.get_directories()

                for directory in directories:
                    try:
                        _, stdout, _ = self.execute_command(f"df -h {directory.path} | tail -n 1")
                        if stdout.strip():
                            parts = stdout.strip().split()
                            if len(parts) >= 5:
                                usage["shares"][directory.name] = {
                                    "path": directory.path,
                                    "total": parts[1],
                                    "used": parts[2],
                                    "free": parts[3],
                                    "usage_percent": parts[4],
                                }
                    except CommandExecutionError as e:
                        logger.warning("Error getting disk usage for directory %s: %s", directory.path, e)
            except Exception as e:
                logger.warning("Error getting directories for disk usage: %s", e)

            # Get overall disk usage for /srv/samba
            try:
                _, stdout, _ = self.execute_command("df -h /srv/samba | tail -n 1")
                if stdout.strip():
                    parts = stdout.strip().split()
                    if len(parts) >= 5:
                        usage["disk"]["total"] = parts[1]
                        usage["disk"]["used"] = parts[2]
                        usage["disk"]["free"] = parts[3]
                        usage["disk"]["usage_percent"] = parts[4]
            except CommandExecutionError as e:
                logger.warning("Error getting overall disk usage: %s", e)

            logger.info("Successfully got Samba resource usage")
            return usage

        except Exception as e:
            logger.error("Error getting Samba resource usage: %s", str(e))
            raise ResourceUsageError(f"Error getting Samba resource usage: {str(e)}") from e

    def get_logs(self, lines: int = 100, service: str = "smbd") -> list[str]:
        """
        Get logs for Samba services.

        Args:
            lines: Number of lines to retrieve (default: 100).
            service: Service to get logs for ('smbd' or 'nmbd', default: 'smbd').

        Returns:
            A list of log lines.

        Raises:
            LogsAccessError: If accessing logs fails.
        """
        logger.info("Getting Samba logs for service '%s'", service)

        try:
            logs = []

            # Validate service parameter
            if service not in ["smbd", "nmbd"]:
                raise LogsAccessError(f"Invalid service: {service}. Must be 'smbd' or 'nmbd'")

            # Get logs using journalctl
            try:
                _, stdout, _ = self.execute_command(f"sudo journalctl -u {service} -n {lines}")
                logs = stdout.strip().split("\n")
            except CommandExecutionError as e:
                logger.warning("Error getting logs using journalctl: %s", e)

                # Fallback to log files
                try:
                    _, stdout, _ = self.execute_command(f"sudo tail -n {lines} /var/log/samba/{service}.log")
                    logs = stdout.strip().split("\n")
                except CommandExecutionError as e2:
                    logger.warning("Error getting logs from log file: %s", e2)

                    # Try another common location
                    try:
                        _, stdout, _ = self.execute_command(f"sudo tail -n {lines} /var/log/{service}.log")
                        logs = stdout.strip().split("\n")
                    except CommandExecutionError as e3:
                        logger.error("Error getting logs from all known locations: %s", e3)
                        raise LogsAccessError(f"Error getting logs for service '{service}': {str(e3)}") from e3

            logger.info("Successfully got %d log lines for service '%s'", len(logs), service)
            return logs

        except LogsAccessError:
            # Re-raise LogsAccessError
            raise
        except Exception as e:
            logger.error("Error getting Samba logs: %s", str(e))
            raise LogsAccessError(f"Error getting Samba logs: {str(e)}") from e
