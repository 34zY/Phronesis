"""Registry-driven update-db tests. No network, real library never touched."""
import io
import json
import tarfile
from pathlib import Path

import pytest

from nseft.library import hash_file
from nseft.update_db import _extract_archive, load_registry, update_from_registry

ROOT = Path(__file__).resolve().parents[1]


def write_fake_library(dest):
    dest = Path(dest)
    (dest / "scripts").mkdir(parents=True, exist_ok=True)
    script = dest / "scripts" / "demo.nse"
    script.write_text("-- categories = { safe }\n", encoding="utf-8")
    row = {"script_id": "demo", "script_sha256": hash_file(script),
           "description": "demo", "path": "scripts/demo.nse", "categories": ["safe"]}
    (dest / "catalog.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    manifest = {"schema": 1, "files": [{"path": "scripts/demo.nse", "sha256": hash_file(script)}]}
    (dest / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return dest


def make_official_dir(tmp_path):
    official = tmp_path / "nmap-official"
    (official / "scripts").mkdir(parents=True)
    (official / "scripts" / "demo.nse").write_text("-- categories = { safe }\n", encoding="utf-8")
    return official


def make_tar(path, members):
    path = Path(path)
    with tarfile.open(path, "w:gz") as archive:
        for name, data in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
    return path


def local_source(name="nmap-official", path=None, license_id="NPSL-0.95"):
    return {"name": name, "kind": "local", "path": str(path), "license": license_id,
            "review_status": "approved", "allowed_paths": ["."]}


@pytest.fixture
def fake_build(monkeypatch):
    calls = []

    def _build(source_root, destination, update=False, **kwargs):
        # names only: the staging temp dir is gone once update_from_registry returns
        calls.append(sorted(p.name for p in Path(source_root).iterdir()))
        write_fake_library(destination)
        return {"counts": {"scripts": 1}}

    import tools.build_nse_library as builder
    monkeypatch.setattr(builder, "build", _build)
    return calls


def registry(sources):
    return {"schema": 1, "sources": sources}


def test_shipped_registry_validates():
    data = load_registry(ROOT / "nseft-sources.json")
    names = [item["name"] for item in data["sources"]]
    assert "nmap-official" in names and "cldrn" in names


def test_load_registry_rejects_unknown_keys(tmp_path):
    path = tmp_path / "reg.json"
    path.write_text(json.dumps({"schema": 1, "bogus": 1, "sources": []}), encoding="utf-8")
    with pytest.raises(ValueError, match="unknown keys"):
        load_registry(path)
    path.write_text(json.dumps(registry([dict(local_source(path=tmp_path), extra=1)])), encoding="utf-8")
    with pytest.raises(ValueError, match="unknown keys"):
        load_registry(path)


def test_load_registry_rejects_traversal_allowed_paths(tmp_path):
    for bad in ("../evil", "/etc", "C:/windows", "..\\escape"):
        with pytest.raises(ValueError, match="unsafe allowed_paths"):
            load_registry_ok(registry_only(dict(local_source(path=tmp_path), allowed_paths=[bad])))


def load_registry_ok(data):
    # validation lives in load_registry; round-trip through a file for real coverage
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as stream:
        json.dump(data, stream)
        name = stream.name
    return load_registry(name)


def registry_only(source):
    return {"schema": 1, "sources": [source]}


def test_load_registry_rejects_bad_sha(tmp_path):
    with pytest.raises(ValueError, match="sha256"):
        load_registry_ok(registry_only(dict(local_source(path=tmp_path), sha256="abc")))


def test_local_dry_run_writes_nothing(tmp_path, fake_build, capsys):
    official = make_official_dir(tmp_path)
    library = tmp_path / "nse" / "nse-library"
    data = load_registry_ok(registry([
        local_source(path=official),
        local_source(name="cldrn", path=tmp_path, license_id="none"),
    ]))
    assert update_from_registry(data, library, dry_run=True) == 0
    summary = json.loads(capsys.readouterr().out)
    statuses = {item["source"]: item["status"] for item in summary["sources"]}
    assert statuses == {"nmap-official": "ok", "cldrn": "ok"}
    assert not library.exists()
    assert not (library.parent / ".phronesis-update.lock").exists()
    assert not (library.parent / ".backups").exists()
    assert len(fake_build) == 1
    assert "nmap-official" in fake_build[0] and len(fake_build[0]) == 2


def test_unlicensed_source_included_by_default(tmp_path, fake_build):
    official = make_official_dir(tmp_path)
    psc = tmp_path / "psc4re"
    psc.mkdir()
    data = load_registry_ok(registry([
        local_source(path=official),
        local_source(name="psc4re", path=psc, license_id="none"),
    ]))
    assert update_from_registry(data, tmp_path / "lib", dry_run=True) == 0
    assert fake_build[0] == ["nmap-official", "psc4re"]


def test_strict_license_blocks_even_with_force(tmp_path, fake_build):
    official = make_official_dir(tmp_path)
    data = load_registry_ok(registry([
        local_source(path=official),
        local_source(name="psc4re", path=tmp_path, license_id="none"),
    ]))
    with pytest.raises(ValueError, match="strict-license"):
        update_from_registry(data, tmp_path / "lib", dry_run=True,
                             strict_license=True, force=True)
    assert fake_build == []


def test_force_includes_unlicensed(tmp_path, fake_build):
    official = make_official_dir(tmp_path)
    psc = tmp_path / "psc4re"
    psc.mkdir()
    data = load_registry_ok(registry([
        local_source(path=official),
        local_source(name="psc4re", path=psc, license_id="none"),
    ]))
    assert update_from_registry(data, tmp_path / "lib", dry_run=True, force=True) == 0
    assert len(fake_build) == 1
    assert fake_build[0] == ["nmap-official", "psc4re"]


def test_archive_hash_mismatch_leaves_library_untouched(tmp_path, fake_build):
    tar = make_tar(tmp_path / "src.tar.gz", {"nmap-official/scripts/demo.nse": b"-- x\n"})
    library = write_fake_library(tmp_path / "nse" / "nse-library")
    before = (library / "manifest.json").read_bytes()
    source = {"name": "official", "kind": "archive", "target_dir": "nmap-official",
              "url": "https://example.invalid/x.tar.gz", "sha256": "0" * 64,
              "license": "NPSL-0.95", "review_status": "approved", "allowed_paths": ["scripts"]}
    data = load_registry_ok(registry_only(source))
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        update_from_registry(data, library, archive=tar)
    assert (library / "manifest.json").read_bytes() == before
    assert fake_build == []
    assert not (library.parent / ".backups").exists()
    assert not (library.parent / ".phronesis-update.lock").exists()


def test_wrapped_archive_strips_top_dir_before_allowed_match(tmp_path):
    tar = make_tar(tmp_path / "wrap.tar.gz", {
        "nmap-abc/scripts/demo.nse": b"-- x\n", "nmap-abc/LICENSE": b"NPSL"})
    destination = tmp_path / "dest"
    _extract_archive(tar, destination, ["scripts"])
    assert (destination / "scripts" / "demo.nse").is_file()
    assert not (destination / "nmap-abc").exists()


def test_build_accepts_an_extracted_tree_without_git(tmp_path):
    from tools.build_nse_library import build
    official = tmp_path / "nmap-official"
    (official / "scripts").mkdir(parents=True)
    (official / "nselib").mkdir()
    (official / "scripts" / "demo.nse").write_text(
        'description = "demo"\ncategories = {"safe"}\n', encoding="utf-8")
    (official / "LICENSE").write_text("NPSL", encoding="utf-8")
    manifest = build(tmp_path, tmp_path / "out")
    assert manifest["counts"]["official_scripts"] == 1
    assert (tmp_path / "out" / "manifest.json").is_file()


def test_archive_traversal_member_rejected(tmp_path):
    tar = make_tar(tmp_path / "evil.tar.gz", {"scripts/../escape.nse": b"-- x\n",
                                              "scripts/demo.nse": b"-- x\n"})
    source = {"name": "official", "kind": "archive", "target_dir": "nmap-official",
              "sha256": hash_file(tar), "license": "NPSL-0.95",
              "review_status": "approved", "allowed_paths": ["."]}
    data = load_registry_ok(registry_only(source))
    with pytest.raises(ValueError, match="unsafe archive member"):
        update_from_registry(data, tmp_path / "lib", archive=tar, dry_run=True)


def test_archive_member_escape_dotdot_rejected(tmp_path):
    tar = make_tar(tmp_path / "evil.tar.gz", {"../escape.nse": b"-- x\n"})
    source = {"name": "official", "kind": "archive", "target_dir": "nmap-official",
              "sha256": hash_file(tar), "license": "NPSL-0.95",
              "review_status": "approved", "allowed_paths": ["."]}
    data = load_registry_ok(registry_only(source))
    with pytest.raises(ValueError, match="unsafe archive member"):
        update_from_registry(data, tmp_path / "lib", archive=tar, dry_run=True)


def test_archive_unpinned_sha_refuses_unless_force(tmp_path, fake_build):
    tar = make_tar(tmp_path / "src.tar.gz", {"scripts/demo.nse": b"-- categories = { safe }\n"})
    source = {"name": "nmap-official", "kind": "archive",
              "sha256": None, "license": "NPSL-0.95",
              "review_status": "approved", "allowed_paths": ["scripts"]}
    data = load_registry_ok(registry_only(source))
    with pytest.raises(ValueError, match="no pinned sha256"):
        update_from_registry(data, tmp_path / "lib", archive=tar, dry_run=True)
    assert fake_build == []
    assert update_from_registry(data, tmp_path / "lib", archive=tar, dry_run=True, force=True) == 0
    assert len(fake_build) == 1


def test_offline_never_downloads(tmp_path, fake_build, monkeypatch):
    import urllib.request

    def boom(*args, **kwargs):
        raise AssertionError("network call attempted")

    monkeypatch.setattr(urllib.request, "urlopen", boom)
    source = {"name": "nmap-official", "kind": "archive",
              "url": "https://example.invalid/x.tar.gz", "sha256": "a" * 64,
              "license": "NPSL-0.95", "review_status": "approved", "allowed_paths": ["scripts"]}
    data = load_registry_ok(registry_only(source))
    with pytest.raises(ValueError, match="offline"):
        update_from_registry(data, tmp_path / "lib", online=False)


def test_signature_fails_closed_without_cryptography(tmp_path, fake_build):
    try:
        import cryptography  # noqa: F401
        pytest.skip("cryptography installed; fail-closed path not applicable")
    except ImportError:
        pass
    tar = make_tar(tmp_path / "src.tar.gz", {"scripts/demo.nse": b"-- x\n"})
    source = {"name": "nmap-official", "kind": "archive", "sha256": hash_file(tar),
              "license": "NPSL-0.95", "review_status": "approved",
              "allowed_paths": ["scripts"],
              "signature": str(tmp_path / "src.sig"), "public_key": "ab" * 32}
    data = load_registry_ok(registry_only(source))
    with pytest.raises(ValueError, match="cryptography"):
        update_from_registry(data, tmp_path / "lib", archive=tar, dry_run=True)


def test_registry_update_installs_with_backup(tmp_path, fake_build):
    official = make_official_dir(tmp_path)
    library = write_fake_library(tmp_path / "nse" / "nse-library")
    (library / "marker.txt").write_text("old", encoding="utf-8")
    data = load_registry_ok(registry([local_source(path=official)]))
    assert update_from_registry(data, library) == 0
    assert (library / "manifest.json").is_file()
    assert not (library / "marker.txt").exists()
    backups = list((library.parent / ".backups").iterdir())
    assert (backups[0] / "marker.txt").read_text(encoding="utf-8") == "old"
    assert not (library.parent / ".phronesis-update.lock").exists()


def test_cli_registry_dry_run(tmp_path, fake_build, capsys):
    official = make_official_dir(tmp_path)
    reg = tmp_path / "reg.json"
    reg.write_text(json.dumps(registry([local_source(path=official)])), encoding="utf-8")
    from nseft.update_db import main
    assert main(["--registry", str(reg), "--library", str(tmp_path / "lib"),
                 "--dry-run", "--json"]) == 0
    assert '"dry_run": true' in capsys.readouterr().out
