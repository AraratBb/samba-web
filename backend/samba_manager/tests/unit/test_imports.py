import unittest

from django.test import TestCase

from samba_manager.models import ServerConnection
from samba_manager.services.ubuntu_facade import Ubuntu24SambaService
from samba_manager.services.ubuntu_group import UbuntuGroupService
from samba_manager.services.ubuntu_share import UbuntuShareService
from samba_manager.services.ubuntu_system import UbuntuSystemService
from samba_manager.services.ubuntu_user import UbuntuUserService


class ImportTestCase(TestCase):
    """Test that all services can be imported without errors."""

    def test_imports(self):
        """Test that all services can be imported without errors."""
        # This test passes if the imports above don't raise any exceptions
        self.assertTrue(True)

    def test_service_instantiation(self):
        """Test that services can be instantiated without errors."""
        # Create a mock server connection
        server_connection = ServerConnection(
            name="Test Server",
            host="127.0.0.1:2222",
            username="vagrant",
            password="vagrant",
            use_ssh_key=False,
            distribution=ServerConnection.UBUNTU_24_04,
        )

        # Instantiate the services
        samba_service = Ubuntu24SambaService(server_connection)
        UbuntuUserService(samba_service)
        UbuntuGroupService(samba_service)
        UbuntuShareService(samba_service)
        UbuntuSystemService(samba_service)

        # If we got here without exceptions, the test passes
        self.assertTrue(True)


if __name__ == "__main__":
    unittest.main()
