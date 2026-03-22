import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, Optional

try:
    import psycopg
except Exception:  # pragma: no cover
    psycopg = None


def _enabled() -> bool:
    return os.getenv("AUDIT_DB_ENABLED", "true").lower() in {"1", "true", "yes", "on"}


def _dsn() -> str:
    return os.getenv(
        "AUDIT_DB_DSN",
        "postgresql://cabinet:cabinet_change_me@postgres:5432/cabinet",
    )


def _connect():
    if psycopg is None or not _enabled():
        return None
    return psycopg.connect(_dsn())


def init_audit_table() -> bool:
    conn = None
    try:
        conn = _connect()
        if conn is None:
            return False
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_events (
                    id BIGSERIAL PRIMARY KEY,
                    created_at TIMESTAMPTZ NOT NULL,
                    event_type TEXT NOT NULL,
                    source TEXT,
                    actor TEXT,
                    command TEXT,
                    target TEXT,
                    action TEXT,
                    status TEXT,
                    reason TEXT,
                    detail JSONB
                )
                """
            )
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        if conn is not None:
            conn.close()


def write_audit_event(
    *,
    event_type: str,
    source: Optional[str] = None,
    actor: Optional[str] = None,
    command: Optional[str] = None,
    target: Optional[str] = None,
    action: Optional[str] = None,
    status: Optional[str] = None,
    reason: Optional[str] = None,
    detail: Optional[Dict[str, Any]] = None,
) -> bool:
    conn = None
    try:
        conn = _connect()
        if conn is None:
            return False
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO audit_events
                    (created_at, event_type, source, actor, command, target, action, status, reason, detail)
                VALUES
                    (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb)
                """,
                (
                    datetime.now(timezone.utc),
                    event_type,
                    source,
                    actor,
                    command,
                    target,
                    action,
                    status,
                    reason,
                    json.dumps(detail or {}),
                ),
            )
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        if conn is not None:
            conn.close()


def recent_audit_events(limit: int = 20):
    conn = None
    try:
        conn = _connect()
        if conn is None:
            return []
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, created_at, event_type, source, actor, command, target, action, status, reason, detail
                FROM audit_events
                ORDER BY id DESC
                LIMIT %s
                """,
                (max(1, min(limit, 200)),),
            )
            rows = cur.fetchall()
        out = []
        for row in rows:
            out.append(
                {
                    "id": row[0],
                    "created_at": row[1].isoformat() if row[1] else None,
                    "event_type": row[2],
                    "source": row[3],
                    "actor": row[4],
                    "command": row[5],
                    "target": row[6],
                    "action": row[7],
                    "status": row[8],
                    "reason": row[9],
                    "detail": row[10],
                }
            )
        return out
    except Exception:
        return []
    finally:
        if conn is not None:
            conn.close()
