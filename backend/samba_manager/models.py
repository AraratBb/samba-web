from django.contrib.auth.models import User
from django.core.validators import RegexValidator
from django.db import models

# Create your models here.


class ServerConnection(models.Model):
    """
    Model for storing server connection parameters.
    Each user can have multiple server connections.
    """

    # Distribution choices
    UBUNTU_24_04 = "ubuntu24.04"

    DISTRIBUTION_CHOICES = [
        (UBUNTU_24_04, "Ubuntu 24.04"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="server_connections")
    name = models.CharField(max_length=100, help_text="Friendly name for this connection")
    host = models.CharField(
        max_length=255,
        validators=[
            RegexValidator(
                regex=r"^[a-zA-Z0-9.-]+(?::\d+)?$",
                message=(
                    "Enter a valid hostname or IP address with optional port "
                    "(e.g., 'example.com:22' or '192.168.1.1')"
                ),
            )
        ],
        help_text="Hostname or IP address with optional port (e.g., 'example.com:22' or '192.168.1.1')",
    )
    username = models.CharField(max_length=100, help_text="Username for server authentication")
    password = models.CharField(max_length=255, blank=True, null=True, help_text="Password for server authentication")
    use_ssh_key = models.BooleanField(default=False, help_text="Whether to use SSH key authentication")
    ssh_key = models.TextField(blank=True, null=True, help_text="SSH private key for authentication")
    distribution = models.CharField(
        max_length=20, choices=DISTRIBUTION_CHOICES, default=UBUNTU_24_04, help_text="Server distribution"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Server Connection"
        verbose_name_plural = "Server Connections"
        ordering = ["-updated_at"]

    def __str__(self):
        return f"{self.name} ({self.host})"


class SambaUser(models.Model):
    """
    Model for storing Samba users created on the server.
    """

    server_connection = models.ForeignKey(ServerConnection, on_delete=models.CASCADE, related_name="samba_users")
    username = models.CharField(max_length=100, help_text="Samba username")
    password = models.CharField(max_length=255, help_text="Samba user password")
    full_name = models.CharField(max_length=255, blank=True, null=True, help_text="Full name of the user")
    description = models.TextField(blank=True, null=True, help_text="Description of the user")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Samba User"
        verbose_name_plural = "Samba Users"
        ordering = ["username"]
        unique_together = [["server_connection", "username"]]

    def __str__(self):
        return f"{self.username} on {self.server_connection.name}"


class SambaGroup(models.Model):
    """
    Model for storing Samba groups created on the server.
    """

    server_connection = models.ForeignKey(ServerConnection, on_delete=models.CASCADE, related_name="samba_groups")
    name = models.CharField(max_length=100, help_text="Samba group name")
    description = models.TextField(blank=True, null=True, help_text="Description of the group")
    members = models.ManyToManyField(SambaUser, related_name="groups", blank=True, help_text="Users in this group")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Samba Group"
        verbose_name_plural = "Samba Groups"
        ordering = ["name"]
        unique_together = [["server_connection", "name"]]

    def __str__(self):
        return f"{self.name} on {self.server_connection.name}"


class SambaShare(models.Model):
    """
    Model for storing Samba shares created on the server.
    """

    # Permissions
    class Permission(models.TextChoices):
        READ_ONLY = "RO", "Read Only"
        READ_WRITE = "RW", "Read Write"
        FULL_ACCESS = "FA", "Full Access"

    server_connection = models.ForeignKey(ServerConnection, on_delete=models.CASCADE, related_name="samba_shares")
    path = models.CharField(max_length=255, help_text="Absolute path of the directory on the server")
    name = models.CharField(max_length=100, help_text="Share name for this directory")
    description = models.TextField(blank=True, null=True, help_text="Description of the share")

    default_permission = models.CharField(
        max_length=2,
        choices=Permission.choices,
        default=Permission.READ_ONLY,
        help_text="Default permission for this share",
    )

    # Access control
    is_public = models.BooleanField(default=False, help_text="Whether this share is accessible to all users")
    allowed_users = models.ManyToManyField(
        SambaUser, related_name="accessible_shares", blank=True, help_text="Users allowed to access this share"
    )
    allowed_groups = models.ManyToManyField(
        SambaGroup,
        related_name="accessible_shares",
        blank=True,
        help_text="Groups allowed to access this share",
    )
    write_allowed_users = models.ManyToManyField(
        SambaUser, related_name="writable_shares", blank=True, help_text="Users allowed to write to this share"
    )
    write_allowed_groups = models.ManyToManyField(
        SambaGroup,
        related_name="writable_shares",
        blank=True,
        help_text="Groups allowed to write to this share",
    )

    # Veto files
    veto_files = models.TextField(
        blank=True, null=True, help_text="File extensions to be vetoed, e.g., '*.exe *.bat *.mp3'"
    )
    delete_veto_files = models.BooleanField(
        default=False, help_text="Whether to delete veto files when they are created or accessed"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Samba Share"
        verbose_name_plural = "Samba Shares"
        ordering = ["path"]
        unique_together = [["server_connection", "path"]]

    def __str__(self):
        return f"{self.name} ({self.path}) on {self.server_connection.name}"
