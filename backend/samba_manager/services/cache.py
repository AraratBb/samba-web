import functools
import logging
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger(__name__)


class CacheEntry:
    """
    A cache entry with a value and an expiration time.
    """

    def __init__(self, value: Any, ttl_seconds: int = 300):
        """
        Initialize a cache entry.

        Args:
            value: The value to cache.
            ttl_seconds: The time-to-live in seconds (default: 300 seconds / 5 minutes).
        """
        self.value = value
        self.expiration_time = datetime.now() + timedelta(seconds=ttl_seconds)

    def is_expired(self) -> bool:
        """
        Check if the cache entry is expired.

        Returns:
            True if the cache entry is expired, False otherwise.
        """
        return datetime.now() > self.expiration_time


class Cache:
    """
    A simple in-memory cache.
    """

    def __init__(self):
        """
        Initialize the cache.
        """
        self._cache: Dict[str, CacheEntry] = {}

    def get(self, key: str) -> Optional[Any]:
        """
        Get a value from the cache.

        Args:
            key: The cache key.

        Returns:
            The cached value, or None if the key is not in the cache or the entry is expired.
        """
        if key not in self._cache:
            return None

        entry = self._cache[key]
        if entry.is_expired():
            logger.debug("Cache entry expired: %s", key)
            del self._cache[key]
            return None

        logger.debug("Cache hit: %s", key)
        return entry.value

    def set(self, key: str, value: Any, ttl_seconds: int = 300) -> None:
        """
        Set a value in the cache.

        Args:
            key: The cache key.
            value: The value to cache.
            ttl_seconds: The time-to-live in seconds (default: 300 seconds / 5 minutes).
        """
        logger.debug("Cache set: %s", key)
        self._cache[key] = CacheEntry(value, ttl_seconds)

    def delete(self, key: str) -> None:
        """
        Delete a value from the cache.

        Args:
            key: The cache key.
        """
        if key in self._cache:
            logger.debug("Cache delete: %s", key)
            del self._cache[key]

    def clear(self) -> None:
        """
        Clear the cache.
        """
        logger.debug("Cache clear")
        self._cache.clear()


# Global cache instance
cache = Cache()


def cached(ttl_seconds: int = 300, key_prefix: str = ""):
    """
    Decorator for caching function results.

    Args:
        ttl_seconds: The time-to-live in seconds (default: 300 seconds / 5 minutes).
        key_prefix: A prefix for the cache key (default: "").

    Returns:
        The decorated function.
    """

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            # Generate a cache key based on the function name, arguments, and key prefix
            key_parts = [key_prefix, func.__name__]

            # Add positional arguments to the key
            for arg in args:
                key_parts.append(str(arg))

            # Add keyword arguments to the key (sorted by key to ensure consistent order)
            for k, v in sorted(kwargs.items()):
                key_parts.append(f"{k}={v}")

            cache_key = ":".join(key_parts)

            # Try to get the result from the cache
            cached_result = cache.get(cache_key)
            if cached_result is not None:
                return cached_result

            # Call the function and cache the result
            result = func(*args, **kwargs)
            cache.set(cache_key, result, ttl_seconds)

            return result

        return wrapper

    return decorator


def invalidate_cache(key_prefix: str = "") -> None:
    """
    Invalidate cache entries with the given key prefix.

    Args:
        key_prefix: The key prefix to invalidate.
    """
    keys_to_delete = []

    # Find all keys with the given prefix
    for key in cache._cache.keys():
        if key.startswith(key_prefix):
            keys_to_delete.append(key)

    # Delete the keys
    for key in keys_to_delete:
        cache.delete(key)
