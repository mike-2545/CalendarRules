"""Offline tests for the read-only eisy OAuth source preflight."""

import ast
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "plugin" / "oauth_preflight.py"
LAUNCHER = ROOT / "plugin" / "main.py"


@pytest.fixture
def check_module():
    spec = importlib.util.spec_from_file_location("calendar_oauth_preflight", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def create_interface(tmp_path, *, version="3.4.10", oauth=b"known UD OAuth code"):
    pkg = tmp_path / "udi_interface"
    pkg.mkdir(parents=True)
    init = pkg / "__init__.py"
    init.write_text(f"__version__ = {version!r}\n", encoding="utf-8")
    (pkg / "oauth.py").write_bytes(oauth)
    return init


def test_preflight_is_read_only_and_does_not_import_oauth(check_module):
    source = SCRIPT.read_text()
    assert "from udi_interface" not in source
    assert "import udi_interface" not in source
    assert "requests" not in source
    assert "subprocess" not in source
    assert "oauthTokens" not in source
    assert "token_endpoint" not in source
    assert set(check_module.APPROVED_OAUTH_BLOBS) == {"3.4.9", "3.4.10"}
    assert all(len(blob) == 40 for blob in check_module.APPROVED_OAUTH_BLOBS.values())
    assert len(set(check_module.APPROVED_OAUTH_BLOBS.values())) == 1


def test_runtime_and_preflight_use_the_same_explicit_approval_policy(check_module):
    tree = ast.parse(LAUNCHER.read_text(encoding="utf-8"))
    runtime_policy = next(
        ast.literal_eval(node.value)
        for node in tree.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name)
            and target.id == "APPROVED_OAUTH_SOURCE_BLOBS"
            for target in node.targets
        )
    )
    assert runtime_policy == check_module.APPROVED_OAUTH_BLOBS


@pytest.mark.parametrize("approved_version", ("3.4.9", "3.4.10"))
def test_valid_exact_version_and_source_fingerprint_pass(
    tmp_path, check_module, monkeypatch, approved_version
):
    init = create_interface(tmp_path, version=approved_version)
    blob = check_module.git_blob_sha((init.parent / "oauth.py").read_bytes())
    monkeypatch.setitem(check_module.APPROVED_OAUTH_BLOBS, approved_version, blob)
    ok, version, reason = check_module.inspect_interface(init)
    assert ok is True
    assert version == approved_version
    assert "matches" in reason


@pytest.mark.parametrize("version", ("3.4.7", "3.4.8", "3.4.11", "3.6.7"))
def test_other_versions_are_not_assumed_patched(tmp_path, check_module, monkeypatch, version):
    init = create_interface(tmp_path, version=version)
    blob = check_module.git_blob_sha((init.parent / "oauth.py").read_bytes())
    monkeypatch.setitem(check_module.APPROVED_OAUTH_BLOBS, "3.4.10", blob)
    ok, observed, _reason = check_module.inspect_interface(init)
    assert not ok
    assert observed == version


@pytest.mark.parametrize("approved_version", ("3.4.9", "3.4.10"))
def test_same_version_but_modified_oauth_is_rejected(
    tmp_path, check_module, approved_version
):
    init = create_interface(tmp_path, version=approved_version)
    ok, version, reason = check_module.inspect_interface(init)
    assert not ok
    assert version == approved_version
    assert "does not match" in reason


def test_missing_or_invalid_files_fail_closed(tmp_path, check_module):
    init = create_interface(tmp_path)
    (init.parent / "oauth.py").unlink()
    ok, _, _ = check_module.inspect_interface(init)
    assert not ok
    init.write_text("__version__ = calculate_version()\n")
    (init.parent / "oauth.py").write_bytes(b"")
    ok, version, _ = check_module.inspect_interface(init)
    assert not ok
    assert version == "unknown"


def test_preflight_checks_path_and_never_executes_initialization(tmp_path, check_module):
    init = create_interface(tmp_path)
    init.write_text("__version__ = '3.4.10'\nraise RuntimeError('must never run')\n")
    assert check_module.package_version(init.read_bytes()) == "3.4.10"
    ok, _, _ = check_module.inspect_interface(init.parent / "oauth.py")
    assert not ok


def test_cli_reports_separate_log_level_gate(tmp_path, check_module, monkeypatch, capsys):
    init = create_interface(tmp_path)
    blob = check_module.git_blob_sha((init.parent / "oauth.py").read_bytes())
    monkeypatch.setitem(check_module.APPROVED_OAUTH_BLOBS, "3.4.10", blob)
    monkeypatch.setattr(check_module.importlib.util, "find_spec", lambda name: SimpleNamespace(origin=str(init)))
    assert check_module.main() == 0
    output = capsys.readouterr().out
    assert "PASS" in output
    assert "INFO or higher" in output
    assert "DEBUG can expose credentials" in output


@pytest.mark.skipif(not hasattr(Path, "symlink_to"), reason="symlinks unavailable")
def test_symlinked_interface_sources_fail_closed(tmp_path, check_module):
    real = create_interface(tmp_path / "real")
    linked_init = tmp_path / "linked-init.py"
    try:
        linked_init.symlink_to(real)
    except OSError:
        pytest.skip("symlink creation is not permitted")
    ok, _, reason = check_module.inspect_interface(linked_init)
    assert ok is False
    assert "symlink" in reason

    linked_init.unlink()
    oauth = real.parent / "oauth.py"
    target = real.parent / "oauth-real.py"
    oauth.replace(target)
    oauth.symlink_to(target)
    ok, _, reason = check_module.inspect_interface(real)
    assert ok is False
    assert "symlink" in reason


def test_metadata_enables_store_oauth_without_embedding_credentials_and_defaults_info():
    metadata = json.loads(
        (ROOT / "plugin" / "eisy_google_calendar.iox_plugin.json").read_text()
    )["plugin"]
    assert metadata["enableOAUTH2"] is True
    assert "oauthParams" not in metadata
    assert metadata["initialLogLevel"] == "INFO"
