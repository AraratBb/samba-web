import logging

import pytest

from samba_manager.models import SambaGroup, SambaShare

logger = logging.getLogger(__name__)


@pytest.mark.integration
@pytest.mark.slow
@pytest.mark.django_db
def test_user_operations(samba_service, test_prefix):
    """Test user operations (create, modify, delete)."""
    # Create a test user
    username = f"{test_prefix}_user"
    password = "Test@123"
    full_name = "Test User"
    description = "Test user for integration tests"

    user = samba_service.create_user(username, password, full_name, description)
    assert user is not None
    assert user.username == username
    assert user.full_name == full_name
    assert user.description == description

    # Get all users and verify the test user is in the list
    users = samba_service.get_users()
    assert any(u.username == username for u in users)

    # Modify the user
    new_full_name = "Modified Test User"
    new_description = "Modified test user description"
    modified_user = samba_service.modify_user(user, None, new_full_name, new_description)
    assert modified_user.full_name == new_full_name
    assert modified_user.description == new_description

    # Delete the user
    samba_service.delete_user(user)

    # Verify the user is deleted
    users = samba_service.get_users()
    assert not any(u.username == username for u in users)


@pytest.mark.integration
@pytest.mark.slow
@pytest.mark.django_db
def test_group_operations(samba_service, test_prefix):
    """Test group operations (create, modify, delete)."""
    # Create a test group
    group_name = f"{test_prefix}_group"
    description = "Test group for integration tests"

    group = samba_service.create_group(group_name, description)
    assert group is not None
    assert group.name == group_name
    assert group.description == description

    # Get all groups and verify the test group is in the list
    groups = samba_service.get_groups()
    assert any(g.name == group_name for g in groups)

    # Modify the group
    new_description = "Modified test group description"
    modified_group = samba_service.modify_group(group, new_description)
    assert modified_group.description == new_description

    # Create a test user to add to the group
    username = f"{test_prefix}_user_for_group"
    password = "Test@123"
    user = samba_service.create_user(username, password)

    # Add the user to the group
    samba_service.add_user_to_group(user, group)

    # Verify the user is in the group
    # Note: We need to refresh the group from the database
    group = SambaGroup.objects.get(id=group.id)
    assert user in group.members.all()

    # Remove the user from the group
    samba_service.remove_user_from_group(user, group)

    # Verify the user is not in the group
    group = SambaGroup.objects.get(id=group.id)
    assert user not in group.members.all()

    # Delete the user and group
    samba_service.delete_user(user)
    samba_service.delete_group(group)

    # Verify the group is deleted
    groups = samba_service.get_groups()
    assert not any(g.name == group_name for g in groups)


@pytest.mark.integration
@pytest.mark.slow
@pytest.mark.django_db
def test_share_operations(samba_service, test_prefix):
    """Test share operations (create, modify, delete)."""
    # Create a test share
    path = f"/tmp/{test_prefix}_share"
    name = f"{test_prefix}_share"
    description = "Test share for integration tests"
    default_permission = SambaShare.Permission.READ_WRITE
    is_public = True
    veto_files = "/*.exe/*.bat/*.mp3/"
    delete_veto_files = True

    # Create the directory on the server
    samba_service.execute_command(f"sudo mkdir -p {path}")

    # Create the share
    share = samba_service.create_share(
        path,
        name,
        description,
        default_permission,
        is_public,
        veto_files=veto_files,
        delete_veto_files=delete_veto_files,
    )
    assert share is not None
    assert share.path == path
    assert share.name == name
    assert share.description == description
    assert share.default_permission == default_permission
    assert share.is_public == is_public
    assert share.veto_files == veto_files
    assert share.delete_veto_files == delete_veto_files

    # Get all shares and verify the test share is in the list
    shares = samba_service.get_shares()
    assert any(s.name == name for s in shares)

    # Get share details
    details = samba_service.get_directory_details(share)
    assert details is not None
    assert "path" in details
    assert details["path"] == path

    # Modify the share
    new_description = "Modified test share description"
    new_default_permission = SambaShare.Permission.READ_ONLY
    new_is_public = False
    new_veto_files = "/*.exe/*.bat/*.mp3/*.zip/"
    new_delete_veto_files = False

    # Create a test user and group to add to the share
    username = f"{test_prefix}_user_for_share"
    password = "Test@123"
    user = samba_service.create_user(username, password)

    group_name = f"{test_prefix}_group_for_share"
    group = samba_service.create_group(group_name)

    # Modify the share
    modified_share = samba_service.modify_directory(
        share,
        new_description,
        new_default_permission,
        new_is_public,
        [user],
        [group],
        veto_files=new_veto_files,
        delete_veto_files=new_delete_veto_files,
    )
    assert modified_share.description == new_description
    assert modified_share.default_permission == new_default_permission
    assert modified_share.is_public == new_is_public
    assert modified_share.veto_files == new_veto_files
    assert modified_share.delete_veto_files == new_delete_veto_files

    # Verify the user and group are allowed to access the share
    share = SambaShare.objects.get(id=share.id)
    assert user in share.allowed_users.all()
    assert group in share.allowed_groups.all()

    # Delete the share, user, and group
    samba_service.delete_directory(share)
    samba_service.delete_user(user)
    samba_service.delete_group(group)

    # Verify the share is deleted
    shares = samba_service.get_shares()
    assert not any(s.name == name for s in shares)

    # Clean up the directory on the server
    samba_service.execute_command(f"sudo rm -rf {path}")


@pytest.mark.integration
@pytest.mark.slow
@pytest.mark.django_db
def test_system_operations(samba_service):
    """Test system operations (service status, connected sessions, resource usage, logs)."""
    # Get service status
    status = samba_service.get_service_status()
    assert status is not None
    assert "smbd_running" in status
    assert "nmbd_running" in status
    assert "config" in status

    # Get connected sessions
    sessions = samba_service.get_connected_sessions()
    assert sessions is not None
    assert isinstance(sessions, list)

    # Get resource usage
    usage = samba_service.get_resource_usage()
    assert usage is not None
    assert "cpu" in usage
    assert "memory" in usage
    assert "disk" in usage

    # Get logs
    logs = samba_service.get_logs(10)
    assert logs is not None
    assert isinstance(logs, list)
    assert len(logs) <= 10

    # Get Samba configuration
    config = samba_service.get_samba_config()
    assert config is not None
    assert isinstance(config, str)
    assert "[global]" in config  # Most Samba configs have a [global] section


@pytest.mark.integration
@pytest.mark.slow
@pytest.mark.django_db
def test_share_file_tree(samba_service, test_prefix):
    """Test getting the file tree of a share."""
    # Create a test share
    path = f"/tmp/{test_prefix}_file_tree_share"
    name = f"{test_prefix}_file_tree_share"
    description = "Test share for file tree"
    default_permission = SambaShare.Permission.READ_WRITE
    is_public = True

    # Create the directory structure on the server
    samba_service.execute_command(f"sudo mkdir -p {path}")
    samba_service.execute_command(f"sudo mkdir -p {path}/dir1")
    samba_service.execute_command(f"sudo mkdir -p {path}/dir2")
    samba_service.execute_command(f"sudo touch {path}/file1.txt")
    samba_service.execute_command(f"sudo touch {path}/dir1/file2.txt")
    samba_service.execute_command(f"sudo touch {path}/.hidden_file")  # This should be ignored
    samba_service.execute_command(f"sudo mkdir -p {path}/.hidden_dir")  # This should be ignored

    # Create the share
    share = samba_service.create_share(path, name, description, default_permission, is_public)

    # Get the file tree
    file_tree = samba_service.get_file_tree(share)

    # Verify the file tree
    assert file_tree is not None
    assert isinstance(file_tree, str)

    # Check that the file tree contains the expected files and directories
    assert path in file_tree
    assert "dir1" in file_tree
    assert "dir2" in file_tree
    assert "file1.txt" in file_tree
    assert "file2.txt" in file_tree

    # Check that hidden files and directories are ignored
    assert ".hidden_file" not in file_tree
    assert ".hidden_dir" not in file_tree

    # Delete the share
    samba_service.delete_directory(share)

    # Clean up the directory on the server
    samba_service.execute_command(f"sudo rm -rf {path}")
