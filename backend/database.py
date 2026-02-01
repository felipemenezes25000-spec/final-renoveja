"""
Supabase Database Module
Handles all database operations using Supabase REST API.
Requires SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY configured.
"""

import os
from pathlib import Path
from typing import Optional, List, Dict, Any, Union
from dotenv import load_dotenv
import httpx

# Carregar .env do diretório do backend (UTF-8 no Windows)
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env", encoding="utf-8")

SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()


class DatabaseError(Exception):
    """Raised when a database operation fails"""
    def __init__(self, message: str, status_code: Optional[int] = None, detail: Optional[str] = None):
        self.message = message
        self.status_code = status_code
        self.detail = detail
        super().__init__(message)


def _require_supabase_config():
    """Validate Supabase configuration at startup"""
    if not SUPABASE_URL or "xxxxx" in SUPABASE_URL or "localhost" in SUPABASE_URL:
        raise RuntimeError(
            "SUPABASE_URL obrigatorio. Configure em .env com a URL do seu projeto Supabase."
        )
    if not SUPABASE_KEY or "PLACEHOLDER" in SUPABASE_KEY or len(SUPABASE_KEY) < 100:
        raise RuntimeError(
            "SUPABASE_SERVICE_ROLE_KEY invalido. Obtenha a chave em Supabase Dashboard > Settings > API."
        )


_require_supabase_config()


class SupabaseDB:
    """Supabase database client - REST API"""

    def __init__(self):
        self.url = SUPABASE_URL.rstrip("/")
        self.key = SUPABASE_KEY
        self.headers = {
            "apikey": self.key,
            "Authorization": f"Bearer {self.key}",
            "Content-Type": "application/json",
            "Prefer": "return=representation",
        }
        self._base = f"{self.url}/rest/v1" if "/rest/v1" not in self.url else self.url

    def _get_url(self, table: str) -> str:
        return f"{self._base}/{table}"

    def _build_filter_params(self, filters: Optional[Dict[str, Any]]) -> str:
        """Build URL query params for filters"""
        if not filters:
            return ""
        parts = []
        for key, value in filters.items():
            if isinstance(value, dict):
                for op, val in value.items():
                    if op == "in":
                        items = ",".join(str(v) for v in val)
                        parts.append(f"{key}=in.({items})")
                    elif op == "neq":
                        parts.append(f"{key}=neq.{val}")
                    elif op == "is":
                        parts.append(f"{key}=is.{val}")
                    elif op == "gte":
                        parts.append(f"{key}=gte.{val}")
                    elif op == "lte":
                        parts.append(f"{key}=lte.{val}")
            else:
                parts.append(f"{key}=eq.{value}")
        return "&".join(parts)

    async def insert(self, table: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Insert a single record. Raises DatabaseError on failure."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                self._get_url(table),
                headers=self.headers,
                json=data,
            )
            if response.status_code in [200, 201]:
                result = response.json()
                return result[0] if isinstance(result, list) and result else data
            raise DatabaseError(
                message=f"Erro ao inserir em {table}",
                status_code=response.status_code,
                detail=response.text,
            )

    async def select(
        self,
        table: str,
        columns: str = "*",
        filters: Optional[Dict[str, Any]] = None,
        order: Optional[str] = None,
        limit: Optional[int] = None,
        single: bool = False,
    ) -> Optional[Union[List[Dict], Dict]]:
        """Select records from table."""
        url = f"{self._get_url(table)}?select={columns}"
        params = self._build_filter_params(filters)
        if params:
            url += "&" + params
        if order:
            url += f"&order={order}"
        if limit:
            url += f"&limit={limit}"

        headers = self.headers.copy()
        if single:
            headers["Accept"] = "application/vnd.pgrst.object+json"

        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers)
            if response.status_code == 200:
                return response.json()
            if response.status_code == 406 and single:
                return None
            raise DatabaseError(
                message=f"Erro ao consultar {table}",
                status_code=response.status_code,
                detail=response.text,
            )

    async def update(
        self,
        table: str,
        data: Dict[str, Any],
        filters: Dict[str, Any],
    ) -> List[Dict]:
        """Update records matching filters."""
        params = self._build_filter_params(filters)
        url = f"{self._get_url(table)}?{params}" if params else self._get_url(table)

        async with httpx.AsyncClient() as client:
            response = await client.patch(url, headers=self.headers, json=data)
            if response.status_code == 200:
                result = response.json()
                return result if isinstance(result, list) else [result]
            raise DatabaseError(
                message=f"Erro ao atualizar {table}",
                status_code=response.status_code,
                detail=response.text,
            )

    async def delete(self, table: str, filters: Dict[str, Any]) -> bool:
        """Delete records matching filters."""
        params = self._build_filter_params(filters)
        url = f"{self._get_url(table)}?{params}" if params else self._get_url(table)

        async with httpx.AsyncClient() as client:
            response = await client.delete(url, headers=self.headers)
            if response.status_code in [200, 204]:
                return True
            raise DatabaseError(
                message=f"Erro ao excluir de {table}",
                status_code=response.status_code,
                detail=response.text,
            )

    async def count(self, table: str, filters: Optional[Dict[str, Any]] = None) -> int:
        """Count records matching filters."""
        url = f"{self._get_url(table)}?select=id"
        params = self._build_filter_params(filters)
        if params:
            url += "&" + params

        headers = self.headers.copy()
        headers["Prefer"] = "count=exact"

        async with httpx.AsyncClient() as client:
            response = await client.head(url, headers=headers)
            if response.status_code in [200, 206]:
                count_header = response.headers.get("content-range", "0")
                if "/" in count_header:
                    return int(count_header.split("/")[1])
                return 0
            raise DatabaseError(
                message=f"Erro ao contar em {table}",
                status_code=response.status_code,
                detail=response.text,
            )

    async def rpc(self, function_name: str, params: Dict[str, Any] = None) -> Any:
        """Call a Supabase RPC function."""
        url = f"{self._base}/rpc/{function_name}"
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url, headers=self.headers, json=params or {}
            )
            if response.status_code == 200:
                return response.json()
            return None


# Global database instance
db = SupabaseDB()


async def find_one(table: str, filters: Dict[str, Any]) -> Optional[Dict]:
    """Find a single record."""
    result = await db.select(table, filters=filters, limit=1, single=True)
    return result


async def find_many(
    table: str,
    filters: Optional[Dict[str, Any]] = None,
    order: str = "created_at.desc",
    limit: int = 100,
) -> List[Dict]:
    """Find multiple records."""
    result = await db.select(table, filters=filters, order=order, limit=limit)
    return result if result else []


async def insert_one(table: str, data: Dict[str, Any]) -> Dict[str, Any]:
    """Insert a single record. Raises DatabaseError on failure."""
    return await db.insert(table, data)


async def update_one(
    table: str, filters: Dict[str, Any], data: Dict[str, Any]
) -> bool:
    """Update a single record."""
    result = await db.update(table, data, filters)
    return len(result) > 0


async def delete_one(table: str, filters: Dict[str, Any]) -> bool:
    """Delete a single record."""
    return await db.delete(table, filters)


async def count_docs(table: str, filters: Optional[Dict[str, Any]] = None) -> int:
    """Count documents matching filters."""
    return await db.count(table, filters)
