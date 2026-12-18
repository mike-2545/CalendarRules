import json
import os
import stat
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
import eisy_google_calendar.snapshot_store as snapshot_store_module

from eisy_google_calendar.config_identity import configuration_fingerprint
from eisy_google_calendar.models import (
    CalendarConfig,
    CalendarEvent,
    CalendarSnapshot,
    Rule,
    SnapshotStatus,
)
from eisy_google_calendar.snapshot_store import (
    CACHE_FORMAT,
    CACHE_VERSION,
    LEGACY_CACHE_VERSION,
    FileSnapshotStorage,
    SnapshotCacheError,
    decode_snapshot,
    encode_snapshot,
)


UTC = timezone.utc
FETCHED = datetime(2025, 1, 1, 9, tzinfo=UTC)
ROOT = Path(__file__).resolve().parents[1]
PRIVATE_CONFIG = CalendarConfig(
    ("private-calendar@example.com",),
    "America/New_York",
    60,
    (Rule("private-rule", "Confidential matcher", 101),),
)
PRIVATE_FINGERPRINT = configuration_fingerprint(PRIVATE_CONFIG)


def trusted_snapshot():
    return CalendarSnapshot(
        SnapshotStatus.VALID,
        events=(
            CalendarEvent(
                "private-calendar@example.com:provider-event-id",
                "Workshop setup",
                FETCHED + timedelta(hours=1),
                FETCHED + timedelta(hours=2),
                location="Private Workshop East",
            ),
        ),
        fetched_at=FETCHED,
        coverage_start=FETCHED,
        coverage_end=FETCHED + timedelta(hours=24),
        configuration_fingerprint=PRIVATE_FINGERPRINT,
    )


def test_versioned_snapshot_round_trip_hashes_provider_identifiers():
    encoded = encode_snapshot(trusted_snapshot())
    envelope = json.loads(encoded)
    restored = decode_snapshot(encoded)

    assert envelope["format"] == CACHE_FORMAT
    assert envelope["version"] == CACHE_VERSION
    assert b"private-calendar@example.com" not in encoded
    assert b"Confidential matcher" not in encoded
    assert b"provider-event-id" not in encoded
    assert b"Workshop setup" in encoded
    assert restored.status is SnapshotStatus.VALID
    assert restored.fetched_at == FETCHED
    assert restored.coverage_start == FETCHED
    assert restored.coverage_end == FETCHED + timedelta(hours=24)
    assert restored.configuration_fingerprint == PRIVATE_FINGERPRINT
    assert restored.events[0].title == "Workshop setup"
    assert restored.events[0].location == "Private Workshop East"
    assert restored.location_data_complete is True
    assert restored.events[0].event_id.startswith("cached:")


def test_cache_contains_no_token_or_oauth_fields():
    encoded = encode_snapshot(trusted_snapshot()).lower()
    for forbidden in (b"access_token", b"refresh_token", b"client_secret", b"oauth"):
        assert forbidden not in encoded


def test_configuration_fingerprint_is_deterministic_and_non_secret():
    first = configuration_fingerprint(PRIVATE_CONFIG)
    second = configuration_fingerprint(PRIVATE_CONFIG)

    assert first == second
    assert len(first) == 64
    assert set(first) <= set("0123456789abcdef")
    assert "private-calendar" not in first
    assert "Confidential" not in first


@pytest.mark.parametrize(
    "changed",
    [
        CalendarConfig(
            ("different-calendar@example.com",),
            "America/New_York",
            60,
            PRIVATE_CONFIG.rules,
        ),
        CalendarConfig(
            PRIVATE_CONFIG.calendar_ids,
            "America/Chicago",
            60,
            PRIVATE_CONFIG.rules,
        ),
        CalendarConfig(
            PRIVATE_CONFIG.calendar_ids,
            PRIVATE_CONFIG.timezone,
            60,
            (Rule("private-rule", "Different matcher", 101),),
        ),
        CalendarConfig(
            PRIVATE_CONFIG.calendar_ids,
            PRIVATE_CONFIG.timezone,
            60,
            (
                Rule(
                    "private-rule",
                    "Confidential matcher",
                    101,
                    start_offset_minutes=-30,
                    end_offset_minutes=45,
                ),
            ),
        ),
    ],
)
def test_schedule_affecting_configuration_changes_fingerprint(changed):
    assert configuration_fingerprint(changed) != PRIVATE_FINGERPRINT


@pytest.mark.parametrize(
    "snapshot",
    [
        CalendarSnapshot(SnapshotStatus.FAILED),
        CalendarSnapshot(SnapshotStatus.VALID, fetched_at=FETCHED),
    ],
)
def test_only_complete_covered_valid_snapshots_can_be_persisted(snapshot):
    with pytest.raises(SnapshotCacheError):
        encode_snapshot(snapshot)


def test_checksum_detects_tampering():
    envelope = json.loads(encode_snapshot(trusted_snapshot()))
    envelope["snapshot"]["events"][0]["title"] = "Changed privately"
    tampered = json.dumps(envelope).encode()
    with pytest.raises(SnapshotCacheError, match="checksum"):
        decode_snapshot(tampered)


@pytest.mark.parametrize(
    "data",
    [
        b"not json",
        b"{}",
        json.dumps(
            {
                "format": CACHE_FORMAT,
                "version": CACHE_VERSION + 1,
                "checksum": "unused",
                "snapshot": {},
            }
        ).encode(),
    ],
)
def test_malformed_and_unknown_cache_formats_are_rejected(data):
    with pytest.raises(SnapshotCacheError):
        decode_snapshot(data)


@pytest.mark.parametrize("version", (True, 2.0, "2"))
def test_cache_version_must_be_a_strict_integer(version):
    envelope = json.loads(encode_snapshot(trusted_snapshot()))
    envelope["version"] = version
    with pytest.raises(SnapshotCacheError, match="unsupported"):
        decode_snapshot(snapshot_store_module._canonical(envelope) + b"\n")


def _legacy_v2(snapshot=None):
    envelope = json.loads(encode_snapshot(snapshot or trusted_snapshot()))
    envelope["version"] = LEGACY_CACHE_VERSION
    for event in envelope["snapshot"]["events"]:
        event.pop("location")
    envelope["checksum"] = snapshot_store_module.hashlib.sha256(
        snapshot_store_module._canonical(envelope["snapshot"])
    ).hexdigest()
    return snapshot_store_module._canonical(envelope) + b"\n"


def test_previous_v2_cache_decodes_only_as_location_incomplete():
    restored = decode_snapshot(_legacy_v2())

    assert restored.status is SnapshotStatus.VALID
    assert restored.location_data_complete is False
    assert restored.events[0].location == ""
    assert restored.events[0].title == "Workshop setup"


def test_v2_and_v3_event_structures_remain_strict():
    envelope = json.loads(encode_snapshot(trusted_snapshot()))
    envelope["version"] = LEGACY_CACHE_VERSION
    envelope["checksum"] = snapshot_store_module.hashlib.sha256(
        snapshot_store_module._canonical(envelope["snapshot"])
    ).hexdigest()

    with pytest.raises(SnapshotCacheError, match="invalid structure"):
        decode_snapshot(json.dumps(envelope).encode())

    legacy = json.loads(_legacy_v2())
    legacy["snapshot"]["events"][0]["unexpected"] = "private"
    legacy["checksum"] = snapshot_store_module.hashlib.sha256(
        snapshot_store_module._canonical(legacy["snapshot"])
    ).hexdigest()
    with pytest.raises(SnapshotCacheError, match="invalid structure"):
        decode_snapshot(snapshot_store_module._canonical(legacy))


def test_location_tampering_is_detected_and_incomplete_data_cannot_encode_v3():
    envelope = json.loads(encode_snapshot(trusted_snapshot()))
    envelope["snapshot"]["events"][0]["location"] = "Changed room"
    with pytest.raises(SnapshotCacheError, match="checksum"):
        decode_snapshot(json.dumps(envelope).encode())

    incomplete = CalendarSnapshot(
        **{**trusted_snapshot().__dict__, "location_data_complete": False}
    )
    with pytest.raises(SnapshotCacheError, match="complete location"):
        encode_snapshot(incomplete)


def test_file_storage_writes_and_reloads_atomically(tmp_path):
    path = tmp_path / "private" / "snapshot.json"
    storage = FileSnapshotStorage(path)
    assert storage.load() is None

    storage.save(trusted_snapshot())
    restored = storage.load()

    assert restored is not None
    assert restored.events[0].title == "Workshop setup"
    assert list(path.parent.glob(f".{path.name}.*.tmp")) == []
    if os.name != "nt":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_interrupted_atomic_replace_preserves_prior_trusted_cache(
    tmp_path, monkeypatch
):
    path = tmp_path / ".calendar-cache" / "schedule.calendar-cache.json"
    storage = FileSnapshotStorage(path)
    storage.save(trusted_snapshot())
    original = path.read_bytes()

    def interrupted_replace(source, destination):
        raise OSError("simulated interruption")

    monkeypatch.setattr(snapshot_store_module.os, "replace", interrupted_replace)
    with pytest.raises(SnapshotCacheError, match="could not be written"):
        storage.save(trusted_snapshot())

    assert path.read_bytes() == original
    assert decode_snapshot(path.read_bytes()).status is SnapshotStatus.VALID
    assert list(path.parent.glob(f".{path.name}.*.tmp")) == []


def test_runtime_cache_names_are_excluded_from_git():
    gitignore = (ROOT / ".gitignore").read_text()
    assert "*.calendar-cache.json" in gitignore
    assert ".calendar-cache/" in gitignore


def test_corrupt_file_is_never_loaded_as_an_empty_snapshot(tmp_path):
    path = tmp_path / "snapshot.json"
    path.write_text("corrupt private data")
    storage = FileSnapshotStorage(path)
    with pytest.raises(SnapshotCacheError):
        storage.load()


def test_native_persist_cache_is_private_and_survives_simulated_code_update(
    tmp_path,
):
    # A clean store plugin gets its own home; source code can be replaced
    # independently without touching the owner-only persist subtree.
    home = tmp_path / "different-account" / "slot-29"
    home.mkdir(parents=True)
    persist = home / "persist"
    persist.mkdir()
    if os.name != "nt":
        persist.chmod(0o770)
    cache = persist / "calendarrules" / "schedule.calendar-cache.json"
    first = FileSnapshotStorage(cache, group_managed_root=persist)
    assert first.load() is None
    assert not (home / ".calendar-cache").exists()

    first.save(trusted_snapshot())
    assert cache.is_file()
    assert not (home / ".calendar-cache").exists()
    if os.name != "nt":
        assert stat.S_IMODE(cache.parent.stat().st_mode) == 0o770
        assert stat.S_IMODE(cache.stat().st_mode) == 0o660
    assert first.last_verified_save_at is not None

    # Recreate the storage object as a new app version would on restart.
    second = FileSnapshotStorage(cache, group_managed_root=persist)
    restored = second.load()
    assert restored is not None
    assert restored.configuration_fingerprint == PRIVATE_FINGERPRINT
    assert restored.events[0].location == "Private Workshop East"
    assert restored.location_data_complete is True
    assert second.last_verified_save_at is not None


@pytest.mark.skipif(os.name == "nt", reason="POSIX permission enforcement")
def test_group_managed_cache_rejects_unapproved_permissions(tmp_path):
    persist = tmp_path / "persist"
    persist.mkdir(mode=0o770)
    persist.chmod(0o770)
    private = persist / "calendarrules"
    cache = private / "schedule.calendar-cache.json"
    store = FileSnapshotStorage(cache, group_managed_root=persist)
    store.save(trusted_snapshot())

    private.chmod(0o755)
    with pytest.raises(SnapshotCacheError, match="permissions are not approved"):
        store.load()
    private.chmod(0o770)
    cache.chmod(0o644)
    with pytest.raises(SnapshotCacheError, match="permissions are not approved"):
        store.load()


@pytest.mark.skipif(os.name == "nt", reason="POSIX permission enforcement")
def test_legacy_owner_private_cache_remains_supported(tmp_path):
    cache = tmp_path / "legacy" / "schedule.calendar-cache.json"
    store = FileSnapshotStorage(cache)
    store.save(trusted_snapshot())
    assert stat.S_IMODE(cache.parent.stat().st_mode) == 0o700
    assert stat.S_IMODE(cache.stat().st_mode) == 0o600
    assert store.load() is not None


@pytest.mark.skipif(os.name == "nt", reason="POSIX ACL enforcement")
def test_nontrivial_acl_is_rejected_without_disclosing_acl(tmp_path):
    cache = tmp_path / "legacy" / "schedule.calendar-cache.json"
    store = FileSnapshotStorage(cache)
    store.save(trusted_snapshot())
    guarded = FileSnapshotStorage(cache, acl_checker=lambda _path: False)
    with pytest.raises(SnapshotCacheError, match="ACL is not approved"):
        guarded.load()


def test_group_managed_path_must_be_directly_under_approved_root(tmp_path):
    persist = tmp_path / "persist"
    with pytest.raises(SnapshotCacheError, match="outside its managed root"):
        FileSnapshotStorage(
            tmp_path / "other" / "calendarrules" / "cache.json",
            group_managed_root=persist,
        )


class _FakeCFunction:
    def __init__(self, callback):
        self.callback = callback
        self.argtypes = None
        self.restype = None

    def __call__(self, *args):
        return self.callback(*args)


class _FakeAclLibc:
    def __init__(self, *, acl=1234, status=0, trivial=1, free_status=0):
        self.acl_get_fd_np = _FakeCFunction(lambda _descriptor, _acl_type: acl)

        def check(_acl, output):
            output._obj.value = trivial
            return status

        self.acl_is_trivial_np = _FakeCFunction(check)
        self.acl_free = _FakeCFunction(lambda _acl: free_status)


@pytest.mark.parametrize(
    ("settings", "expected"),
    [
        ({}, True),
        ({"acl": None}, False),
        ({"status": -1}, False),
        ({"trivial": 0}, False),
        ({"free_status": -1}, False),
    ],
)
def test_freebsd_native_acl_check_fails_closed(monkeypatch, settings, expected):
    monkeypatch.setattr(snapshot_store_module.sys, "platform", "freebsd14")
    monkeypatch.setattr(
        snapshot_store_module.ctypes,
        "CDLL",
        lambda *_args, **_kwargs: _FakeAclLibc(**settings),
    )

    assert snapshot_store_module._freebsd_acl_fd_is_trivial(17) is expected


def test_ryehill_mode_acl_uses_native_triviality_not_empty_getfacl_output(
    tmp_path, monkeypatch
):
    ryehill_file_acl = """\
owner@:rw-p--aARWcCos:-------:allow
group@:rw-p--a-R-c--s:-------:allow
everyone@:------a-R-c--s:-------:allow
"""
    ryehill_directory_acl = """\
owner@:rwxp--aARWcCos:-------:allow
group@:rwxp--a-R-c--s:-------:allow
everyone@:------a-R-c--s:-------:allow
"""
    assert ryehill_file_acl.strip()
    assert ryehill_directory_acl.strip()
    assert {line.split(":", 1)[0] for line in ryehill_file_acl.splitlines()} == {
        "owner@",
        "group@",
        "everyone@",
    }
    assert {line.split(":", 1)[0] for line in ryehill_directory_acl.splitlines()} == {
        "owner@",
        "group@",
        "everyone@",
    }

    path = tmp_path / "cache"
    path.write_bytes(b"safe")
    monkeypatch.setattr(snapshot_store_module.sys, "platform", "freebsd14")
    monkeypatch.setattr(
        snapshot_store_module,
        "_freebsd_acl_fd_is_trivial",
        lambda _descriptor: True,
    )
    assert snapshot_store_module._freebsd_acl_is_trivial(path)


def test_freebsd_acl_validation_no_longer_invokes_unsupported_getfacl_options():
    source = Path(snapshot_store_module.__file__).read_text(encoding="utf-8")
    assert "getfacl" not in source
    assert '"-s"' not in source


def test_group_policy_has_no_membership_or_group_reassignment_operations():
    source = Path(snapshot_store_module.__file__).read_text(encoding="utf-8")
    assert "_service_groups" not in source
    assert "fchown" not in source


@pytest.mark.skipif(os.name == "nt", reason="POSIX permission enforcement")
def test_group_managed_cache_rejects_mixed_permission_policies(tmp_path):
    persist = tmp_path / "persist"
    persist.mkdir()
    persist.chmod(0o770)
    cache_dir = persist / "calendarrules"
    cache_dir.mkdir()
    cache_dir.chmod(0o770)
    cache = cache_dir / "schedule.calendar-cache.json"
    cache.write_bytes(encode_snapshot(trusted_snapshot()))
    cache.chmod(0o600)
    store = FileSnapshotStorage(cache, group_managed_root=persist)

    with pytest.raises(SnapshotCacheError, match="policy is inconsistent"):
        store.load()


@pytest.mark.skipif(os.name == "nt", reason="POSIX permission enforcement")
def test_group_managed_save_preserves_legacy_pair_atomically(tmp_path):
    persist = tmp_path / "persist"
    persist.mkdir()
    persist.chmod(0o770)
    cache_dir = persist / "calendarrules"
    cache_dir.mkdir()
    cache_dir.chmod(0o700)
    cache = cache_dir / "schedule.calendar-cache.json"
    cache.write_bytes(encode_snapshot(trusted_snapshot()))
    cache.chmod(0o600)
    original = decode_snapshot(cache.read_bytes())
    store = FileSnapshotStorage(cache, group_managed_root=persist)

    assert store.load() == original
    store.save(trusted_snapshot())

    assert stat.S_IMODE(cache_dir.stat().st_mode) == 0o700
    assert stat.S_IMODE(cache.stat().st_mode) == 0o600
    assert store.load() is not None


@pytest.mark.skipif(os.name == "nt", reason="POSIX group enforcement")
def test_group_managed_root_does_not_require_service_group_membership(
    tmp_path, monkeypatch
):
    persist = tmp_path / "persist"
    persist.mkdir()
    store = FileSnapshotStorage(
        persist / "calendarrules" / "schedule.calendar-cache.json",
        group_managed_root=persist,
    )
    metadata = SimpleNamespace(st_gid=349)
    monkeypatch.setattr(store, "_metadata", lambda *_args, **_kwargs: metadata)

    assert store._managed_gid() == 349


@pytest.mark.skipif(os.name == "nt", reason="POSIX inherited group enforcement")
def test_inherited_wrong_gid_preserves_existing_cache(tmp_path, monkeypatch):
    persist = tmp_path / "persist"
    persist.mkdir()
    persist.chmod(0o770)
    cache = persist / "calendarrules" / "schedule.calendar-cache.json"
    original_store = FileSnapshotStorage(cache, group_managed_root=persist)
    original_store.save(trusted_snapshot())
    original = cache.read_bytes()
    store = FileSnapshotStorage(cache, group_managed_root=persist)
    actual_gid = persist.stat().st_gid
    monkeypatch.setattr(
        store,
        "_validate_directory",
        lambda **_kwargs: (actual_gid + 1, persist.stat()),
    )

    with pytest.raises(SnapshotCacheError, match="could not be written"):
        store.save(trusted_snapshot())
    assert cache.read_bytes() == original


@pytest.mark.skipif(os.name == "nt", reason="POSIX inherited group enforcement")
def test_group_managed_save_never_reassigns_group(tmp_path, monkeypatch):
    persist = tmp_path / "persist"
    persist.mkdir()
    persist.chmod(0o770)
    cache = persist / "calendarrules" / "schedule.calendar-cache.json"
    monkeypatch.setattr(
        snapshot_store_module.os,
        "fchown",
        lambda *_args: pytest.fail("fchown must not be called"),
        raising=False,
    )
    store = FileSnapshotStorage(cache, group_managed_root=persist)

    store.save(trusted_snapshot())
    assert store.load() is not None


@pytest.mark.skipif(os.name == "nt", reason="POSIX ACL enforcement")
def test_temporary_acl_is_checked_after_create_and_after_fsync(tmp_path):
    persist = tmp_path / "persist"
    persist.mkdir()
    if os.name != "nt":
        persist.chmod(0o770)
    cache = persist / "calendarrules" / "schedule.calendar-cache.json"
    calls = []
    store = FileSnapshotStorage(
        cache,
        group_managed_root=persist,
        acl_checker=lambda path: calls.append(path) or True,
    )

    store.save(trusted_snapshot())

    temporary_calls = [path for path in calls if path.name.endswith(".tmp")]
    assert len(temporary_calls) == 2
    assert temporary_calls[0] == temporary_calls[1]


@pytest.mark.skipif(os.name == "nt", reason="POSIX ACL enforcement")
def test_second_temporary_acl_failure_preserves_existing_cache(tmp_path):
    persist = tmp_path / "persist"
    persist.mkdir()
    if os.name != "nt":
        persist.chmod(0o770)
    cache = persist / "calendarrules" / "schedule.calendar-cache.json"
    original_store = FileSnapshotStorage(cache, group_managed_root=persist)
    original_store.save(trusted_snapshot())
    original = cache.read_bytes()
    temporary_checks = 0

    def checker(path):
        nonlocal temporary_checks
        if path.name.endswith(".tmp"):
            temporary_checks += 1
            return temporary_checks == 1
        return True

    guarded = FileSnapshotStorage(
        cache,
        group_managed_root=persist,
        acl_checker=checker,
    )

    with pytest.raises(SnapshotCacheError, match="could not be written") as captured:
        guarded.save(trusted_snapshot())
    assert "ACL is not approved" in str(captured.value.__cause__)
    assert cache.read_bytes() == original


def test_post_replacement_validation_failure_is_reported_accurately(
    tmp_path, monkeypatch
):
    cache = tmp_path / "private" / "schedule.calendar-cache.json"
    store = FileSnapshotStorage(cache)
    monkeypatch.setattr(
        store,
        "_file_metadata",
        lambda **_kwargs: (_ for _ in ()).throw(
            SnapshotCacheError("synthetic post-replacement failure")
        ),
    )

    with pytest.raises(
        SnapshotCacheError,
        match="post-replacement validation failed",
    ):
        store.save(trusted_snapshot())


@pytest.mark.skipif(os.name == "nt", reason="POSIX symlink enforcement")
def test_group_managed_cache_rejects_symlinked_directory(tmp_path):
    persist = tmp_path / "persist"
    persist.mkdir(mode=0o770)
    persist.chmod(0o770)
    real = tmp_path / "real"
    real.mkdir(mode=0o770)
    linked = persist / "calendarrules"
    linked.symlink_to(real, target_is_directory=True)
    store = FileSnapshotStorage(
        linked / "schedule.calendar-cache.json",
        group_managed_root=persist,
    )
    with pytest.raises(SnapshotCacheError, match="could not be written") as captured:
        store.save(trusted_snapshot())
    assert "path type is unsafe" in str(captured.value.__cause__)


@pytest.mark.skipif(os.name == "nt", reason="POSIX fresh-root enforcement")
def test_fresh_native_save_provisions_immediate_managed_root_and_reloads(tmp_path):
    plugin_home = tmp_path / "plugin_4"
    plugin_home.mkdir()
    plugin_home.chmod(0o770)
    persist = plugin_home / "persist"
    cache = persist / "calendarrules" / "schedule.calendar-cache.json"
    store = FileSnapshotStorage(cache, group_managed_root=persist)

    assert not persist.exists()
    store.save(trusted_snapshot())

    assert persist.is_dir() and not persist.is_symlink()
    assert cache.parent.is_dir() and not cache.parent.is_symlink()
    assert cache.is_file() and not cache.is_symlink()
    assert persist.stat().st_uid == os.geteuid()
    assert persist.stat().st_gid == plugin_home.stat().st_gid
    assert cache.parent.stat().st_gid == plugin_home.stat().st_gid
    assert cache.stat().st_gid == plugin_home.stat().st_gid
    assert stat.S_IMODE(persist.stat().st_mode) == 0o770
    assert stat.S_IMODE(cache.parent.stat().st_mode) == 0o770
    assert stat.S_IMODE(cache.stat().st_mode) == 0o660
    assert store.last_verified_save_at is not None

    restored = FileSnapshotStorage(cache, group_managed_root=persist).load()
    assert restored is not None
    assert restored.configuration_fingerprint == PRIVATE_FINGERPRINT


@pytest.mark.skipif(os.name == "nt", reason="POSIX metadata preservation")
@pytest.mark.parametrize(
    ("directory_mode", "file_mode"),
    [(0o700, 0o600), (0o770, 0o660)],
)
def test_existing_valid_managed_tree_metadata_is_not_reassigned_or_migrated(
    tmp_path, directory_mode, file_mode
):
    plugin_home = tmp_path / "plugin_4"
    plugin_home.mkdir()
    plugin_home.chmod(0o770)
    persist = plugin_home / "persist"
    persist.mkdir()
    persist.chmod(0o770)
    cache_dir = persist / "calendarrules"
    cache_dir.mkdir()
    cache_dir.chmod(directory_mode)
    cache = cache_dir / "schedule.calendar-cache.json"
    cache.write_bytes(encode_snapshot(trusted_snapshot()))
    cache.chmod(file_mode)
    before = {
        path: (path.stat().st_ino, path.stat().st_uid, path.stat().st_gid, stat.S_IMODE(path.stat().st_mode))
        for path in (persist, cache_dir)
    }

    FileSnapshotStorage(cache, group_managed_root=persist).save(trusted_snapshot())

    after = {
        path: (path.stat().st_ino, path.stat().st_uid, path.stat().st_gid, stat.S_IMODE(path.stat().st_mode))
        for path in (persist, cache_dir)
    }
    assert after == before
    assert stat.S_IMODE(cache.stat().st_mode) == file_mode


@pytest.mark.skipif(os.name == "nt", reason="POSIX fresh-root enforcement")
def test_fresh_managed_root_rejects_unapproved_plugin_home(tmp_path):
    plugin_home = tmp_path / "plugin_4"
    plugin_home.mkdir()
    plugin_home.chmod(0o755)
    persist = plugin_home / "persist"
    store = FileSnapshotStorage(
        persist / "calendarrules" / "schedule.calendar-cache.json",
        group_managed_root=persist,
    )

    with pytest.raises(SnapshotCacheError) as captured:
        store.save(trusted_snapshot())

    assert captured.value.failure_code == "managed_root_policy"
    assert not persist.exists()


@pytest.mark.skipif(os.name == "nt", reason="POSIX creation-race enforcement")
def test_fresh_managed_root_creation_race_fails_closed(tmp_path, monkeypatch):
    plugin_home = tmp_path / "plugin_4"
    plugin_home.mkdir()
    plugin_home.chmod(0o770)
    persist = plugin_home / "persist"
    store = FileSnapshotStorage(
        persist / "calendarrules" / "schedule.calendar-cache.json",
        group_managed_root=persist,
    )
    original_mkdir = snapshot_store_module.os.mkdir

    def raced_mkdir(path, *args, **kwargs):
        if path == "persist" and kwargs.get("dir_fd") is not None:
            raise FileExistsError("synthetic race")
        return original_mkdir(path, *args, **kwargs)

    monkeypatch.setattr(snapshot_store_module.os, "mkdir", raced_mkdir)
    with pytest.raises(SnapshotCacheError) as captured:
        store.save(trusted_snapshot())

    assert captured.value.failure_code == "managed_root_race"
    assert not persist.exists()


@pytest.mark.skipif(os.name == "nt", reason="POSIX symlink enforcement")
def test_fresh_managed_root_symlink_fails_closed(tmp_path):
    plugin_home = tmp_path / "plugin_4"
    plugin_home.mkdir()
    plugin_home.chmod(0o770)
    outside = tmp_path / "outside"
    outside.mkdir()
    persist = plugin_home / "persist"
    persist.symlink_to(outside, target_is_directory=True)
    store = FileSnapshotStorage(
        persist / "calendarrules" / "schedule.calendar-cache.json",
        group_managed_root=persist,
    )

    with pytest.raises(SnapshotCacheError) as captured:
        store.save(trusted_snapshot())

    assert captured.value.failure_code == "managed_root_policy"
    assert list(outside.iterdir()) == []
