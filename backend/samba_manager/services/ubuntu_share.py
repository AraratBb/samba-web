import base64
import logging
import os
import shlex
import tempfile
from pathlib import PurePosixPath
from typing import TYPE_CHECKING, Iterable, Optional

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
        default_permission: str = SambaShare.Permission.READ_ONLY,
        is_public: bool = False,
        allowed_users: Optional[list[SambaUser]] = None,
        allowed_groups: Optional[list[SambaGroup]] = None,
        write_allowed_users: Optional[list[SambaUser]] = None,
        write_allowed_groups: Optional[list[SambaGroup]] = None,
        veto_files: Optional[str] = None,
        delete_veto_files: bool = False,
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
            write_allowed_users: Users allowed to write to this share when permission is READ_WRITE (optional).
            write_allowed_groups: Groups allowed to write to this share when permission is READ_WRITE (optional).
            veto_files: File extensions to be vetoed, e.g., '/*.exe/*.bat/*.mp3/' (optional).
            delete_veto_files: Whether to delete veto files when they are created or accessed (optional).

        Returns:
            The created SambaShare instance.

        Raises:
            DirectoryCreationError: If the share creation fails.
        """
        logger.info("Creating Samba share %s at %s on %s", name, path, self.server_connection.host)

        try:
            # Check if directory exists
            try:
                self.samba_service.execute_command(f"test -d {path}", max_retries=0)
            except CommandExecutionError:
                # Create directory if it doesn't exist
                self.samba_service.execute_command(f"sudo mkdir -p {path}")

            # Set directory permissions
            self.samba_service.execute_command(
                f"sudo chmod 2777 {path}"
            )  # Set to 2777 for simplicity, adjust as needed

            # Create share in smb.conf
            self._update_smb_conf_for_share(
                path,
                name,
                description,
                default_permission,
                is_public,
                allowed_users,
                allowed_groups,
                write_allowed_users,
                write_allowed_groups,
                veto_files,
                delete_veto_files,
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
                    veto_files=veto_files,
                    delete_veto_files=delete_veto_files,
                )

                # Add allowed users and groups
                if allowed_users:
                    samba_share.allowed_users.set(allowed_users)

                if allowed_groups:
                    samba_share.allowed_groups.set(allowed_groups)

                # Add write allowed users and groups
                if write_allowed_users:
                    samba_share.write_allowed_users.set(write_allowed_users)

                if write_allowed_groups:
                    samba_share.write_allowed_groups.set(write_allowed_groups)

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
                self.samba_service.execute_command(f"test -d {share.path}", max_retries=0)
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
        write_allowed_users: Optional[list[SambaUser]] = None,
        write_allowed_groups: Optional[list[SambaGroup]] = None,
        veto_files: Optional[str] = None,
        delete_veto_files: Optional[bool] = None,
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
            write_allowed_users: Users allowed to write to this share when permission is READ_WRITE (optional).
            write_allowed_groups: Groups allowed to write to this share when permission is READ_WRITE (optional).
            veto_files: File extensions to be vetoed, e.g., '/*.exe/*.bat/*.mp3/' (optional).
            delete_veto_files: Whether to delete veto files when they are created or accessed (optional).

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

            # Update write allowed users if provided
            if write_allowed_users is not None:
                share.write_allowed_users.set(write_allowed_users)

            # Update write allowed groups if provided
            if write_allowed_groups is not None:
                share.write_allowed_groups.set(write_allowed_groups)

            # Update veto files if provided
            if veto_files is not None:
                share.veto_files = veto_files

            # Update delete veto files if provided
            if delete_veto_files is not None:
                share.delete_veto_files = delete_veto_files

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
                list(share.write_allowed_users.all()),
                list(share.write_allowed_groups.all()),
                share.veto_files,
                share.delete_veto_files,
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
        default_permission: str = SambaShare.Permission.READ_ONLY,
        is_public: bool = False,
        allowed_users: Optional[Iterable["SambaUser"]] = None,
        allowed_groups: Optional[Iterable["SambaGroup"]] = None,
        write_allowed_users: Optional[Iterable["SambaUser"]] = None,
        write_allowed_groups: Optional[Iterable["SambaGroup"]] = None,
        veto_files: Optional[str] = None,
        delete_veto_files: bool = False,
    ) -> None:
        """
        Создаёт (или обновляет) секцию [name] в /etc/samba/smb.conf на УДАЛЁННОМ
        сервере через self.execute_command(). Повторный вызов с теми же данными
        *не* меняет файл (идемпотентность).

        • Достаёт текущий smb.conf по ssh.
        • Удаляет старую секцию [name] (если была).
        • Генерирует новую секцию.
        • Загружает её на сервер во временный файл /tmp/smb.conf.<name>.new
        • Проверяет `testparm -s`. Если ок — атомарно подменяет оригинал и
          шлёт smbd сигнал reload-config.
        """

        remote_conf = PurePosixPath("/etc/samba/smb.conf")
        tmp_conf = PurePosixPath(f"/tmp/smb.conf.{name}.new")

        # ---------- 1. забираем текущий конфиг -------------------------------
        result = self.samba_service.execute_command(f"sudo cat {shlex.quote(str(remote_conf))}")
        if result.return_code != 0:
            raise RuntimeError(f"Cannot read {remote_conf}: {result.stderr}")

        original_lines = result.stdout.splitlines()

        # ---------- 2. собираем НОВУЮ секцию --------------------------------
        share_lines = [f"[{name}]", f"   path = {path}"]

        if description:
            share_lines.append(f"   comment = {description}")

        # базовый флаг RO/RW
        share_lines.append(
            "   read only = " + ("yes" if not default_permission == SambaShare.Permission.FULL_ACCESS else "no")
        )

        if default_permission == SambaShare.Permission.READ_WRITE:
            share_lines.append("   writable = no")

        vulist: list[str] = []
        if allowed_users:
            vulist.extend(u.username for u in allowed_users)
        if allowed_groups:
            vulist.extend(f"@{g.name}" for g in allowed_groups)

        if is_public:
            share_lines += ["   guest ok = yes", "   public = yes"]
        else:
            share_lines += ["   guest ok = no", "   public = no"]
            if vulist and not default_permission == SambaShare.Permission.READ_WRITE:
                share_lines.append(f"   valid users = {' '.join(vulist)}")

            if default_permission == SambaShare.Permission.READ_ONLY and vulist:
                share_lines.append(f"   read list = {' '.join(vulist)}")

            elif default_permission == SambaShare.Permission.READ_WRITE:
                # For READ_WRITE permission, use separate lists for read and write access
                # All users in allowed_users and allowed_groups have read access
                if vulist:
                    share_lines.append(f"   valid users = {' '.join(vulist)}")

                # Only users in write_allowed_users and write_allowed_groups have write access
                wulist: list[str] = []
                if write_allowed_users:
                    wulist.extend(u.username for u in write_allowed_users)
                if write_allowed_groups:
                    wulist.extend(f"@{g.name}" for g in write_allowed_groups)

                if wulist:
                    share_lines.append(f"   write list = {' '.join(wulist)}")

            elif default_permission == SambaShare.Permission.FULL_ACCESS and vulist:
                share_lines.append(f"   admin users = {' '.join(vulist)}")

        # veto files configuration
        if veto_files:
            # Format veto files as /*.ext1/*.ext2/*.ext3/
            formatted_veto_files = veto_files.strip()
            if formatted_veto_files:
                share_lines.append(f"   veto files = {formatted_veto_files}")
                share_lines.append(f"   delete veto files = {'yes' if delete_veto_files else 'no'}")

        share_config = "\n".join(share_lines) + "\n"

        # ---------- 3. выкидываем старую секцию ------------------------------
        new_conf_lines: list[str] = []
        in_old_section = False

        for line in original_lines:
            hdr = line.strip()
            if hdr.startswith("[") and hdr.endswith("]"):
                in_old_section = hdr[1:-1] == name
                if in_old_section:
                    continue  # пропустить сам заголовок старой секции
            if not in_old_section:
                new_conf_lines.append(line)

        # гарантируем пустую строку перед вставкой
        if new_conf_lines and new_conf_lines[-1].strip():
            new_conf_lines.append("")
        new_conf_lines.append(share_config)

        new_conf_text = "\n".join(new_conf_lines) + "\n"

        # ---------- 4. грузим tmp-файл на сервер -----------------------------
        b64 = base64.b64encode(new_conf_text.encode()).decode()

        # shell-безопасная загрузка через base64
        self.samba_service.execute_command(
            f"echo {shlex.quote(b64)} | base64 -d | sudo tee {shlex.quote(str(tmp_conf))} >/dev/null"
        )

        # ---------- 5. проверяем синтаксис ----------------------------------
        test = self.samba_service.execute_command(f"sudo testparm -s {shlex.quote(str(tmp_conf))}", max_retries=1)
        if test.return_code != 0:
            # оставляем tmp для диагностики
            raise RuntimeError(f"testparm failed:\n{test.stderr}")

        # ---------- 6. атомарная подмена и reload ---------------------------
        self.samba_service.execute_command(
            f"sudo install -m 0644 {shlex.quote(str(tmp_conf))} {shlex.quote(str(remote_conf))}"
        )
        self.samba_service.execute_command("sudo smbcontrol all reload-config")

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

    def get_file_tree(self, share: SambaShare) -> str:
        """
        Get the file tree of a share using the 'tree' command.

        Args:
            share: The SambaShare object.

        Returns:
            The file tree as a string.

        Raises:
            CommandExecutionError: If the command fails.
        """
        try:
            # Use the tree command to get the directory structure, ignoring hidden files
            result = self.samba_service.execute_command(f"sudo tree -I '.*' {shlex.quote(share.path)}")

            if result.return_code != 0:
                error_msg = f"Failed to get file tree for share {share.name}: {result.stderr}"
                logging.error(error_msg)
                raise CommandExecutionError(error_msg)

            return result.stdout
        except Exception as e:
            error_msg = f"Error getting file tree for share {share.name}: {str(e)}"
            logging.error(error_msg)
            raise CommandExecutionError(error_msg) from e

    def create_share_zip(self, share: SambaShare) -> str:
        """
        Create a zip archive of a share directory, ignoring hidden files.

        Args:
            share: The SambaShare object.

        Returns:
            The path to the local zip file.

        Raises:
            CommandExecutionError: If the command fails.
        """
        try:
            logger.info("Creating zip archive for share %s at %s", share.name, share.path)

            # Create a temporary directory on the remote server
            remote_temp_dir = f"/tmp/samba_share_{share.id}"
            remote_zip_path = f"{remote_temp_dir}/{share.name}.zip"

            # Create the temporary directory if it doesn't exist
            self.samba_service.execute_command(f"sudo mkdir -p {remote_temp_dir}")

            # Create the zip archive, excluding hidden files
            # -r: recursive
            # -9: maximum compression
            # -x: exclude pattern
            # '*/.*': exclude hidden files and directories
            zip_cmd = f"cd {shlex.quote(share.path)} && sudo zip -r9 {shlex.quote(remote_zip_path)} . -x '*/.*'"
            result = self.samba_service.execute_command(zip_cmd)

            if result.return_code != 0:
                error_msg = f"Failed to create zip archive for share {share.name}: {result.stderr}"
                logger.error(error_msg)
                raise CommandExecutionError(error_msg)

            # Create a local temporary file to store the zip
            local_temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=f"_{share.name}.zip")
            local_temp_file.close()
            logger.debug("Created local temporary file %s", local_temp_file.name)

            # Get the zip file content using base64 encoding to avoid binary transfer issues
            b64_cmd = f"sudo base64 {shlex.quote(remote_zip_path)}"
            b64_result = self.samba_service.execute_command(b64_cmd)

            if b64_result.return_code != 0:
                error_msg = f"Failed to encode zip archive for share {share.name}: {b64_result.stderr}"
                logger.error(error_msg)
                # Clean up
                self.samba_service.execute_command(f"sudo rm -rf {remote_temp_dir}")
                os.unlink(local_temp_file.name)
                raise CommandExecutionError(error_msg)

            # Decode the base64 content and write to the local file
            with open(local_temp_file.name, "wb") as f:
                f.write(base64.b64decode(b64_result.stdout))

            # Clean up the remote temporary directory
            self.samba_service.execute_command(f"sudo rm -rf {remote_temp_dir}")

            logger.info("Successfully created zip archive for share %s", share.name)
            return local_temp_file.name

        except Exception as e:
            error_msg = f"Error creating zip archive for share {share.name}: {str(e)}"
            logger.error(error_msg)
            raise CommandExecutionError(error_msg) from e
