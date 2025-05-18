# Samba Service Module

This module provides a service for managing Samba servers. It includes functionality for:

1. Connecting to a server via SSH (with password or key authentication)
2. Checking for the presence of Samba software (smbd and smbpasswd)
3. Creating groups
4. Creating users
5. Adding users to groups
6. Creating shares with specific permissions
7. Validating Samba configuration
8. Restarting Samba services

## Development Guidelines

Before finishing your work and submitting changes, always run the following commands:

```bash
# Format code with black
make black

# Run ruff linter to check and fix code
make ruff

# Run tests to ensure everything works
pytest test
```

These commands ensure that your code follows the project's style guidelines and passes all tests.

## Usage

### Basic Usage

```python
from samba_manager.models import ServerConnection
from samba_manager.services import get_samba_service

# Get a server connection from the database
server_connection = ServerConnection.objects.get(id=1)

# Get the appropriate service for the server
samba_service = get_samba_service(server_connection)

# Use the service as a context manager to ensure proper connection handling
with samba_service as service:
    # Create a group
    group = service.create_group("developers", "Development team")

    # Create a user
    user = service.create_user("john", "password123", "John Doe", "Developer")

    # Add the user to the group
    service.add_user_to_group(user, group)

    # Create a share with specific permissions
    share = service.create_share(
        path="/srv/samba/projects",
        name="projects",
        description="Project files",
        default_permission=SambaShare.READ_WRITE,
        is_public=False,
        allowed_users=[user],
        allowed_groups=[group]
    )

    # Validate Samba configuration
    service.validate_samba_config()

    # Restart Samba services
    service.restart_samba_services()
```

### SSH Key Authentication

```python
from samba_manager.models import ServerConnection

# Create a server connection with SSH key authentication
server_connection = ServerConnection.objects.create(
    name="Production Server",
    host="example.com",
    username="admin",
    use_ssh_key=True,
    ssh_key="-----BEGIN RSA PRIVATE KEY-----\n...\n-----END RSA PRIVATE KEY-----"
)

# Use the connection with the service
samba_service = get_samba_service(server_connection)
with samba_service as service:
    # Operations...
```

### Error Handling

```python
from samba_manager.models import ServerConnection
from samba_manager.services import (
    get_samba_service, SambaServiceException, SSHConnectionError,
    AuthenticationError, SambaSoftwareNotFoundError, SambaConfigurationError,
    UserCreationError, UserModificationError, UserDeletionError,
    GroupCreationError, GroupModificationError, GroupDeletionError,
    DirectoryCreationError, DirectoryPermissionError
)

try:
    server_connection = ServerConnection.objects.get(id=1)
    samba_service = get_samba_service(server_connection)

    with samba_service as service:
        # Operations...

except SSHConnectionError as e:
    # Handle SSH connection errors
    print(f"Failed to connect to server: {e}")

except AuthenticationError as e:
    # Handle authentication errors
    print(f"Authentication failed: {e}")

except SambaSoftwareNotFoundError as e:
    # Handle missing Samba software
    print(f"Samba software not found: {e}")

except UserCreationError as e:
    # Handle user creation errors
    print(f"Failed to create user: {e}")

except GroupCreationError as e:
    # Handle group creation errors
    print(f"Failed to create group: {e}")

except DirectoryCreationError as e:
    # Handle directory creation errors
    print(f"Failed to create directory: {e}")

except SambaServiceException as e:
    # Handle any other Samba service errors
    print(f"Samba service error: {e}")
```

## Logging

The module uses Python's standard `logging` module to log all operations. Each method logs:

1. Information about the operation being performed
2. Parameters used in the operation
3. Results of the operation
4. Any errors that occur

Example log output:
```
INFO:samba_manager.services.base:Connecting to example.com
DEBUG:samba_manager.services.base:Using password authentication for example.com:22
INFO:samba_manager.services.base:Successfully connected to example.com
INFO:samba_manager.services.base:Checking if Samba and smbclient are installed
INFO:samba_manager.services.base:Found smbd at /usr/sbin/smbd
INFO:samba_manager.services.base:Found smbclient at /usr/bin/smbclient
INFO:samba_manager.services.ubuntu:Creating Samba group 'developers'
INFO:samba_manager.services.ubuntu:Creating system group 'developers'
INFO:samba_manager.services.ubuntu:Successfully created Samba group 'developers'
```

To configure logging in your application:

```python
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Optionally set a more verbose level for the samba_manager module
logging.getLogger('samba_manager').setLevel(logging.DEBUG)
```

## Architecture

The module follows a layered architecture:

1. **Service Interfaces**: Abstract base classes in `service_classes.py` define the interfaces for different service types (UserService, GroupService, ShareService, SystemService).
2. **Specialized Services**: Concrete implementations like `UbuntuUserService`, `UbuntuGroupService`, etc. provide distribution-specific implementations for each service type.
3. **Facade Service**: `Ubuntu24SambaService` acts as a facade that delegates to the specialized service classes, providing a unified interface.
4. **Factory**: `get_samba_service` function creates the appropriate facade service based on the server distribution.
5. **Exceptions**: A hierarchy of custom exceptions for different error scenarios.

### Exception Hierarchy

```
SambaServiceException
├── ConnectionException
│   ├── SSHConnectionError
│   └── AuthenticationError
├── SambaException
│   ├── SambaSoftwareNotFoundError
│   └── SambaConfigurationError
├── UserException
│   ├── UserCreationError
│   ├── UserModificationError
│   └── UserDeletionError
├── GroupException
│   ├── GroupCreationError
│   ├── GroupModificationError
│   └── GroupDeletionError
├── DirectoryException
│   ├── DirectoryCreationError
│   └── DirectoryPermissionError
└── CommandExecutionError
```

## Adding Support for New Distributions

To add support for a new Linux distribution:

1. Create specialized service classes for the new distribution (e.g., `CentOSUserService`, `CentOSGroupService`, etc.)
2. Create a facade service class that delegates to these specialized services
3. Update the `service_map` in the `get_samba_service` function to include the new distribution

Example:

```python
# First, create the specialized service classes
class CentOSUserService(UserService):
    """CentOS specific implementation of the UserService."""

    def __init__(self, samba_service):
        self.samba_service = samba_service
        self.server_connection = samba_service.server_connection

    def create_user(self, username, password, full_name=None, description=None):
        # CentOS-specific implementation
        pass

    def delete_user(self, user):
        # CentOS-specific implementation
        pass

    def modify_user(self, user, password=None, full_name=None, description=None):
        # CentOS-specific implementation
        pass

    def get_users(self):
        # CentOS-specific implementation
        pass

# Create similar classes for GroupService, ShareService, and SystemService

# Then, create the facade service
class CentOS8SambaService:
    """Facade for CentOS 8 Samba services."""

    def __init__(self, server_connection):
        self.server_connection = server_connection
        self.ssh_client = None
        self.connected = False
        self.user_service = CentOSUserService(self)
        self.group_service = CentOSGroupService(self)
        self.share_service = CentOSShareService(self)
        self.system_service = CentOSSystemService(self)

    # Implement connection methods, command execution, etc.
    # Delegate service methods to the specialized services

# In factory.py
service_map = {
    "ubuntu24": Ubuntu24SambaService,
    "centos8": CentOS8SambaService,
    # ...
}
```
