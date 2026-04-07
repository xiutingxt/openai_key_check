"""
缓存管理器
提供API响应缓存和结果缓存功能
"""

import hashlib
import json
import pickle
import sqlite3
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Union, Tuple
from dataclasses import dataclass, asdict
from threading import Lock
import threading

try:
    from config.settings import get_settings
except ImportError:
    import sys
    from pathlib import Path
    sys.path.append(str(Path(__file__).parent.parent))
    from config.settings import get_settings


@dataclass
class CacheEntry:
    """缓存条目"""
    key: str
    value: Any
    created_at: float
    expires_at: Optional[float]
    hit_count: int = 0
    last_accessed: float = 0
    metadata: Optional[Dict[str, Any]] = None
    
    def is_expired(self) -> bool:
        """检查是否过期"""
        if self.expires_at is None:
            return False
        return time.time() > self.expires_at
    
    def access(self) -> Any:
        """访问缓存条目"""
        self.hit_count += 1
        self.last_accessed = time.time()
        return self.value


class MemoryCache:
    """内存缓存"""
    
    def __init__(self, max_size: int = 1000, default_ttl: int = 3600):
        self.max_size = max_size
        self.default_ttl = default_ttl
        self._cache: Dict[str, CacheEntry] = {}
        self._lock = Lock()
        self._stats = {
            'hits': 0,
            'misses': 0,
            'evictions': 0
        }
    
    def get(self, key: str) -> Optional[Any]:
        """获取缓存值"""
        with self._lock:
            if key not in self._cache:
                self._stats['misses'] += 1
                return None
            
            entry = self._cache[key]
            if entry.is_expired():
                del self._cache[key]
                self._stats['misses'] += 1
                return None
            
            self._stats['hits'] += 1
            return entry.access()
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None, 
            metadata: Optional[Dict[str, Any]] = None) -> None:
        """设置缓存值"""
        with self._lock:
            # 如果缓存已满，清理最旧的条目
            if len(self._cache) >= self.max_size:
                self._evict_oldest()
            
            ttl = ttl or self.default_ttl
            expires_at = time.time() + ttl if ttl > 0 else None
            
            entry = CacheEntry(
                key=key,
                value=value,
                created_at=time.time(),
                expires_at=expires_at,
                metadata=metadata
            )
            
            self._cache[key] = entry
    
    def delete(self, key: str) -> bool:
        """删除缓存条目"""
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False
    
    def clear(self) -> None:
        """清空缓存"""
        with self._lock:
            self._cache.clear()
    
    def _evict_oldest(self) -> None:
        """清理最旧的缓存条目"""
        if not self._cache:
            return
        
        # 按最后访问时间排序，删除最旧的
        oldest_key = min(
            self._cache.keys(),
            key=lambda k: self._cache[k].last_accessed or self._cache[k].created_at
        )
        del self._cache[oldest_key]
        self._stats['evictions'] += 1
    
    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        with self._lock:
            total_requests = self._stats['hits'] + self._stats['misses']
            hit_rate = self._stats['hits'] / total_requests if total_requests > 0 else 0
            
            return {
                **self._stats,
                'size': len(self._cache),
                'max_size': self.max_size,
                'hit_rate': hit_rate,
                'memory_usage': sum(
                    len(pickle.dumps(entry.value)) 
                    for entry in self._cache.values()
                )
            }
    
    def cleanup_expired(self) -> int:
        """清理过期条目"""
        with self._lock:
            expired_keys = [
                key for key, entry in self._cache.items()
                if entry.is_expired()
            ]
            
            for key in expired_keys:
                del self._cache[key]
            
            return len(expired_keys)


class DatabaseCache:
    """数据库缓存"""
    
    def __init__(self, db_path: str, default_ttl: int = 3600):
        self.db_path = db_path
        self.default_ttl = default_ttl
        self._lock = Lock()
        self._init_database()
    
    def _init_database(self):
        """初始化数据库"""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS cache_entries (
                    key TEXT PRIMARY KEY,
                    value BLOB,
                    created_at REAL,
                    expires_at REAL,
                    hit_count INTEGER DEFAULT 0,
                    last_accessed REAL,
                    metadata TEXT
                )
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_expires_at ON cache_entries(expires_at)
            ''')
            
            conn.commit()
            conn.close()
    
    def get(self, key: str) -> Optional[Any]:
        """获取缓存值"""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT value, expires_at, hit_count, last_accessed
                FROM cache_entries WHERE key = ?
            ''', (key,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row is None:
                return None
            
            value_blob, expires_at, hit_count, last_accessed = row
            
            # 检查是否过期
            if expires_at is not None and time.time() > expires_at:
                self.delete(key)
                return None
            
            # 更新访问统计
            self._update_access_stats(key, hit_count + 1)
            
            try:
                return pickle.loads(value_blob)
            except (pickle.PickleError, EOFError):
                self.delete(key)
                return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None,
            metadata: Optional[Dict[str, Any]] = None) -> None:
        """设置缓存值"""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            ttl = ttl or self.default_ttl
            expires_at = time.time() + ttl if ttl > 0 else None
            
            try:
                value_blob = pickle.dumps(value)
                metadata_json = json.dumps(metadata) if metadata else None
                
                cursor.execute('''
                    INSERT OR REPLACE INTO cache_entries
                    (key, value, created_at, expires_at, hit_count, last_accessed, metadata)
                    VALUES (?, ?, ?, ?, 0, ?, ?)
                ''', (key, value_blob, time.time(), expires_at, time.time(), metadata_json))
                
                conn.commit()
            except (pickle.PickleError, sqlite3.Error) as e:
                conn.rollback()
                raise e
            finally:
                conn.close()
    
    def delete(self, key: str) -> bool:
        """删除缓存条目"""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('DELETE FROM cache_entries WHERE key = ?', (key,))
            affected = cursor.rowcount
            conn.commit()
            conn.close()
            
            return affected > 0
    
    def clear(self) -> None:
        """清空缓存"""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('DELETE FROM cache_entries')
            conn.commit()
            conn.close()
    
    def _update_access_stats(self, key: str, hit_count: int):
        """更新访问统计"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE cache_entries 
            SET hit_count = ?, last_accessed = ?
            WHERE key = ?
        ''', (hit_count, time.time(), key))
        
        conn.commit()
        conn.close()
    
    def cleanup_expired(self) -> int:
        """清理过期条目"""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                DELETE FROM cache_entries 
                WHERE expires_at IS NOT NULL AND expires_at < ?
            ''', (time.time(),))
            
            affected = cursor.rowcount
            conn.commit()
            conn.close()
            
            return affected
    
    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 总条目数
            cursor.execute('SELECT COUNT(*) FROM cache_entries')
            total_entries = cursor.fetchone()[0]
            
            # 过期条目数
            cursor.execute('''
                SELECT COUNT(*) FROM cache_entries 
                WHERE expires_at IS NOT NULL AND expires_at < ?
            ''', (time.time(),))
            expired_entries = cursor.fetchone()[0]
            
            # 总命中数
            cursor.execute('SELECT SUM(hit_count) FROM cache_entries')
            total_hits = cursor.fetchone()[0] or 0
            
            # 数据库大小
            cursor.execute('SELECT page_count * page_size as size FROM pragma_page_count(), pragma_page_size()')
            db_size = cursor.fetchone()[0]
            
            conn.close()
            
            return {
                'total_entries': total_entries,
                'expired_entries': expired_entries,
                'total_hits': total_hits,
                'db_size_bytes': db_size,
                'db_path': self.db_path
            }


class CacheManager:
    """统一缓存管理器"""
    
    def __init__(self):
        self.settings = get_settings()
        self.memory_cache = MemoryCache(
            max_size=getattr(self.settings.cache, 'memory_max_size', 1000),
            default_ttl=getattr(self.settings.cache, 'default_ttl', 3600)
        )
        
        # 初始化数据库缓存
        cache_dir = Path(self.settings.output.results_dir) / "cache"
        cache_dir.mkdir(parents=True, exist_ok=True)
        
        db_path = cache_dir / "cache.db"
        self.db_cache = DatabaseCache(
            str(db_path),
            default_ttl=getattr(self.settings.cache, 'default_ttl', 3600)
        )
        
        # 启动清理线程
        self._cleanup_thread = threading.Thread(target=self._periodic_cleanup, daemon=True)
        self._cleanup_thread.start()
    
    def generate_cache_key(self, *args, **kwargs) -> str:
        """生成缓存键"""
        key_data = {
            'args': args,
            'kwargs': sorted(kwargs.items())
        }
        key_str = json.dumps(key_data, sort_keys=True, default=str)
        return hashlib.md5(key_str.encode()).hexdigest()
    
    def get(self, key: str, use_memory: bool = True, use_db: bool = True) -> Optional[Any]:
        """获取缓存值"""
        # 优先从内存缓存获取
        if use_memory:
            value = self.memory_cache.get(key)
            if value is not None:
                return value
        
        # 从数据库缓存获取
        if use_db:
            value = self.db_cache.get(key)
            if value is not None:
                # 将值存入内存缓存以便下次快速访问
                if use_memory:
                    self.memory_cache.set(key, value, ttl=300)  # 5分钟内存缓存
                return value
        
        return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None,
            use_memory: bool = True, use_db: bool = True,
            metadata: Optional[Dict[str, Any]] = None) -> None:
        """设置缓存值"""
        if use_memory:
            self.memory_cache.set(key, value, ttl, metadata)
        
        if use_db:
            self.db_cache.set(key, value, ttl, metadata)
    
    def delete(self, key: str, use_memory: bool = True, use_db: bool = True) -> bool:
        """删除缓存条目"""
        memory_deleted = False
        db_deleted = False
        
        if use_memory:
            memory_deleted = self.memory_cache.delete(key)
        
        if use_db:
            db_deleted = self.db_cache.delete(key)
        
        return memory_deleted or db_deleted
    
    def clear(self, use_memory: bool = True, use_db: bool = True) -> None:
        """清空缓存"""
        if use_memory:
            self.memory_cache.clear()
        
        if use_db:
            self.db_cache.clear()
    
    def cleanup_expired(self) -> Dict[str, int]:
        """清理过期条目"""
        memory_cleaned = self.memory_cache.cleanup_expired()
        db_cleaned = self.db_cache.cleanup_expired()
        
        return {
            'memory_entries_cleaned': memory_cleaned,
            'db_entries_cleaned': db_cleaned,
            'total_cleaned': memory_cleaned + db_cleaned
        }
    
    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        return {
            'memory_cache': self.memory_cache.get_stats(),
            'db_cache': self.db_cache.get_stats()
        }
    
    def _periodic_cleanup(self):
        """定期清理过期条目"""
        while True:
            try:
                time.sleep(300)  # 每5分钟清理一次
                self.cleanup_expired()
            except Exception as e:
                # 清理失败不应该影响主程序
                pass


# 全局缓存管理器实例
_cache_manager: Optional[CacheManager] = None


def get_cache_manager() -> CacheManager:
    """获取全局缓存管理器实例"""
    global _cache_manager
    if _cache_manager is None:
        _cache_manager = CacheManager()
    return _cache_manager


def cache_api_response(ttl: int = 3600, key_prefix: str = ""):
    """API响应缓存装饰器"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            cache_manager = get_cache_manager()
            
            # 生成缓存键
            cache_key = f"{key_prefix}{func.__name__}_{cache_manager.generate_cache_key(*args, **kwargs)}"
            
            # 尝试从缓存获取
            cached_result = cache_manager.get(cache_key)
            if cached_result is not None:
                return cached_result
            
            # 执行函数
            result = func(*args, **kwargs)
            
            # 存入缓存
            cache_manager.set(cache_key, result, ttl)
            
            return result
        
        return wrapper
    return decorator


# 便捷函数
def cache_get(key: str, default: Any = None) -> Any:
    """获取缓存值"""
    cache_manager = get_cache_manager()
    return cache_manager.get(key) or default


def cache_set(key: str, value: Any, ttl: Optional[int] = None) -> None:
    """设置缓存值"""
    cache_manager = get_cache_manager()
    cache_manager.set(key, value, ttl)


def cache_delete(key: str) -> bool:
    """删除缓存条目"""
    cache_manager = get_cache_manager()
    return cache_manager.delete(key)