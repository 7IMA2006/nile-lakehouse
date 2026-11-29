from pathlib import Path
import pytest
from nile_lakehouse.ingest.download import fetch

class BrokenResponse:
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def raise_for_status(self):pass
    def iter_content(self,chunk_size):
        yield b'partial bytes'
        raise ConnectionError('interrupted')

def test_interrupted_download_never_becomes_complete(tmp_path,monkeypatch):
    import nile_lakehouse.ingest.download as mod
    monkeypatch.setattr(mod.requests,'get',lambda *a,**kw:BrokenResponse())
    dest=tmp_path/'data.parquet'
    with pytest.raises(ConnectionError):fetch('https://example.invalid/data',dest)
    assert not dest.exists()
    assert not list(tmp_path.glob('*.partial'))


def test_existing_corrupt_file_is_not_silently_accepted(tmp_path,monkeypatch):
    import hashlib
    dest=tmp_path/'x';dest.write_bytes(b'corrupt')
    def network(*a,**kw):raise AssertionError('must not redownload silently')
    import nile_lakehouse.ingest.download as mod
    monkeypatch.setattr(mod.requests,'get',network)
    with pytest.raises(ValueError,match='Existing file checksum'):fetch('https://example.invalid/x',dest,hashlib.sha256(b'good').hexdigest())
    assert dest.read_bytes()==b'corrupt'


def test_download_hash_mismatch_never_publishes_final(tmp_path,monkeypatch):
    import hashlib
    import nile_lakehouse.ingest.download as mod
    class Response(BrokenResponse):
        def iter_content(self,chunk_size):yield b'wrong payload'
    monkeypatch.setattr(mod.requests,'get',lambda *a,**kw:Response())
    dest=tmp_path/'x'
    with pytest.raises(ValueError,match='Downloaded file checksum'):fetch('https://example.invalid/x',dest,hashlib.sha256(b'good').hexdigest())
    assert not dest.exists()


def test_pinned_skip_reports_verified_bytes(tmp_path):
    import hashlib
    dest=tmp_path/'x';dest.write_bytes(b'good')
    sha=hashlib.sha256(b'good').hexdigest()
    result=fetch('https://example.invalid/x',dest,sha)
    assert result['sha256']==sha and result['bytes']==4
    assert result['pin_verified'] and not result['downloaded']


def test_racing_destination_never_clobbered(tmp_path,monkeypatch):
    import nile_lakehouse.ingest.download as mod
    dest=tmp_path/'data'
    class Response(BrokenResponse):
        def iter_content(self,chunk_size):
            yield b'new bytes'
            dest.write_bytes(b'other winner')
    monkeypatch.setattr(mod.requests,'get',lambda *a,**kw:Response())
    with pytest.raises(FileExistsError):fetch('https://example.invalid/data',dest)
    assert dest.read_bytes()==b'other winner'
    assert not list(tmp_path.glob('*.partial'))


def test_http_failure_cleans_private_staging(tmp_path,monkeypatch):
    import nile_lakehouse.ingest.download as mod
    class Response(BrokenResponse):
        def raise_for_status(self):raise RuntimeError('HTTP failure')
    monkeypatch.setattr(mod.requests,'get',lambda *a,**kw:Response())
    with pytest.raises(RuntimeError):fetch('https://example.invalid/data',tmp_path/'data')
    assert not list(tmp_path.iterdir())
