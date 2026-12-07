from datetime import datetime, timedelta, timezone

from services.api.app.db.database import Database
from services.api.app.storage.local import StorageBackend


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def expires_at_iso(ttl_minutes: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(minutes=ttl_minutes)).isoformat()


async def delete_paper_and_file(
    db: Database, storage: StorageBackend, paper_id: str, object_key: str
) -> None:
    storage.delete(object_key)
    await db.execute("DELETE FROM papers WHERE id = ?", (paper_id,))


async def reap_expired_papers(db: Database, storage: StorageBackend) -> int:
    now_iso = utc_now_iso()
    expired = await db.fetch_all(
        "SELECT id, object_key FROM papers WHERE expires_at < ?", (now_iso,)
    )
    for row in expired:
        await delete_paper_and_file(db, storage, row["id"], row["object_key"])
    return len(expired)


async def ensure_storage_capacity(
    db: Database,
    storage: StorageBackend,
    incoming_bytes: int,
    max_total_mb: int,
) -> None:
    """
    First evict expired papers, then oldest idle papers if needed so active users
    aren't blocked by stale files. Raises RuntimeError if active storage still exceeds cap.
    """
    max_bytes = max_total_mb * 1024 * 1024
    await reap_expired_papers(db, storage)

    if storage.total_bytes() + incoming_bytes <= max_bytes:
        return

    # Evict oldest papers (by last_opened_at) until space is freed
    oldest = await db.fetch_all(
        "SELECT id, object_key FROM papers ORDER BY last_opened_at ASC"
    )
    for row in oldest:
        if storage.total_bytes() + incoming_bytes <= max_bytes:
            break
        await delete_paper_and_file(db, storage, row["id"], row["object_key"])

    if storage.total_bytes() + incoming_bytes > max_bytes:
        raise RuntimeError(
            "Server temporary storage is currently full. Please try again shortly."
        )
