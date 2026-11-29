"""Version every bronze/silver/gold table as a Delta Lake snapshot."""
from pathlib import Path
import duckdb
from deltalake import DeltaTable, write_deltalake
from nile_lakehouse.config import DATA_DIR, DUCKDB_PATH


def export_delta(db_path=DUCKDB_PATH, delta_root=None):
    root = Path(delta_root or DATA_DIR / 'delta')
    results = {}
    with duckdb.connect(str(db_path), read_only=True) as con:
        con.execute('BEGIN TRANSACTION')
        tables = con.execute("select table_schema,table_name from information_schema.tables where table_schema in ('bronze','silver','gold') order by 1,2").fetchall()
        for schema, name in tables:
            # SQL identifiers and filesystem segments are separate contracts.
            # Arbitrary warehouse names must not escape the publication root.
            import re
            if not re.fullmatch('[A-Za-z_][A-Za-z0-9_]*', name):
                raise ValueError('Unsupported table name for filesystem export')
            table = con.execute(f'SELECT * FROM "{schema}"."{name}"').to_arrow_table()
            dest = root / schema / name
            write_deltalake(str(dest), table, mode='overwrite', schema_mode='overwrite')
            dt = DeltaTable(str(dest))
            results[f'{schema}.{name}'] = {'version': dt.version(), 'rows': table.num_rows}
    return results

if __name__ == '__main__':
    print(export_delta())


def publish_bundle(db_path=DUCKDB_PATH, publication_root=None):
    """Publish an immutable all-table bundle; move current.json only after success.

    Local filesystem single-publisher protocol, not a distributed catalog transaction.
    """
    import json,os,shutil,uuid
    root=Path(publication_root or DATA_DIR/'published');root.mkdir(parents=True,exist_ok=True)
    run_id=str(uuid.uuid4());bundle=root/run_id
    try:
        # Hold one read transaction across table exports so all tables share a DB snapshot.
        versions=export_delta(db_path,bundle)
        if not versions:raise ValueError('Cannot publish an empty bundle')
        manifest={'run_id':run_id,'tables':versions}
        (bundle/'manifest.json').write_text(json.dumps(manifest,indent=2))
        temp=root/(run_id+'.current.tmp')
        temp.write_text(json.dumps(manifest,indent=2))
        os.replace(temp,root/'current.json')
        return manifest
    except BaseException:
        # A lost response after rename can mean the bundle is already active.
        # If the pointer cannot be read, retain rather than destroy uncertain data.
        try:
            current=json.loads((root/'current.json').read_text())
            safe_to_remove=current.get('run_id')!=run_id
        except FileNotFoundError:
            safe_to_remove=True
        except (OSError,ValueError,AttributeError):
            safe_to_remove=False
        if safe_to_remove:shutil.rmtree(bundle,ignore_errors=True)
        (root/(run_id+'.current.tmp')).unlink(missing_ok=True)
        raise
