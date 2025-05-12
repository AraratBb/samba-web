import functools
import logging

from rest_framework import status
from rest_framework.response import Response

from .services.exceptions import (
    AuthenticationError,
    CommandExecutionError,
    DirectoryCreationError,
    DirectoryDeletionError,
    DirectoryModificationError,
    GroupCreationError,
    GroupDeletionError,
    GroupModificationError,
    LogsAccessError,
    ResourceUsageError,
    SambaSoftwareNotFoundError,
    ServiceStatusError,
    SessionsInfoError,
    SSHConnectionError,
    UserCreationError,
    UserDeletionError,
    UserModificationError,
)

logger = logging.getLogger(__name__)


def samba_service_error_handler(func):
    """
    Decorator for handling errors in Samba service operations.

    This decorator catches exceptions raised by Samba service operations and returns
    appropriate HTTP responses with error messages.

    Args:
        func: The function to decorate.

    Returns:
        The decorated function.
    """

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except SSHConnectionError as e:
            logger.exception("SSH connection error: %s", str(e))
            return Response(
                {"detail": f"Failed to connect to server: {str(e)}"}, status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        except AuthenticationError as e:
            logger.exception("Authentication error: %s", str(e))
            return Response({"detail": f"Authentication failed: {str(e)}"}, status=status.HTTP_401_UNAUTHORIZED)
        except SambaSoftwareNotFoundError as e:
            logger.exception("Samba software not found: %s", str(e))
            return Response(
                {"detail": f"Samba software not found: {str(e)}"}, status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        except CommandExecutionError as e:
            logger.exception("Command execution error: %s", str(e))
            return Response(
                {"detail": f"Command execution failed: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        except UserCreationError as e:
            logger.exception("User creation error: %s", str(e))
            return Response({"detail": f"Failed to create user: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)
        except UserDeletionError as e:
            logger.exception("User deletion error: %s", str(e))
            return Response({"detail": f"Failed to delete user: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)
        except UserModificationError as e:
            logger.exception("User modification error: %s", str(e))
            return Response({"detail": f"Failed to modify user: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)
        except GroupCreationError as e:
            logger.exception("Group creation error: %s", str(e))
            return Response({"detail": f"Failed to create group: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)
        except GroupDeletionError as e:
            logger.exception("Group deletion error: %s", str(e))
            return Response({"detail": f"Failed to delete group: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)
        except GroupModificationError as e:
            logger.exception("Group modification error: %s", str(e))
            return Response({"detail": f"Failed to modify group: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)
        except DirectoryCreationError as e:
            logger.exception("Directory creation error: %s", str(e))
            return Response({"detail": f"Failed to create directory: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)
        except DirectoryDeletionError as e:
            logger.exception("Directory deletion error: %s", str(e))
            return Response({"detail": f"Failed to delete directory: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)
        except DirectoryModificationError as e:
            logger.exception("Directory modification error: %s", str(e))
            return Response({"detail": f"Failed to modify directory: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)
        except ServiceStatusError as e:
            logger.exception("Service status error: %s", str(e))
            return Response(
                {"detail": f"Failed to get service status: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        except SessionsInfoError as e:
            logger.exception("Sessions info error: %s", str(e))
            return Response(
                {"detail": f"Failed to get connected sessions: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        except ResourceUsageError as e:
            logger.exception("Resource usage error: %s", str(e))
            return Response(
                {"detail": f"Failed to get resource usage: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        except LogsAccessError as e:
            logger.exception("Logs access error: %s", str(e))
            return Response({"detail": f"Failed to get logs: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        except Exception as e:
            logger.exception("Unexpected error: %s", str(e))
            return Response({"detail": "An unexpected error occurred"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    return wrapper
