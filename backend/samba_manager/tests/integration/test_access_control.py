import logging

import pytest

from samba_manager.models import SambaGroup, SambaShare

logger = logging.getLogger(__name__)


@pytest.mark.integration
@pytest.mark.django_db
def test_share_access_permissions(samba_service, test_prefix):
    """Test that users can only access shares they have permission for."""
    # Create two test users
    user1 = samba_service.create_user(f"{test_prefix}_user1", "Password1")
    user2 = samba_service.create_user(f"{test_prefix}_user2", "Password2")

    # Create a shared folder accessible only to user1
    path = f"/tmp/{test_prefix}_restricted_share"
    samba_service.execute_command(f"sudo mkdir -p {path}")

    share = samba_service.create_share(
        path,
        f"{test_prefix}_restricted",
        default_permission=SambaShare.Permission.READ_WRITE,
        is_public=False,
        allowed_users=[user1],
    )

    # Verify that user1 is in the allowed_users list
    assert user1 in share.allowed_users.all()

    # Verify that user2 is not in the allowed_users list
    assert user2 not in share.allowed_users.all()

    # Create a test file in the share
    test_file = f"{path}/test_file.txt"
    samba_service.execute_command(f"echo 'Test content' | sudo tee {test_file}")

    # Verify the file exists
    result = samba_service.execute_command(f"test -f {test_file} && echo 'File exists'")
    assert "File exists" in result.stdout

    # Clean up
    samba_service.delete_directory(share)
    samba_service.execute_command(f"sudo rm -rf {path}")


@pytest.mark.integration
@pytest.mark.django_db
def test_group_access_permissions(samba_service, test_prefix):
    """Test that group permissions work correctly."""
    # Create a group and users
    group = samba_service.create_group(f"{test_prefix}_group")
    user_in_group = samba_service.create_user(f"{test_prefix}_group_user", "Password1")
    user_not_in_group = samba_service.create_user(f"{test_prefix}_non_group_user", "Password2")

    # Add one user to the group
    samba_service.add_user_to_group(user_in_group, group)

    # Verify that user_not_in_group is not in the group
    group = SambaGroup.objects.get(id=group.id)
    assert user_not_in_group not in group.members.all()

    # Create a shared folder accessible only to the group
    path = f"/tmp/{test_prefix}_group_share"
    samba_service.execute_command(f"sudo mkdir -p {path}")

    share = samba_service.create_share(
        path,
        f"{test_prefix}_group_share",
        default_permission=SambaShare.Permission.READ_WRITE,
        is_public=False,
        allowed_groups=[group],
    )

    # Verify that the group is in the allowed_groups list
    assert group in share.allowed_groups.all()

    # Create a test file in the share
    test_file = f"{path}/test_file.txt"
    samba_service.execute_command(f"echo 'Test content' | sudo tee {test_file}")

    # Verify the file exists
    result = samba_service.execute_command(f"test -f {test_file} && echo 'File exists'")
    assert "File exists" in result.stdout

    # Clean up
    samba_service.delete_directory(share)
    samba_service.execute_command(f"sudo rm -rf {path}")


@pytest.mark.integration
@pytest.mark.django_db
def test_permission_levels(samba_service, test_prefix):
    """Test different permission levels (read-only, read-write)."""
    # Create a test user
    user = samba_service.create_user(f"{test_prefix}_perm_user", "Password1")

    # Create a shared folder with read-only permissions
    ro_path = f"/tmp/{test_prefix}_readonly"
    samba_service.execute_command(f"sudo mkdir -p {ro_path}")

    ro_share = samba_service.create_share(
        ro_path,
        f"{test_prefix}_readonly",
        default_permission=SambaShare.Permission.READ_ONLY,
        is_public=False,
        allowed_users=[user],
    )

    # Create a shared folder with read-write permissions
    rw_path = f"/tmp/{test_prefix}_readwrite"
    samba_service.execute_command(f"sudo mkdir -p {rw_path}")

    rw_share = samba_service.create_share(
        rw_path,
        f"{test_prefix}_readwrite",
        default_permission=SambaShare.Permission.READ_WRITE,
        is_public=False,
        allowed_users=[user],
    )

    # Verify the permissions are set correctly
    assert ro_share.default_permission == SambaShare.Permission.READ_ONLY
    assert rw_share.default_permission == SambaShare.Permission.READ_WRITE

    # Create test files in both shares
    ro_file = f"{ro_path}/test_file.txt"
    rw_file = f"{rw_path}/test_file.txt"

    samba_service.execute_command(f"echo 'Read-only content' | sudo tee {ro_file}")
    samba_service.execute_command(f"echo 'Read-write content' | sudo tee {rw_file}")

    # Verify the files exist
    result = samba_service.execute_command(f"test -f {ro_file} && echo 'RO file exists'")
    assert "RO file exists" in result.stdout

    result = samba_service.execute_command(f"test -f {rw_file} && echo 'RW file exists'")
    assert "RW file exists" in result.stdout

    # Clean up
    samba_service.delete_directory(ro_share)
    samba_service.delete_directory(rw_share)
    samba_service.execute_command(f"sudo rm -rf {ro_path} {rw_path}")


@pytest.mark.integration
@pytest.mark.django_db
def test_public_vs_private_shares(samba_service, test_prefix):
    """Test public vs private shares."""
    # Create a test user
    user = samba_service.create_user(f"{test_prefix}_pub_user", "Password1")

    # Create a public shared folder
    public_path = f"/tmp/{test_prefix}_public"
    samba_service.execute_command(f"sudo mkdir -p {public_path}")

    public_share = samba_service.create_share(
        public_path, f"{test_prefix}_public", default_permission=SambaShare.Permission.READ_ONLY, is_public=True
    )

    # Create a private shared folder
    private_path = f"/tmp/{test_prefix}_private"
    samba_service.execute_command(f"sudo mkdir -p {private_path}")

    private_share = samba_service.create_share(
        private_path,
        f"{test_prefix}_private",
        default_permission=SambaShare.Permission.READ_ONLY,
        is_public=False,
        allowed_users=[user],
    )

    # Verify the public/private settings are correct
    assert public_share.is_public is True
    assert private_share.is_public is False

    # Create test files in both shares
    public_file = f"{public_path}/test_file.txt"
    private_file = f"{private_path}/test_file.txt"

    samba_service.execute_command(f"echo 'Public content' | sudo tee {public_file}")
    samba_service.execute_command(f"echo 'Private content' | sudo tee {private_file}")

    # Verify the files exist
    result = samba_service.execute_command(f"test -f {public_file} && echo 'Public file exists'")
    assert "Public file exists" in result.stdout

    result = samba_service.execute_command(f"test -f {private_file} && echo 'Private file exists'")
    assert "Private file exists" in result.stdout

    # Clean up
    samba_service.delete_directory(public_share)
    samba_service.delete_directory(private_share)
    samba_service.execute_command(f"sudo rm -rf {public_path} {private_path}")


@pytest.mark.integration
@pytest.mark.django_db
def test_modifying_share_permissions(samba_service, test_prefix):
    """Test modifying permissions on an existing share."""
    # Create test users
    user1 = samba_service.create_user(f"{test_prefix}_mod_user1", "Password1")
    user2 = samba_service.create_user(f"{test_prefix}_mod_user2", "Password2")

    # Create a test group
    group = samba_service.create_group(f"{test_prefix}_mod_group")

    # Create a shared folder initially accessible only to user1
    path = f"/tmp/{test_prefix}_mod_share"
    samba_service.execute_command(f"sudo mkdir -p {path}")

    share = samba_service.create_share(
        path,
        f"{test_prefix}_mod_share",
        default_permission=SambaShare.Permission.READ_ONLY,
        is_public=False,
        allowed_users=[user1],
    )

    # Verify initial permissions
    assert user1 in share.allowed_users.all()
    assert user2 not in share.allowed_users.all()
    assert share.default_permission == SambaShare.Permission.READ_ONLY
    assert share.is_public is False

    # Modify the share to be read-write, public, and add user2 and the group
    samba_service.modify_directory(
        share,
        default_permission=SambaShare.Permission.READ_WRITE,
        is_public=True,
        allowed_users=[user1, user2],
        allowed_groups=[group],
    )

    # Refresh the share from the database
    share = SambaShare.objects.get(id=share.id)

    # Verify modified permissions
    assert user1 in share.allowed_users.all()
    assert user2 in share.allowed_users.all()
    assert group in share.allowed_groups.all()
    assert share.default_permission == SambaShare.Permission.READ_WRITE
    assert share.is_public is True

    # Clean up
    samba_service.delete_directory(share)
    samba_service.delete_user(user1)
    samba_service.delete_user(user2)
    samba_service.delete_group(group)
    samba_service.execute_command(f"sudo rm -rf {path}")


@pytest.mark.integration
@pytest.mark.django_db
def test_overlapping_permissions(samba_service, test_prefix):
    """Test overlapping permissions (user is both directly allowed and part of an allowed group)."""
    # Create a test user
    user = samba_service.create_user(f"{test_prefix}_overlap_user", "Password1")

    # Create a test group and add the user to it
    group = samba_service.create_group(f"{test_prefix}_overlap_group")
    samba_service.add_user_to_group(user, group)

    # Create a shared folder accessible to both the user directly and via the group
    path = f"/tmp/{test_prefix}_overlap_share"
    samba_service.execute_command(f"sudo mkdir -p {path}")

    share = samba_service.create_share(
        path,
        f"{test_prefix}_overlap_share",
        default_permission=SambaShare.Permission.READ_WRITE,
        is_public=False,
        allowed_users=[user],
        allowed_groups=[group],
    )

    # Verify permissions
    assert user in share.allowed_users.all()
    assert group in share.allowed_groups.all()

    # Verify the user is in the group
    group = SambaGroup.objects.get(id=group.id)
    assert user in group.members.all()

    # Clean up
    samba_service.delete_directory(share)
    samba_service.delete_user(user)
    samba_service.delete_group(group)
    samba_service.execute_command(f"sudo rm -rf {path}")


@pytest.mark.integration
@pytest.mark.django_db
def test_permission_inheritance(samba_service, test_prefix):
    """Test permission inheritance (user is part of multiple groups with different permissions)."""
    # Create a test user
    user = samba_service.create_user(f"{test_prefix}_inherit_user", "Password1")

    # Create two test groups with different permissions
    ro_group = samba_service.create_group(f"{test_prefix}_ro_group")
    rw_group = samba_service.create_group(f"{test_prefix}_rw_group")

    # Add the user to both groups
    samba_service.add_user_to_group(user, ro_group)
    samba_service.add_user_to_group(user, rw_group)

    # Create a shared folder accessible to the read-only group
    ro_path = f"/tmp/{test_prefix}_ro_share"
    samba_service.execute_command(f"sudo mkdir -p {ro_path}")

    ro_share = samba_service.create_share(
        ro_path,
        f"{test_prefix}_ro_share",
        default_permission=SambaShare.Permission.READ_ONLY,
        is_public=False,
        allowed_groups=[ro_group],
    )

    # Create a shared folder accessible to the read-write group
    rw_path = f"/tmp/{test_prefix}_rw_share"
    samba_service.execute_command(f"sudo mkdir -p {rw_path}")

    rw_share = samba_service.create_share(
        rw_path,
        f"{test_prefix}_rw_share",
        default_permission=SambaShare.Permission.READ_WRITE,
        is_public=False,
        allowed_groups=[rw_group],
    )

    # Verify permissions
    assert ro_group in ro_share.allowed_groups.all()
    assert rw_group in rw_share.allowed_groups.all()

    # Verify the user is in both groups
    ro_group = SambaGroup.objects.get(id=ro_group.id)
    rw_group = SambaGroup.objects.get(id=rw_group.id)
    assert user in ro_group.members.all()
    assert user in rw_group.members.all()

    # Verify the shares have the correct permissions
    assert ro_share.default_permission == SambaShare.Permission.READ_ONLY
    assert rw_share.default_permission == SambaShare.Permission.READ_WRITE

    # Clean up
    samba_service.delete_directory(ro_share)
    samba_service.delete_directory(rw_share)
    samba_service.delete_user(user)
    samba_service.delete_group(ro_group)
    samba_service.delete_group(rw_group)
    samba_service.execute_command(f"sudo rm -rf {ro_path} {rw_path}")
