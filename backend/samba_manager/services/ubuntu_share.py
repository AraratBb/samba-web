import logging
from typing import TYPE_CHECKING, Optional

from django.db import transaction

from ..models import SambaGroup, SambaShare, SambaUser
from .exceptions import (
    CommandExecutionError,
    DirectoryCreationError,
    DirectoryDeletionError,
    DirectoryModificationError,
)
from .service_classes import ShareService

if TYPE_CHECKING:
    from .ubuntu_facade import Ubuntu24SambaService  # Avoid circular import

logger = logging.getLogger(__name__)


class UbuntuShareService(ShareService):
    """Implementation of ShareService for Ubuntu 24.04."""

    def __init__(self, samba_service: "Ubuntu24SambaService"):
        """
        Initialize the UbuntuShareService.

        Args:
            samba_service: The Ubuntu24SambaService instance to use for command execution.
        """
        self.samba_service = samba_service
        self.server_connection = samba_service.server_connection

    def create_share(
        self,
        path: str,
        name: str,
        description: Optional[str] = None,
        default_permission: str = SambaShare.READ_ONLY,
        is_public: bool = False,
        allowed_users: Optional[list[SambaUser]] = None,
        allowed_groups: Optional[list[SambaGroup]] = None,
    ) -> SambaShare:
        """
        Create a new Samba share on Ubuntu 24.04.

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

        Raises:
            DirectoryCreationError: If the share creation fails.
        """
        logger.info("Creating Samba share %s at %s on %s", name, path, self.server_connection.host)

        try:
            # Check if directory exists
            try:
                self.samba_service.execute_command(f"test -d {path}")
            except CommandExecutionError:
                # Create directory if it doesn't exist
                self.samba_service.execute_command(f"sudo mkdir -p {path}")

            # Set directory permissions
            self.samba_service.execute_command(f"sudo chmod 777 {path}")  # Set to 777 for simplicity, adjust as needed

            # Create share in smb.conf
            self._update_smb_conf_for_share(
                path, name, description, default_permission, is_public, allowed_users, allowed_groups
            )

            # Restart Samba to apply changes, but don't fail if it doesn't work
            restart_success = self.samba_service.restart_samba_services()
            if not restart_success:
                logger.warning(
                    "Failed to restart Samba services after creating share %s. "
                    "The share may not be immediately available.",
                    name,
                )

            # Create SambaShare in database
            with transaction.atomic():
                samba_share = SambaShare.objects.create(
                    server_connection=self.server_connection,
                    path=path,
                    name=name,
                    description=description,
                    default_permission=default_permission,
                    is_public=is_public,
                )

                # Add allowed users and groups
                if allowed_users:
                    samba_share.allowed_users.set(allowed_users)

                if allowed_groups:
                    samba_share.allowed_groups.set(allowed_groups)

            logger.info("Successfully created Samba share %s at %s on %s", name, path, self.server_connection.host)
            return samba_share

        except Exception as e:
            logger.exception(
                "Failed to create Samba share %s at %s on %s: %s", name, path, self.server_connection.host, str(e)
            )
            # Try to clean up if share was partially created
            try:
                self._remove_share_from_smb_conf(name)
                self.samba_service.restart_samba_services()
            except Exception:
                pass

            raise DirectoryCreationError(f"Failed to create share {name} at {path}: {str(e)}") from e

    def delete_directory(self, share: SambaShare) -> None:
        """
        Delete a Samba share on Ubuntu 24.04.

        Args:
            share: The SambaShare instance to delete.

        Raises:
            DirectoryDeletionError: If the share deletion fails.
        """
        logger.info("Deleting Samba share %s at %s on %s", share.name, share.path, self.server_connection.host)

        try:
            # Remove share from smb.conf
            self._remove_share_from_smb_conf(share.name)

            # Restart Samba to apply changes, but don't fail if it doesn't work
            restart_success = self.samba_service.restart_samba_services()
            if not restart_success:
                logger.warning(
                    "Failed to restart Samba services after deleting share %s. "
                    "The share may still appear to be available until the server is restarted.",
                    share.name,
                )

            # Delete directory if it exists
            try:
                self.samba_service.execute_command(f"test -d {share.path}")
                self.samba_service.execute_command(f"sudo rm -rf {share.path}")
            except CommandExecutionError:
                # Directory doesn't exist, which is fine
                pass

            # Delete from database
            share.delete()

            logger.info(
                "Successfully deleted Samba share %s at %s on %s", share.name, share.path, self.server_connection.host
            )

        except Exception as e:
            logger.exception(
                "Failed to delete Samba share %s at %s on %s: %s",
                share.name,
                share.path,
                self.server_connection.host,
                str(e),
            )
            raise DirectoryDeletionError(f"Failed to delete share {share.name} at {share.path}: {str(e)}") from e

    def modify_directory(
        self,
        share: SambaShare,
        description: Optional[str] = None,
        default_permission: Optional[str] = None,
        is_public: Optional[bool] = None,
        allowed_users: Optional[list[SambaUser]] = None,
        allowed_groups: Optional[list[SambaGroup]] = None,
    ) -> SambaShare:
        """
        Modify a Samba share on Ubuntu 24.04.

        Args:
            share: The SambaShare instance to modify.
            description: The new description for the share (optional).
            default_permission: The new default permission for the share (optional).
            is_public: Whether this share is accessible to all users (optional).
            allowed_users: Users allowed to access this share (optional).
            allowed_groups: Groups allowed to access this share (optional).

        Returns:
            The updated SambaShare instance.

        Raises:
            DirectoryModificationError: If the share modification fails.
        """
        logger.info("Modifying Samba share %s at %s on %s", share.name, share.path, self.server_connection.host)

        try:
            # Update share attributes
            if description is not None:
                share.description = description

            if default_permission is not None:
                share.default_permission = default_permission

            if is_public is not None:
                share.is_public = is_public

            # Update allowed users if provided
            if allowed_users is not None:
                share.allowed_users.set(allowed_users)

            # Update allowed groups if provided
            if allowed_groups is not None:
                share.allowed_groups.set(allowed_groups)

            # Save changes to database
            share.save()

            # Update share in smb.conf
            self._update_smb_conf_for_share(
                share.path,
                share.name,
                share.description,
                share.default_permission,
                share.is_public,
                list(share.allowed_users.all()),
                list(share.allowed_groups.all()),
            )

            # Restart Samba to apply changes, but don't fail if it doesn't work
            restart_success = self.samba_service.restart_samba_services()
            if not restart_success:
                logger.warning(
                    "Failed to restart Samba services after modifying share %s. "
                    "The changes may not be immediately available.",
                    share.name,
                )

            logger.info(
                "Successfully modified Samba share %s at %s on %s", share.name, share.path, self.server_connection.host
            )
            return share

        except Exception as e:
            logger.exception(
                "Failed to modify Samba share %s at %s on %s: %s",
                share.name,
                share.path,
                self.server_connection.host,
                str(e),
            )
            raise DirectoryModificationError(f"Failed to modify share {share.name} at {share.path}: {str(e)}") from e

    def get_shares(self) -> list[SambaShare]:
        """
        Get all Samba shares on Ubuntu 24.04.

        Returns:
            A list of SambaShare instances.
        """
        logger.info("Getting Samba shares on %s", self.server_connection.host)

        # Get shares from database
        return list(SambaShare.objects.filter(server_connection=self.server_connection))

    def get_directory_details(self, share: SambaShare) -> dict:
        """
        Get details of a Samba share on Ubuntu 24.04.

        Args:
            share: The SambaShare instance to get details for.

        Returns:
            A dictionary containing details of the share.

        Raises:
            DirectoryModificationError: If getting the share details fails.
        """
        logger.info(
            "Getting details for Samba share %s at %s on %s", share.name, share.path, self.server_connection.host
        )

        try:
            # Get directory size
            size_output = self.samba_service.execute_command(f"du -sh {share.path} | cut -f1")
            size = size_output.strip()

            # Get directory permissions
            perms_output = self.samba_service.execute_command(f"ls -ld {share.path} | awk '{{print $1}}'")
            permissions = perms_output.strip()

            # Get directory owner
            owner_output = self.samba_service.execute_command(f"ls -ld {share.path} | awk '{{print $3}}'")
            owner = owner_output.strip()

            # Get directory group
            group_output = self.samba_service.execute_command(f"ls -ld {share.path} | awk '{{print $4}}'")
            group = group_output.strip()

            # Get file count
            file_count_output = self.samba_service.execute_command(f"find {share.path} -type f | wc -l")
            file_count = int(file_count_output.strip())

            # Get directory count
            dir_count_output = self.samba_service.execute_command(f"find {share.path} -type d | wc -l")
            dir_count = int(dir_count_output.strip()) - 1  # Subtract 1 to exclude the share directory itself

            return {
                "size": size,
                "permissions": permissions,
                "owner": owner,
                "group": group,
                "file_count": file_count,
                "directory_count": dir_count,
                "path": share.path,
                "name": share.name,
                "description": share.description,
                "default_permission": share.default_permission,
                "is_public": share.is_public,
                "allowed_users": [user.username for user in share.allowed_users.all()],
                "allowed_groups": [group.name for group in share.allowed_groups.all()],
            }

        except Exception as e:
            logger.exception(
                "Failed to get details for Samba share %s at %s on %s: %s",
                share.name,
                share.path,
                self.server_connection.host,
                str(e),
            )
            error_msg = f"Failed to get details for share {share.name} at {share.path}: {str(e)}"
            raise DirectoryModificationError(error_msg) from e

    def _update_smb_conf_for_share(
        self,
        path: str,
        name: str,
        description: Optional[str] = None,
        default_permission: str = SambaShare.READ_ONLY,
        is_public: bool = False,
        allowed_users: Optional[list[SambaUser]] = None,
        allowed_groups: Optional[list[SambaGroup]] = None,
    ) -> None:
        """
        Update the smb.conf file for a share.

        Args:
            path: The absolute path of the directory on the server.
            name: The share name for this directory.
            description: A description of the share (optional).
            default_permission: The default permission for this share.
            is_public: Whether this share is accessible to all users.
            allowed_users: Users allowed to access this share (optional).
            allowed_groups: Groups allowed to access this share (optional).
        """
        # Remove existing share if it exists
        self._remove_share_from_smb_conf(name)

        # Create share configuration
        share_config = f"\n[{name}]\n"
        share_config += f"   path = {path}\n"

        if description:
            share_config += f"   comment = {description}\n"

        # Set read/write permissions
        if default_permission == SambaShare.READ_ONLY:
            share_config += "   read only = yes\n"
            share_config += "   writable = no\n"
        elif default_permission == SambaShare.READ_WRITE:
            share_config += "   read only = no\n"
            share_config += "   writable = yes\n"
        elif default_permission == SambaShare.FULL_ACCESS:
            share_config += "   read only = no\n"
            share_config += "   writable = yes\n"
            share_config += "   admin users = @adm\n"

        # Set access control
        if is_public:
            share_config += "   guest ok = yes\n"
            share_config += "   public = yes\n"
        else:
            share_config += "   guest ok = no\n"
            share_config += "   public = no\n"

            # Set valid users
            valid_users = []

            if allowed_users:
                valid_users.extend([user.username for user in allowed_users])

            if allowed_groups:
                valid_users.extend([f"@{group.name}" for group in allowed_groups])

            if valid_users:
                share_config += f"   valid users = {' '.join(valid_users)}\n"

        # Add share configuration to smb.conf
        self.samba_service.execute_command(f"echo '{share_config}' | sudo tee -a /etc/samba/smb.conf > /dev/null")

    def _remove_share_from_smb_conf(self, share_name: str) -> None:
        """
        Remove a share from the smb.conf file.

        Args:
            share_name: The name of the share to remove.
        """
        # Create a temporary file without the share
        self.samba_service.execute_command(
            f"sudo sed -i '/\\[{share_name}\\]/,/^\\[/{{/^\\[{share_name}\\]/d; /^\\[/!d}}' /etc/samba/smb.conf"
        )
