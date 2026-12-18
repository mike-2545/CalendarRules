"""Versioned, atomic persistence for complete trusted calendar snapshots."""

from __future__ import annotations

import ctypes
import hashlib
import hmac
import json
import os
import stat
import sys
from datetime import datetime, timezone
from pathlib import Path
import tempfile
from typing import Any, Callable, Protocol

from .models import CalendarEvent, CalendarSnapshot, SnapshotStatus
from .validation import ConfigurationError, normalize_utc, validate_event


CACHE_FORMAT = "eisy-google-calendar-snapshot"
CACHE_VERSION = 3
LEGACY_CACHE_VERSION = 2
MAX_CACHE_BYTES = 16 * 1024 * 1024
OWNER_DIRECTORY_MODE = 0o700
OWNER_FILE_MODE = 0o600
GROUP_DIRECTORY_MODE = 0o770
GROUP_FILE_MODE = 0o660
FREEBSD_ACL_TYPE_NFS4 = 0x00000004
PERSISTENCE_FAILURE_CODES = frozenset(
    {
        "serialization",
        "managed_root_create",
        "managed_root_policy",
        "managed_root_race",
        "cache_directory_create",
        "cache_directory_policy",
        "cache_directory_race",
        "temporary_file",
        "write_fsync",
        "atomic_replace",
        "post_replace_validation",
        "directory_fsync",
        "restore_validation",
        "unclassified",
    }
)


class SnapshotCacheError(Exception):
    """Raised when a trusted snapshot cannot be safely stored or restored."""

    def __init__(self, message: str, *, failure_code: str = "unclassified"):
        super().__init__(message)
        self.failure_code = (
            failure_code
            if failure_code in PERSISTENCE_FAILURE_CODES
            else "unclassified"
        )


class SnapshotStorage(Protocol):
    """Dependency-injected persistence boundary used by the offline planner."""

    def load(self) -> CalendarSnapshot | None: ...

    def save(self, snapshot: CalendarSnapshot) -> None: ...


def _freebsd_acl_fd_is_trivial(descriptor: int) -> bool:
    """Use FreeBSD libc to recognize only a mode-equivalent NFSv4 ACL."""

    if not sys.platform.startswith("freebsd"):
        return True
    acl = None
    free_status = -1
    try:
        libc = ctypes.CDLL(None, use_errno=True)
        libc.acl_get_fd_np.argtypes = [ctypes.c_int, ctypes.c_int]
        libc.acl_get_fd_np.restype = ctypes.c_void_p
        libc.acl_is_trivial_np.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_int),
        ]
        libc.acl_is_trivial_np.restype = ctypes.c_int
        libc.acl_free.argtypes = [ctypes.c_void_p]
        libc.acl_free.restype = ctypes.c_int
        acl = libc.acl_get_fd_np(descriptor, FREEBSD_ACL_TYPE_NFS4)
        if not acl:
            return False
        trivial = ctypes.c_int(0)
        status = libc.acl_is_trivial_np(acl, ctypes.byref(trivial))
        result = status == 0 and trivial.value == 1
    except (AttributeError, OSError, TypeError, ValueError):
        return False
    finally:
        if acl:
            try:
                free_status = libc.acl_free(acl)
            except (AttributeError, OSError, TypeError, ValueError):
                free_status = -1
    return result and free_status == 0


def _freebsd_acl_is_trivial(path: Path) -> bool:
    """Validate the native ACL through a no-follow descriptor."""

    if not sys.platform.startswith("freebsd"):
        return True
    descriptor = None
    result = False
    try:
        before = path.lstat()
        flags = (
            os.O_RDONLY
            | getattr(os, "O_CLOEXEC", 0)
            | getattr(os, "O_NOFOLLOW", 0)
        )
        if stat.S_ISDIR(before.st_mode):
            flags |= getattr(os, "O_DIRECTORY", 0)
        descriptor = os.open(path, flags)
        opened = os.fstat(descriptor)
        if (before.st_dev, before.st_ino) != (opened.st_dev, opened.st_ino):
            return False
        result = _freebsd_acl_fd_is_trivial(descriptor)
    except OSError:
        return False
    finally:
        if descriptor is not None:
            try:
                os.close(descriptor)
            except OSError:
                result = False
    return result


def _utc_text(value: Any, path: str) -> str:
    try:
        normalized = normalize_utc(value, path)
    except ConfigurationError as exc:
        raise SnapshotCacheError(str(exc)) from None
    return normalized.isoformat().replace("+00:00", "Z")


def _parse_utc(value: Any, path: str):
    if not isinstance(value, str):
        raise SnapshotCacheError(f"{path} must be an RFC3339 string")
    candidate = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(candidate)
        return normalize_utc(parsed, path)
    except (ValueError, ConfigurationError):
        raise SnapshotCacheError(f"{path} must be a valid aware timestamp") from None


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")


def _event_reference(event_id: str) -> str:
    return hashlib.sha256(event_id.encode("utf-8")).hexdigest()


def _configuration_fingerprint(value: Any) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise SnapshotCacheError("snapshot configuration fingerprint is invalid")
    return value


def encode_snapshot(snapshot: CalendarSnapshot) -> bytes:
    """Encode only a complete covered snapshot; provider IDs are hashed."""

    if snapshot.status is not SnapshotStatus.VALID:
        raise SnapshotCacheError("only valid snapshots may be persisted")
    if snapshot.location_data_complete is not True:
        raise SnapshotCacheError(
            "only snapshots with complete location data may use cache version 3"
        )
    if (
        snapshot.fetched_at is None
        or snapshot.coverage_start is None
        or snapshot.coverage_end is None
    ):
        raise SnapshotCacheError("snapshot completion and coverage are required")
    configuration_fingerprint = _configuration_fingerprint(
        snapshot.configuration_fingerprint
    )

    fetched_at = _utc_text(snapshot.fetched_at, "snapshot.fetched_at")
    coverage_start = _utc_text(snapshot.coverage_start, "snapshot.coverage_start")
    coverage_end = _utc_text(snapshot.coverage_end, "snapshot.coverage_end")
    fetched_value = _parse_utc(fetched_at, "snapshot.fetched_at")
    coverage_start_value = _parse_utc(
        coverage_start, "snapshot.coverage_start"
    )
    coverage_end_value = _parse_utc(coverage_end, "snapshot.coverage_end")
    if coverage_end_value < coverage_start_value or not (
        coverage_start_value <= fetched_value <= coverage_end_value
    ):
        raise SnapshotCacheError("snapshot coverage is invalid")
    events = []
    for raw_event in snapshot.events:
        try:
            event = validate_event(raw_event)
        except ConfigurationError as exc:
            raise SnapshotCacheError(f"snapshot event is invalid: {exc}") from None
        events.append(
            {
                "ref": _event_reference(event.event_id),
                "title": event.title,
                "location": event.location,
                "start": _utc_text(event.start, "event.start"),
                "end": _utc_text(event.end, "event.end"),
                "all_day": event.all_day,
                "cancelled": event.cancelled,
            }
        )

    payload = {
        "configuration_fingerprint": configuration_fingerprint,
        "fetched_at": fetched_at,
        "coverage_start": coverage_start,
        "coverage_end": coverage_end,
        "events": events,
    }
    checksum = hashlib.sha256(_canonical(payload)).hexdigest()
    envelope = {
        "format": CACHE_FORMAT,
        "version": CACHE_VERSION,
        "checksum": checksum,
        "snapshot": payload,
    }
    return _canonical(envelope) + b"\n"


def _require_keys(value: Any, keys: set[str], path: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != keys:
        raise SnapshotCacheError(f"{path} has an invalid structure")
    return value


def decode_snapshot(data: bytes) -> CalendarSnapshot:
    """Validate and decode a versioned snapshot without trusting file content."""

    if not isinstance(data, bytes) or len(data) > MAX_CACHE_BYTES:
        raise SnapshotCacheError("snapshot cache size is invalid")
    try:
        envelope = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise SnapshotCacheError("snapshot cache is not valid JSON") from None
    envelope = _require_keys(
        envelope,
        {"format", "version", "checksum", "snapshot"},
        "snapshot cache",
    )
    version = envelope["version"]
    if (
        envelope["format"] != CACHE_FORMAT
        or type(version) is not int
        or version not in (LEGACY_CACHE_VERSION, CACHE_VERSION)
    ):
        raise SnapshotCacheError("snapshot cache format is unsupported")
    if not isinstance(envelope["checksum"], str):
        raise SnapshotCacheError("snapshot cache checksum is invalid")
    payload = _require_keys(
        envelope["snapshot"],
        {
            "configuration_fingerprint",
            "fetched_at",
            "coverage_start",
            "coverage_end",
            "events",
        },
        "snapshot",
    )
    actual_checksum = hashlib.sha256(_canonical(payload)).hexdigest()
    if not hmac.compare_digest(envelope["checksum"], actual_checksum):
        raise SnapshotCacheError("snapshot cache checksum does not match")

    fetched_at = _parse_utc(payload["fetched_at"], "snapshot.fetched_at")
    configuration_fingerprint = _configuration_fingerprint(
        payload["configuration_fingerprint"]
    )
    coverage_start = _parse_utc(
        payload["coverage_start"], "snapshot.coverage_start"
    )
    coverage_end = _parse_utc(payload["coverage_end"], "snapshot.coverage_end")
    if coverage_end < coverage_start or not (
        coverage_start <= fetched_at <= coverage_end
    ):
        raise SnapshotCacheError("snapshot coverage is invalid")
    if not isinstance(payload["events"], list):
        raise SnapshotCacheError("snapshot.events must be a list")

    events = []
    seen_refs = set()
    for raw_event in payload["events"]:
        event_keys = {"ref", "title", "start", "end", "all_day", "cancelled"}
        if version == CACHE_VERSION:
            event_keys.add("location")
        raw_event = _require_keys(
            raw_event,
            event_keys,
            "snapshot event",
        )
        reference = raw_event["ref"]
        if (
            not isinstance(reference, str)
            or len(reference) != 64
            or any(character not in "0123456789abcdef" for character in reference)
            or reference in seen_refs
        ):
            raise SnapshotCacheError("snapshot event reference is invalid")
        if not isinstance(raw_event["title"], str):
            raise SnapshotCacheError("snapshot event title is invalid")
        location = raw_event.get("location", "")
        if not isinstance(location, str):
            raise SnapshotCacheError("snapshot event location is invalid")
        if type(raw_event["all_day"]) is not bool or type(raw_event["cancelled"]) is not bool:
            raise SnapshotCacheError("snapshot event flags are invalid")
        event = CalendarEvent(
            event_id=f"cached:{reference}",
            title=raw_event["title"],
            start=_parse_utc(raw_event["start"], "event.start"),
            end=_parse_utc(raw_event["end"], "event.end"),
            all_day=raw_event["all_day"],
            cancelled=raw_event["cancelled"],
            location=location,
        )
        try:
            events.append(validate_event(event))
        except ConfigurationError as exc:
            raise SnapshotCacheError(f"snapshot event is invalid: {exc}") from None
        seen_refs.add(reference)

    return CalendarSnapshot(
        status=SnapshotStatus.VALID,
        events=tuple(events),
        fetched_at=fetched_at,
        coverage_start=coverage_start,
        coverage_end=coverage_end,
        configuration_fingerprint=configuration_fingerprint,
        location_data_complete=version == CACHE_VERSION,
    )


class FileSnapshotStorage:
    """Store one cache atomically under an explicit private permission policy."""

    def __init__(
        self,
        path: Path | str,
        *,
        group_managed_root: Path | str | None = None,
        acl_checker: Callable[[Path], bool] | None = None,
    ):
        self.path = Path(os.path.abspath(path))
        self.group_managed_root = (
            Path(os.path.abspath(group_managed_root))
            if group_managed_root is not None
            else None
        )
        self._acl_checker = acl_checker or _freebsd_acl_is_trivial
        self.last_verified_save_at: datetime | None = None
        if (
            self.group_managed_root is not None
            and self.path.parent.parent != self.group_managed_root
        ):
            raise SnapshotCacheError("snapshot cache path is outside its managed root")

    def _metadata(
        self,
        path: Path,
        *,
        directory: bool,
        allowed_modes: set[int],
        authorized_gid: int | None = None,
    ):
        try:
            metadata = path.lstat()
        except OSError as exc:
            raise SnapshotCacheError("snapshot cache metadata could not be read") from exc
        expected_type = stat.S_ISDIR if directory else stat.S_ISREG
        if not expected_type(metadata.st_mode) or path.is_symlink():
            raise SnapshotCacheError("snapshot cache path type is unsafe")
        if os.name != "nt":
            if stat.S_IMODE(metadata.st_mode) not in allowed_modes:
                raise SnapshotCacheError("snapshot cache permissions are not approved")
            if hasattr(os, "geteuid") and metadata.st_uid != os.geteuid():
                raise SnapshotCacheError("snapshot cache owner is not approved")
            if authorized_gid is not None and metadata.st_gid != authorized_gid:
                raise SnapshotCacheError("snapshot cache group is not approved")
            if not self._acl_checker(path):
                raise SnapshotCacheError("snapshot cache ACL is not approved")
        return metadata

    def _create_managed_root(self):
        """Create one missing platform root under a validated plugin home."""

        root = self.group_managed_root
        if root is None:  # pragma: no cover - guarded by caller
            raise SnapshotCacheError(
                "snapshot managed root is unavailable",
                failure_code="managed_root_policy",
            )
        plugin_home = root.parent
        try:
            home_metadata = self._metadata(
                plugin_home,
                directory=True,
                allowed_modes={OWNER_DIRECTORY_MODE, GROUP_DIRECTORY_MODE},
            )
        except SnapshotCacheError as exc:
            raise SnapshotCacheError(
                "snapshot managed root parent is not approved",
                failure_code="managed_root_policy",
            ) from exc

        descriptor = None
        root_descriptor = None
        try:
            flags = (
                os.O_RDONLY
                | getattr(os, "O_CLOEXEC", 0)
                | getattr(os, "O_NOFOLLOW", 0)
                | getattr(os, "O_DIRECTORY", 0)
            )
            descriptor = os.open(plugin_home, flags)
            opened = os.fstat(descriptor)
            if (opened.st_dev, opened.st_ino) != (
                home_metadata.st_dev,
                home_metadata.st_ino,
            ):
                raise SnapshotCacheError(
                    "snapshot managed root parent identity changed",
                    failure_code="managed_root_race",
                )
            if os.name != "nt" and not _freebsd_acl_fd_is_trivial(descriptor):
                raise SnapshotCacheError(
                    "snapshot managed root parent ACL is not approved",
                    failure_code="managed_root_policy",
                )
            try:
                if os.name == "nt":
                    root.mkdir(mode=OWNER_DIRECTORY_MODE)
                else:
                    os.mkdir(root.name, mode=OWNER_DIRECTORY_MODE, dir_fd=descriptor)
            except FileExistsError as exc:
                raise SnapshotCacheError(
                    "snapshot managed root creation raced",
                    failure_code="managed_root_race",
                ) from exc
            except OSError as exc:
                raise SnapshotCacheError(
                    "snapshot managed root could not be created",
                    failure_code="managed_root_create",
                ) from exc

            created = self._metadata(
                root,
                directory=True,
                allowed_modes={OWNER_DIRECTORY_MODE},
                authorized_gid=None if os.name == "nt" else home_metadata.st_gid,
            )
            if os.name != "nt" and created.st_gid != home_metadata.st_gid:
                raise SnapshotCacheError(
                    "snapshot managed root group inheritance failed",
                    failure_code="managed_root_policy",
                )
            try:
                if os.name == "nt":
                    os.chmod(root, GROUP_DIRECTORY_MODE)
                else:
                    root_descriptor = os.open(
                        root.name,
                        os.O_RDONLY
                        | getattr(os, "O_CLOEXEC", 0)
                        | getattr(os, "O_NOFOLLOW", 0)
                        | getattr(os, "O_DIRECTORY", 0),
                        dir_fd=descriptor,
                    )
                    opened_root = os.fstat(root_descriptor)
                    if (opened_root.st_dev, opened_root.st_ino) != (
                        created.st_dev,
                        created.st_ino,
                    ):
                        raise SnapshotCacheError(
                            "snapshot managed root identity changed",
                            failure_code="managed_root_race",
                        )
                    if not _freebsd_acl_fd_is_trivial(root_descriptor):
                        raise SnapshotCacheError(
                            "snapshot managed root ACL is not approved",
                            failure_code="managed_root_policy",
                        )
                    os.fchmod(root_descriptor, GROUP_DIRECTORY_MODE)
                    opened_root = os.fstat(root_descriptor)
                    if (
                        opened_root.st_uid != os.geteuid()
                        or opened_root.st_gid != home_metadata.st_gid
                        or stat.S_IMODE(opened_root.st_mode) != GROUP_DIRECTORY_MODE
                        or not _freebsd_acl_fd_is_trivial(root_descriptor)
                    ):
                        raise SnapshotCacheError(
                            "snapshot managed root descriptor is not approved",
                            failure_code="managed_root_policy",
                        )
            except OSError as exc:
                raise SnapshotCacheError(
                    "snapshot managed root permissions could not be applied",
                    failure_code="managed_root_create",
                ) from exc
            verified = self._metadata(
                root,
                directory=True,
                allowed_modes={GROUP_DIRECTORY_MODE},
                authorized_gid=None if os.name == "nt" else home_metadata.st_gid,
            )
            if (verified.st_dev, verified.st_ino) != (
                created.st_dev,
                created.st_ino,
            ):
                raise SnapshotCacheError(
                    "snapshot managed root identity changed",
                    failure_code="managed_root_race",
                )
            parent_after = os.fstat(descriptor)
            if (parent_after.st_dev, parent_after.st_ino) != (
                home_metadata.st_dev,
                home_metadata.st_ino,
            ):
                raise SnapshotCacheError(
                    "snapshot managed root parent identity changed",
                    failure_code="managed_root_race",
                )
            return verified
        except SnapshotCacheError:
            raise
        except OSError as exc:
            raise SnapshotCacheError(
                "snapshot managed root could not be created",
                failure_code="managed_root_create",
            ) from exc
        finally:
            if root_descriptor is not None:
                try:
                    os.close(root_descriptor)
                except OSError:
                    pass
            if descriptor is not None:
                try:
                    os.close(descriptor)
                except OSError:
                    pass

    def _managed_metadata(self, *, create: bool = False):
        root = self.group_managed_root
        if root is None:
            return None, None
        try:
            root.lstat()
        except FileNotFoundError:
            if not create:
                raise SnapshotCacheError(
                    "snapshot managed root is missing",
                    failure_code="managed_root_policy",
                )
            metadata = self._create_managed_root()
        except OSError as exc:
            raise SnapshotCacheError(
                "snapshot managed root metadata could not be read",
                failure_code="managed_root_policy",
            ) from exc
        else:
            try:
                metadata = self._metadata(
                    root,
                    directory=True,
                    allowed_modes={OWNER_DIRECTORY_MODE, GROUP_DIRECTORY_MODE},
                )
            except SnapshotCacheError as exc:
                raise SnapshotCacheError(
                    "snapshot managed root is not approved",
                    failure_code="managed_root_policy",
                ) from exc
        if os.name == "nt":
            return None, metadata
        return metadata.st_gid, metadata

    def _managed_gid(self) -> int | None:
        """Return the validated managed GID without creating filesystem state."""

        authorized_gid, _metadata = self._managed_metadata(create=False)
        return authorized_gid

    def _validate_directory(self, *, create: bool = False):
        authorized_gid, root_metadata = self._managed_metadata(create=create)
        allowed_modes = {OWNER_DIRECTORY_MODE}
        if authorized_gid is not None:
            allowed_modes.add(GROUP_DIRECTORY_MODE)
        created = False
        if not self.path.parent.exists():
            if not create:
                raise SnapshotCacheError(
                    "snapshot cache directory is missing",
                    failure_code="cache_directory_policy",
                )
            try:
                self.path.parent.mkdir(mode=OWNER_DIRECTORY_MODE)
                created = True
            except FileExistsError as exc:
                raise SnapshotCacheError(
                    "snapshot cache directory creation raced",
                    failure_code="cache_directory_race",
                ) from exc
            except OSError as exc:
                raise SnapshotCacheError(
                    "snapshot cache directory could not be created",
                    failure_code="cache_directory_create",
                ) from exc
        metadata = self._metadata(
            self.path.parent,
            directory=True,
            allowed_modes={OWNER_DIRECTORY_MODE} if created else allowed_modes,
            authorized_gid=authorized_gid,
        )
        if created and authorized_gid is not None:
            target_mode = (
                GROUP_DIRECTORY_MODE
                if root_metadata is not None
                and stat.S_IMODE(root_metadata.st_mode) == GROUP_DIRECTORY_MODE
                else OWNER_DIRECTORY_MODE
            )
            try:
                if os.name == "nt":
                    os.chmod(self.path.parent, target_mode)
                else:
                    directory_descriptor = os.open(
                        self.path.parent,
                        os.O_RDONLY
                        | getattr(os, "O_CLOEXEC", 0)
                        | getattr(os, "O_NOFOLLOW", 0)
                        | getattr(os, "O_DIRECTORY", 0),
                    )
                    try:
                        opened = os.fstat(directory_descriptor)
                        if (opened.st_dev, opened.st_ino) != (
                            metadata.st_dev,
                            metadata.st_ino,
                        ):
                            raise SnapshotCacheError(
                                "snapshot cache directory identity changed",
                                failure_code="cache_directory_race",
                            )
                        if not _freebsd_acl_fd_is_trivial(directory_descriptor):
                            raise SnapshotCacheError(
                                "snapshot cache directory ACL is not approved",
                                failure_code="cache_directory_policy",
                            )
                        os.fchmod(directory_descriptor, target_mode)
                        opened = os.fstat(directory_descriptor)
                        if (
                            opened.st_uid != os.geteuid()
                            or opened.st_gid != authorized_gid
                            or stat.S_IMODE(opened.st_mode) != target_mode
                            or not _freebsd_acl_fd_is_trivial(directory_descriptor)
                        ):
                            raise SnapshotCacheError(
                                "snapshot cache directory descriptor is not approved",
                                failure_code="cache_directory_policy",
                            )
                    finally:
                        os.close(directory_descriptor)
            except OSError as exc:
                raise SnapshotCacheError(
                    "snapshot cache permissions could not be applied",
                    failure_code="cache_directory_create",
                ) from exc
            metadata = self._metadata(
                self.path.parent,
                directory=True,
                allowed_modes={target_mode},
                authorized_gid=authorized_gid,
            )
            if (metadata.st_dev, metadata.st_ino) != (
                opened.st_dev,
                opened.st_ino,
            ):
                raise SnapshotCacheError(
                    "snapshot cache directory identity changed",
                    failure_code="cache_directory_race",
                )
        return authorized_gid, metadata

    def _file_metadata(self, *, authorized_gid: int | None):
        modes = {OWNER_FILE_MODE}
        if authorized_gid is not None:
            modes.add(GROUP_FILE_MODE)
        return self._metadata(
            self.path,
            directory=False,
            allowed_modes=modes,
            authorized_gid=authorized_gid,
        )

    def _descriptor_metadata(
        self,
        descriptor: int,
        path: Path,
        *,
        allowed_modes: set[int],
        authorized_gid: int | None,
    ):
        """Bind path validation to the already-open temporary file."""

        try:
            opened = os.fstat(descriptor)
        except OSError as exc:
            raise SnapshotCacheError("snapshot cache metadata could not be read") from exc
        if not stat.S_ISREG(opened.st_mode):
            raise SnapshotCacheError("snapshot cache path type is unsafe")
        metadata = self._metadata(
            path,
            directory=False,
            allowed_modes=allowed_modes,
            authorized_gid=authorized_gid,
        )
        if (opened.st_dev, opened.st_ino) != (metadata.st_dev, metadata.st_ino):
            raise SnapshotCacheError("snapshot cache path identity changed")
        return opened

    @staticmethod
    def _timestamp(metadata) -> datetime:
        return datetime.fromtimestamp(metadata.st_mtime, tz=timezone.utc)

    def load(self) -> CalendarSnapshot | None:
        try:
            try:
                self.path.lstat()
            except FileNotFoundError:
                return None
            authorized_gid, directory_metadata = self._validate_directory()
            metadata = self._file_metadata(authorized_gid=authorized_gid)
            if authorized_gid is not None and os.name != "nt":
                policy = (
                    stat.S_IMODE(directory_metadata.st_mode),
                    stat.S_IMODE(metadata.st_mode),
                )
                if policy not in {
                    (OWNER_DIRECTORY_MODE, OWNER_FILE_MODE),
                    (GROUP_DIRECTORY_MODE, GROUP_FILE_MODE),
                }:
                    raise SnapshotCacheError(
                        "snapshot cache permission policy is inconsistent"
                    )
            if metadata.st_size > MAX_CACHE_BYTES:
                raise SnapshotCacheError("snapshot cache is too large")
            snapshot = decode_snapshot(self.path.read_bytes())
            verified = self._file_metadata(authorized_gid=authorized_gid)
            self.last_verified_save_at = self._timestamp(verified)
            return snapshot
        except SnapshotCacheError:
            raise
        except OSError as exc:
            raise SnapshotCacheError("snapshot cache could not be read") from exc

    def save(self, snapshot: CalendarSnapshot) -> None:
        try:
            encoded = encode_snapshot(snapshot)
        except Exception as exc:
            raise SnapshotCacheError(
                "snapshot cache could not be serialized",
                failure_code="serialization",
            ) from exc
        temporary_path = None
        descriptor = None
        replaced = False
        failure_code = "cache_directory_policy"
        try:
            authorized_gid, directory_metadata = self._validate_directory(create=True)
            failure_code = "temporary_file"
            descriptor, temporary_name = tempfile.mkstemp(
                dir=self.path.parent,
                prefix=f".{self.path.name}.",
                suffix=".tmp",
            )
            temporary_path = Path(temporary_name)
            self._descriptor_metadata(
                descriptor,
                temporary_path,
                allowed_modes={OWNER_FILE_MODE},
                authorized_gid=authorized_gid,
            )
            target_mode = GROUP_FILE_MODE if (
                authorized_gid is not None
                and stat.S_IMODE(directory_metadata.st_mode) == GROUP_DIRECTORY_MODE
            ) else OWNER_FILE_MODE
            if hasattr(os, "fchmod"):
                os.fchmod(descriptor, target_mode)
            else:
                os.chmod(temporary_path, target_mode)
            failure_code = "write_fsync"
            with os.fdopen(descriptor, "wb", closefd=False) as stream:
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
            failure_code = "temporary_file"
            self._descriptor_metadata(
                descriptor,
                temporary_path,
                allowed_modes={target_mode},
                authorized_gid=authorized_gid,
            )
            os.close(descriptor)
            descriptor = None
            failure_code = "atomic_replace"
            os.replace(temporary_path, self.path)
            temporary_path = None
            replaced = True
            failure_code = "post_replace_validation"
            metadata = self._file_metadata(authorized_gid=authorized_gid)
            if os.name != "nt":
                failure_code = "directory_fsync"
                directory_descriptor = os.open(
                    self.path.parent,
                    os.O_RDONLY
                    | getattr(os, "O_DIRECTORY", 0)
                    | getattr(os, "O_NOFOLLOW", 0),
                )
                try:
                    os.fsync(directory_descriptor)
                finally:
                    os.close(directory_descriptor)
            self.last_verified_save_at = self._timestamp(metadata)
        except (OSError, SnapshotCacheError) as exc:
            if isinstance(exc, SnapshotCacheError):
                failure_code = (
                    exc.failure_code
                    if exc.failure_code != "unclassified"
                    else failure_code
                )
            message = (
                "snapshot cache post-replacement validation failed"
                if replaced
                else "snapshot cache could not be written"
            )
            raise SnapshotCacheError(message, failure_code=failure_code) from exc
        finally:
            if descriptor is not None:
                try:
                    os.close(descriptor)
                except OSError:
                    pass
            if temporary_path is not None:
                try:
                    temporary_path.unlink(missing_ok=True)
                except OSError:
                    pass
