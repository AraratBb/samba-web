import logging
import os

import pytest
from django.contrib.auth import get_user_model

from samba_manager.models import ServerConnection
from samba_manager.services.ubuntu_facade import Ubuntu24SambaService

User = get_user_model()

logger = logging.getLogger(__name__)


def get_test_server_connection():
    """
    Get the test server connection details from environment variables.

    Returns:
        dict: A dictionary containing the server connection details.
    """
    # Default values for local Vagrant VM
    host = os.environ.get("TEST_SAMBA_HOST", "192.168.56.101")
    username = os.environ.get("TEST_SAMBA_USERNAME", "vagrant")
    password = os.environ.get("TEST_SAMBA_PASSWORD", "vagrant")

    return {
        "name": "Test Server",
        "host": host,
        "username": username,
        "password": password,
        "use_ssh_key": False,
        "distribution": ServerConnection.UBUNTU_24_04,
    }


@pytest.fixture
def test_user():
    """
    Fixture that creates a test user for testing.

    Returns:
        User: A User instance.
    """
    user = User.objects.create_user(username="testuser", email="testuser@example.com", password="testpassword")

    yield user

    # Clean up
    user.delete()


@pytest.fixture
def server_connection(test_user):
    """
    Fixture that creates a ServerConnection instance for testing.

    Args:
        test_user: The test user fixture.

    Returns:
        ServerConnection: A ServerConnection instance.
    """
    connection_data = get_test_server_connection()

    # Create the server connection with the test user
    connection = ServerConnection.objects.create(user=test_user, **connection_data)

    yield connection

    # Clean up
    connection.delete()


@pytest.fixture
def samba_service(server_connection):
    """
    Fixture that creates a Ubuntu24SambaService instance for testing.

    Args:
        server_connection: The ServerConnection fixture.

    Returns:
        Ubuntu24SambaService: A Ubuntu24SambaService instance.
    """
    service = Ubuntu24SambaService(server_connection)

    # Connect to the server
    service.connect()

    yield service

    # Clean up any resources created during tests
    try:
        # Get all users created during tests
        users = service.get_users()
        for user in users:
            if user.username.startswith("test_"):
                service.delete_user(user)

        # Get all groups created during tests
        groups = service.get_groups()
        for group in groups:
            if group.name.startswith("test_"):
                service.delete_group(group)

        # Get all shares created during tests
        shares = service.get_shares()
        for share in shares:
            if share.name.startswith("test_"):
                service.delete_directory(share)
    except Exception as e:
        logger.warning("Error during test cleanup: %s", str(e))

    # Disconnect from the server
    service.disconnect()


@pytest.fixture
def test_prefix():
    """
    Fixture that returns a unique prefix for test resources.

    Returns:
        str: A unique prefix for test resources.
    """
    return "test_" + os.urandom(4).hex()
