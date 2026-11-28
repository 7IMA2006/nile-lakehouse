import json
import duckdb
import pytest
from deltalake import DeltaTable
from nile_lakehouse.delta import publish_bundle

def make_db(path):
    with duckdb.connect(str(path)) as c:
        c.execute('create schema bronze; create table bronze.a as select 1 as id; create table bronze.b as select 2 as id')

def test_bundle_manifest_points_to_complete_immutable_run(tmp_path):
    db=tmp_path/'db';make_db(db);root=tmp_path/'published'
    first=publish_bundle(db,root)
    with duckdb.connect(str(db)) as c:c.execute('insert into bronze.a values(3)')
    second=publish_bundle(db,root)
    assert json.loads((root/'current.json').read_text())==second
    assert first['run_id']!=second['run_id']
    assert DeltaTable(str(root/first['run_id']/'bronze/a')).to_pyarrow_table().num_rows==1
    assert DeltaTable(str(root/second['run_id']/'bronze/a')).to_pyarrow_table().num_rows==2

def test_failed_second_table_does_not_move_current_pointer(tmp_path,monkeypatch):
    import nile_lakehouse.delta as mod
    db=tmp_path/'db';make_db(db);root=tmp_path/'published'
    first=publish_bundle(db,root);before=(root/'current.json').read_bytes()
    original=mod.write_deltalake;calls=[0]
    def failing(*args,**kw):
        calls[0]+=1
        if calls[0]==2:raise RuntimeError('simulated export failure')
        return original(*args,**kw)
    monkeypatch.setattr(mod,'write_deltalake',failing)
    with pytest.raises(RuntimeError):publish_bundle(db,root)
    assert (root/'current.json').read_bytes()==before
    assert sorted(p.name for p in root.iterdir())==sorted([first['run_id'],'current.json'])

def test_empty_database_cannot_publish_current_pointer(tmp_path):
    db=tmp_path/'empty.db'
    with duckdb.connect(str(db)):pass
    root=tmp_path/'published'
    with pytest.raises(ValueError):publish_bundle(db,root)
    assert not (root/'current.json').exists()
