"""
Factory for creating SambaService instances based on server type.
"""

import logging
from typing import Optional

from ..models import ServerConnection
from .base import SambaService
from .exceptions import SambaServiceException
from .ubuntu_facade import Ubuntu24SambaService

logger = logging.getLogger(__name__)


class UnsupportedDistributionError(SambaServiceException):
    """Exception raised when the server distribution is not supported."""

    pass


def get_samba_service(server_connection: ServerConnection, distribution: Optional[str] = None) -> SambaService:
    """
    Factory function to get the appropriate SambaService implementation.

    Args:
        server_connection: The ServerConnection model instance.
        distribution: Optional distribution name. If not provided, it will be
                     detected from the server.

    Returns:
        An instance of the appropriate SambaService implementation.

    Raises:
        UnsupportedDistributionError: If the server distribution is not supported.
    """
    if distribution is None:
        # If distribution is not provided, try to detect it
        # For now, we'll default to Ubuntu 24.04
        distribution = "ubuntu24"

    logger.info("Creating SambaService for distribution: %s", distribution)

    # Map distribution names to service classes
    service_map = {
        "ubuntu24": Ubuntu24SambaService,
        "ubuntu-24.04": Ubuntu24SambaService,
        "ubuntu24.04": Ubuntu24SambaService,
    }

    service_class = service_map.get(distribution.lower())

    if service_class is None:
        logger.error("Unsupported distribution: %s", distribution)
        raise UnsupportedDistributionError(f"Unsupported distribution: {distribution}")

    logger.info("Using %s for %s", service_class.__name__, distribution)
    return service_class(server_connection)
