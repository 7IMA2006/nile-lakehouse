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
    assert dest.with_suffix('.parquet.partial').exists()
