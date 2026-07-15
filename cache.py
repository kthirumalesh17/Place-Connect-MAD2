import redis
import json
from functools import wraps
from config import Config

# Initialize Redis connection for caching
try:
    redis_client = redis.from_url(Config.CACHE_REDIS_URL, decode_responses=True)
    redis_client.ping()
except Exception as e:
    print(f"Warning: Redis connection failed - {e}")
    redis_client = None


def serialize_for_cache(obj):
    """Convert sqlite3.Row objects and other non-JSON types to serializable format."""
    if obj is None:
        return None
    
    if isinstance(obj, dict):
        return {k: serialize_for_cache(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [serialize_for_cache(item) for item in obj]
    elif hasattr(obj, 'keys'):  # sqlite3.Row object
        return dict(obj)
    else:
        return obj


def cache_get(key):
    """Get value from cache."""
    if not redis_client:
        return None
    try:
        value = redis_client.get(key)
        if value:
            return json.loads(value)
        return None
    except Exception as e:
        print(f"Cache get error: {e}")
        return None


def cache_set(key, value, expire=3600):
    """Set value in cache with expiry time. Automatically serializes sqlite3.Row objects."""
    if not redis_client:
        return False
    try:
        serialized_value = serialize_for_cache(value)
        redis_client.setex(key, expire, json.dumps(serialized_value))
        return True
    except Exception as e:
        print(f"Cache set error: {e}")
        return False


def cache_delete(key):
    """Delete value from cache."""
    if not redis_client:
        return False
    try:
        redis_client.delete(key)
        return True
    except Exception as e:
        print(f"Cache delete error: {e}")
        return False


def cache_clear_pattern(pattern):
    """Clear all keys matching a pattern."""
    if not redis_client:
        return False
    try:
        keys = redis_client.keys(pattern)
        if keys:
            redis_client.delete(*keys)
        return True
    except Exception as e:
        print(f"Cache clear error: {e}")
        return False


def cached(expire=3600, key_prefix=""):
    """Decorator to cache function results."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Generate cache key
            cache_key = f"{key_prefix}:{func.__name__}:{str(args)}:{str(kwargs)}"
            
            # Try to get from cache
            cached_value = cache_get(cache_key)
            if cached_value is not None:
                return cached_value
            
            # Execute function and cache result
            result = func(*args, **kwargs)
            cache_set(cache_key, result, expire)
            return result
        
        return wrapper
    return decorator


class CacheManager:
    """Manager for cache operations."""
    
    # Cache key patterns
    DRIVES_KEY = "placement_drives"
    STUDENTS_KEY = "students"
    COMPANIES_KEY = "companies"
    APPLICATIONS_KEY = "applications"
    USER_KEY = "user"
    DASHBOARD_STATS_KEY = "dashboard_stats"
    
    @staticmethod
    def invalidate_drives_cache():
        """Invalidate placement drives cache."""
        cache_clear_pattern(f"{CacheManager.DRIVES_KEY}:*")
    
    @staticmethod
    def invalidate_students_cache():
        """Invalidate students cache."""
        cache_clear_pattern(f"{CacheManager.STUDENTS_KEY}:*")
    
    @staticmethod
    def invalidate_companies_cache():
        """Invalidate companies cache."""
        cache_clear_pattern(f"{CacheManager.COMPANIES_KEY}:*")
    
    @staticmethod
    def invalidate_applications_cache():
        """Invalidate applications cache."""
        cache_clear_pattern(f"{CacheManager.APPLICATIONS_KEY}:*")
    
    @staticmethod
    def invalidate_dashboard_cache():
        """Invalidate dashboard stats cache."""
        cache_clear_pattern(f"{CacheManager.DASHBOARD_STATS_KEY}:*")
    
    @staticmethod
    def invalidate_all():
        """Invalidate all cache."""
        cache_clear_pattern("*")
