"""
RenoveJá+ - Cache Module
Cache em memória simples com TTL
"""

import time
from typing import Any, Optional, Dict
from functools import wraps
import asyncio


class InMemoryCache:
    """
    Cache em memória com TTL (Time To Live)
    Thread-safe para uso com asyncio
    """
    
    def __init__(self, default_ttl: int = 60):
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._default_ttl = default_ttl
        self._lock = asyncio.Lock()
    
    async def get(self, key: str) -> Optional[Any]:
        """Obter valor do cache"""
        async with self._lock:
            if key not in self._cache:
                return None
            
            entry = self._cache[key]
            
            # Check if expired
            if entry['expires_at'] < time.time():
                del self._cache[key]
                return None
            
            return entry['value']
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Armazenar valor no cache"""
        async with self._lock:
            self._cache[key] = {
                'value': value,
                'expires_at': time.time() + (ttl or self._default_ttl)
            }
    
    async def delete(self, key: str) -> bool:
        """Remover valor do cache"""
        async with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False
    
    async def clear(self) -> None:
        """Limpar todo o cache"""
        async with self._lock:
            self._cache.clear()
    
    async def cleanup(self) -> int:
        """Remover entradas expiradas"""
        async with self._lock:
            now = time.time()
            expired_keys = [
                key for key, entry in self._cache.items()
                if entry['expires_at'] < now
            ]
            for key in expired_keys:
                del self._cache[key]
            return len(expired_keys)
    
    def stats(self) -> Dict[str, Any]:
        """Estatísticas do cache"""
        now = time.time()
        total = len(self._cache)
        active = sum(1 for entry in self._cache.values() if entry['expires_at'] > now)
        return {
            'total_entries': total,
            'active_entries': active,
            'expired_entries': total - active
        }


# Global cache instance
cache = InMemoryCache(default_ttl=60)


# ============== DECORATORS ==============

def cached(ttl: int = 60, key_prefix: str = ""):
    """
    Decorator para cachear resultado de funções async
    
    Uso:
        @cached(ttl=30, key_prefix="stats")
        async def get_stats():
            ...
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Build cache key from function name and arguments
            cache_key = f"{key_prefix}:{func.__name__}"
            if args:
                cache_key += f":{hash(args)}"
            if kwargs:
                cache_key += f":{hash(frozenset(kwargs.items()))}"
            
            # Try to get from cache
            cached_value = await cache.get(cache_key)
            if cached_value is not None:
                return cached_value
            
            # Execute function and cache result
            result = await func(*args, **kwargs)
            await cache.set(cache_key, result, ttl)
            return result
        
        return wrapper
    return decorator


def invalidate_cache(key_pattern: str):
    """
    Decorator para invalidar cache após execução
    
    Uso:
        @invalidate_cache("stats:*")
        async def update_something():
            ...
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            result = await func(*args, **kwargs)
            
            # Invalidate matching keys
            # For simplicity, we clear all if pattern has wildcard
            if "*" in key_pattern:
                await cache.clear()
            else:
                await cache.delete(key_pattern)
            
            return result
        
        return wrapper
    return decorator


# ============== CACHE KEYS ==============

class CacheKeys:
    """Constantes para chaves de cache"""
    ADMIN_STATS = "admin:stats"
    QUEUE_STATS = "queue:stats"
    DOCTOR_QUEUE = "doctor:queue:{doctor_id}"
    NURSING_QUEUE = "nursing:queue"
    DOCTORS_LIST = "doctors:list"
    SPECIALTIES = "specialties:list"


# ============== HELPER FUNCTIONS ==============

async def get_or_set(key: str, factory, ttl: int = 60) -> Any:
    """
    Obter do cache ou executar factory e cachear
    
    Uso:
        stats = await get_or_set("stats", lambda: calculate_stats(), ttl=30)
    """
    cached_value = await cache.get(key)
    if cached_value is not None:
        return cached_value
    
    if asyncio.iscoroutinefunction(factory):
        value = await factory()
    else:
        value = factory()
    
    await cache.set(key, value, ttl)
    return value
