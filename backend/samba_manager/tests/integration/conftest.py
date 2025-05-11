"""
Pytest configuration for integration tests with Vagrant.

This module provides fixtures for setting up and tearing down the Vagrant environment
for integration testing of the Ubuntu24SambaService class.
"""

import logging
import subprocess
import time
from pathlib import Path

import pytest
from django.conf import settings
from django.contrib.auth.models import User

from samba_manager.models import ServerConnection

logger = logging.getLogger(__name__)

# Constants for Vagrant VM
VAGRANT_DIR = Path(settings.BASE_DIR).parent / "infra" / "samba"
# VM_IP = "127.0.0.1"
# VM_SSH_PORT = 2222
VM_IP = "192.168.56.101"
VM_SSH_PORT = 22
VM_USERNAME = "vagrant"
VM_PASSWORD = "vagrant"


@pytest.fixture(scope="session")
def vagrant_up():
    """
    Start the Vagrant VM for integration testing.

    This fixture is session-scoped, so the VM will be started once
    for the entire test session.
    """
    logger.info("Starting Vagrant VM for integration tests")

    # Check if VM is already running
    result = subprocess.run(
        ["vagrant", "status"],
        cwd=VAGRANT_DIR,
        capture_output=True,
        text=True,
    )

    if "running" not in result.stdout:
        # Start the VM
        logger.info("Vagrant VM not running, starting it now")
        subprocess.run(
            ["vagrant", "up"],
            cwd=VAGRANT_DIR,
            check=True,
        )

        # Wait for VM to be fully booted and services to start
        logger.info("Waiting for Vagrant VM to fully boot")
        time.sleep(10)
    else:
        logger.info("Vagrant VM is already running")

    # Yield control back to the tests
    yield

    # Don't destroy the VM after tests to save time for future test runs
    # If you want to destroy it, uncomment the following lines:
    # logger.info("Destroying Vagrant VM")
    # subprocess.run(
    #     ["vagrant", "destroy", "-f"],
    #     cwd=VAGRANT_DIR,
    #     check=True,
    # )


@pytest.fixture
def server_connection(vagrant_up):
    """
    Create a ServerConnection instance for the Vagrant VM.

    This fixture depends on the vagrant_up fixture to ensure the VM is running.
    """
    logger.info("Creating ServerConnection for Vagrant VM")

    user = User.objects.create(username="test_user")

    # Create a ServerConnection instance for testing
    connection = ServerConnection.objects.create(
        user=user,
        name="Vagrant Test VM",
        host=f"{VM_IP}:{VM_SSH_PORT}",
        username=VM_USERNAME,
        password=VM_PASSWORD,
        use_ssh_key=False,
    )

    yield connection

    # Clean up the connection after the test
    connection.delete()
