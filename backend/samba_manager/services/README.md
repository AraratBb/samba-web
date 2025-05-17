# Samba Service Module

This module provides a service for managing Samba servers. It includes functionality for:

1. Connecting to a server via SSH (with password or key authentication)
2. Checking for the presence of Samba and smbclient
3. Creating groups
4. Creating users
5. Adding users to groups
6. Creating directories with specific permissions
7. Validating Samba configuration
8. Restarting Samba services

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

    # Create a directory with specific permissions
    directory = service.create_share(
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

1. **Base Service**: `SambaService` is an abstract base class that defines the interface and common functionality.
2. **Distribution-Specific Services**: Concrete implementations like `Ubuntu24SambaService` (which is now a facade that delegates to specialized service classes) provide distribution-specific implementations.
3. **Factory**: `get_samba_service` function creates the appropriate service based on the server distribution.
4. **Exceptions**: A hierarchy of custom exceptions for different error scenarios.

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

1. Create a new class that inherits from `SambaService`
2. Implement the abstract methods for the specific distribution
3. Update the `service_map` in the `get_samba_service` function to include the new distribution

Example:

```python
class CentOSSambaService(SambaService):
    """CentOS specific implementation of the Samba service."""

    def __init__(self, server_connection):
        super().__init__(server_connection)

    def create_group(self, group_name, description=None):
        # CentOS-specific implementation
        pass

    def create_user(self, username, password, full_name=None, description=None):
        # CentOS-specific implementation
        pass

    def add_user_to_group(self, user, group):
        # CentOS-specific implementation
        pass

    def create_directory(self, path, name, description=None, default_permission=None, 
                         is_public=False, allowed_users=None, allowed_groups=None):
        # CentOS-specific implementation
        pass

# In factory.py
service_map = {
    "ubuntu24": Ubuntu24SambaService,  # Facade implementation
    "centos8": CentOSSambaService,
    # ...
}
```
