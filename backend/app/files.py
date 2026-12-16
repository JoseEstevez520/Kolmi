"""Files: what may be attached, the checks, and the helpers the routes and the pass share.

The limits live here, in one place. The web keeps the same lists in `frontend/src/lib/files.js`
(for the picker's `accept` and size); the server is the one that decides.
"""

from __future__ import annotations

import mimetypes
import uuid
import zipfile
from contextlib import contextmanager
from io import BytesIO
from pathlib import PurePosixPath
from typing import Any, Iterator

from fastapi import HTTPException
from postgrest.exceptions import APIError
from storage3.exceptions import StorageApiError

from .auth import Context

BUCKET = "files"
MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_FILES_PER_NOTE = 5
DOWNLOAD_URL_SECONDS = 60
# Videos are streamed with range requests while they play: the signed link must outlast a lesson.
VIDEO_URL_SECONDS = 60 * 60

# Extension to kind. Nothing executable: no scripts for a shell, no binaries, no installers.
KINDS: dict[str, tuple[str, ...]] = {
    "zip": ("zip",),
    "pdf": ("pdf",),
    "image": ("png", "jpg", "jpeg", "gif", "webp", "bmp", "avif"),
    "text": ("txt", "md", "markdown", "rst", "log"),
    "data": ("json", "csv", "tsv", "xml"),
    "config": (
        "yml", "yaml", "toml", "ini", "cfg", "conf", "properties", "gradle", "lock", "gitignore",
    ),
    "code": (
        "py", "js", "mjs", "ts", "jsx", "tsx", "vue", "svelte", "html", "css", "scss", "java",
        "kt", "c", "h", "cpp", "hpp", "cs", "go", "rs", "rb", "php", "swift", "sql", "r", "lua",
        "dart", "ipynb",
    ),
    "video": ("mp4", "webm"),
}
EXTENSIONS: dict[str, str] = {ext: kind for kind, exts in KINDS.items() for ext in exts}

# What a browser may call each kind, besides the generic types it falls back to.
_GENERIC = ("", "application/octet-stream")
_MIMES: dict[str, tuple[str, ...]] = {
    "zip": ("application/zip", "application/x-zip-compressed", "application/x-zip"),
    "pdf": ("application/pdf",),
    "image": ("image/",),
    "text": ("text/",),
    "data": ("text/", "application/json", "application/xml", "application/csv",
             "application/vnd.ms-excel"),
    "config": ("text/", "application/x-yaml", "application/yaml", "application/toml"),
    "code": ("text/", "application/javascript", "application/typescript", "application/json",
             "application/x-httpd-php", "application/x-ipynb+json", "application/sql"),
    "video": ("video/mp4", "video/webm"),
}
_TEXT_KINDS = ("text", "data", "config", "code")
PEEK_CHARS = 1500
PEEK_ENTRIES = 40
DOCUMENT_CHARS = 24000
ARCHIVE_READ_BYTES = 2 * 1024 * 1024
PDF_PAGES = 40


def extension(name: str) -> str:
    return PurePosixPath(name).suffix.lstrip(".").lower() or PurePosixPath(name).name.lower().lstrip(".")


def kind_of(name: str) -> str | None:
    return EXTENSIONS.get(extension(name))


def check_file(name: str, mime: str, size: int, data: bytes | None = None) -> str:
    """Refuse what may not be attached; returns the file's kind."""
    kind = kind_of(name)
    if kind is None:
        raise HTTPException(415, "That kind of file can't be attached")
    mime = (mime or "").split(";")[0].strip().lower()
    if mime not in _GENERIC and not mime.startswith(_MIMES[kind]):
        raise HTTPException(415, "That kind of file can't be attached")
    if size <= 0:
        raise HTTPException(422, "The file is empty")
    if size > MAX_FILE_BYTES:
        raise HTTPException(413, f"Files can be up to {MAX_FILE_BYTES // (1024 * 1024)} MB")
    if data is not None:
        if kind == "zip" and not data.startswith(b"PK"):
            raise HTTPException(415, "That is not a zip file")
        if kind == "pdf" and not data.startswith(b"%PDF"):
            raise HTTPException(415, "That is not a PDF")
    return kind


ROUTE_VIDEO_KINDS = ("route", "group", "topic")


def check_video_target(kind: str, note_id: int | None, route_kind: str | None = None) -> None:
    """Videos are study material on a Route node: the whole course, a group or a topic only."""
    if kind == "video" and (note_id is not None or route_kind not in ROUTE_VIDEO_KINDS):
        raise HTTPException(415, "Videos can only be attached to a course, group or topic")


def stored_mime(name: str, mime: str) -> str:
    mime = (mime or "").split(";")[0].strip().lower()
    if mime in _GENERIC:
        return mimetypes.guess_type(name)[0] or "application/octet-stream"
    return mime


def object_key(owner: str, name: str) -> str:
    """The key in the bucket: ASCII and unique, whatever the file is called."""
    ext = extension(name)
    return f"{owner}/{uuid.uuid4().hex}" + (f".{ext}" if ext.isalnum() else "")


def _pdf_text(data: bytes) -> str:
    # No OCR: an empty extraction means the model has not read the scanned pages.
    from pypdf import PdfReader

    try:
        reader = PdfReader(BytesIO(data))
        chunks = []
        remaining = DOCUMENT_CHARS
        for index, page in enumerate(reader.pages):
            if index >= PDF_PAGES or remaining <= 0:
                break
            text = (page.extract_text() or "")[:remaining]
            chunks.append(f"Page {index + 1}:\n{text}")
            remaining -= len(text)
        return "\n\n".join(chunks)[:DOCUMENT_CHARS] if any(c.split(":\n", 1)[1].strip() for c in chunks) else ""
    except Exception:
        return ""


def peek(name: str, data: bytes) -> str:
    """A bounded text extraction for the pass, including source files inside an archive."""
    kind = kind_of(name)
    if kind == "zip":
        try:
            with zipfile.ZipFile(BytesIO(data)) as archive:
                entries = [i for i in archive.infolist() if not i.is_dir()]
                more = f" (and {len(entries) - PEEK_ENTRIES} more)" if len(entries) > PEEK_ENTRIES else ""
                chunks = ["Entries: " + ", ".join(i.filename for i in entries[:PEEK_ENTRIES]) + more]
                remaining = ARCHIVE_READ_BYTES
                for entry in entries[:PEEK_ENTRIES]:
                    entry_kind = kind_of(entry.filename)
                    if entry_kind not in (*_TEXT_KINDS, "pdf") or entry.flag_bits & 1:
                        continue
                    if entry.file_size > remaining or entry.file_size > ARCHIVE_READ_BYTES:
                        continue
                    remaining -= entry.file_size
                    with archive.open(entry) as stream:
                        payload = stream.read(ARCHIVE_READ_BYTES + 1)
                    if len(payload) > ARCHIVE_READ_BYTES:
                        continue
                    text = peek(entry.filename, payload)
                    if text.strip():
                        chunks.append(f"\n--- {entry.filename} ---\n{text}")
                    if sum(map(len, chunks)) >= DOCUMENT_CHARS:
                        break
                return "\n".join(chunks)[:DOCUMENT_CHARS]
        except (zipfile.BadZipFile, OSError, RuntimeError, ValueError):
            return ""
    if kind == "pdf":
        return _pdf_text(data)
    if kind in _TEXT_KINDS:
        return data[: DOCUMENT_CHARS * 4].decode("utf-8", errors="replace")[:DOCUMENT_CHARS]
    return ""


# --- Not set up yet --------------------------------------------------------------------------

NOT_SET_UP = "Files are not set up on this server yet: the files migration hasn't been applied"


def is_missing(exc: Exception) -> bool:
    """The `files` table or its bucket does not exist: the migration is not applied."""
    if isinstance(exc, APIError):
        message = exc.message or ""
        return exc.code in ("PGRST205", "42P01") or ("files" in message and "schema cache" in message)
    if isinstance(exc, StorageApiError):
        return "not found" in str(exc).lower() or "bucket" in str(exc).lower()
    return False


@contextmanager
def files_guard() -> Iterator[None]:
    """Turn a missing table or bucket into a clear 503."""
    try:
        yield
    except (APIError, StorageApiError) as exc:
        if is_missing(exc):
            raise HTTPException(503, NOT_SET_UP) from exc
        raise


def node_files(client: Any, node_id: int) -> list[dict[str, Any]]:
    """A page's files for the read model; none (not an error) until the migration is applied."""
    try:
        return (
            client.table("files")
            .select("id, name, size, mime, created_at")
            .eq("node_id", node_id)
            .order("id")
            .execute()
            .data
        )
    except APIError as exc:
        if is_missing(exc):
            return []
        raise


# --- Who may do what -------------------------------------------------------------------------


def is_admin(ctx: Context) -> bool:
    return bool(ctx.profile and ctx.profile.get("role") == "admin")


def own_pending_note(ctx: Context, note_id: int) -> None:
    """The note is the caller's and the daily pass has not taken it. Anyone else's looks missing."""
    rows = (
        ctx.client.table("notes").select("id, user_id, status").eq("id", note_id).limit(1)
        .execute().data
    )
    if not rows or rows[0]["user_id"] != ctx.user_id:
        raise HTTPException(404, "Note not found")
    if rows[0]["status"] != "pending":
        raise HTTPException(409, "The daily pass already took this note")


def read_access(ctx: Context, file: dict[str, Any]) -> None:
    """Who may download: any member for a page's file; a note's file, its author or an admin.
    That the caller is an active member is checked before, by `invoke`."""
    if file.get("node_id") is not None or is_admin(ctx):
        return
    if file.get("user_id") != ctx.user_id:
        raise HTTPException(404, "File not found")
