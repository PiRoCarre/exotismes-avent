"""Online, transactionally consistent SQLite backup (including current WAL data)."""
import argparse
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',help='Destination SQLite file; must not already exist.')
    args=parser.parse_args()
    data=Path(os.getenv('DATA_DIR',str(Path(__file__).parent/'data'))).resolve()
    source=data/'avent.sqlite3'
    if not source.is_file(): parser.error('Database not found.')
    output=Path(args.output) if args.output else data/'backups'/('avent-'+datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')+'.sqlite3')
    output.parent.mkdir(parents=True,exist_ok=True)
    if output.exists():parser.error('Destination already exists; choose another filename.')
    with sqlite3.connect(source.as_uri()+'?mode=ro',uri=True) as src, sqlite3.connect(output) as dest:
        src.backup(dest)
        if dest.execute('PRAGMA integrity_check').fetchone()[0]!='ok': raise RuntimeError('Backup integrity check failed.')
    os.chmod(output,0o600)
    print(output)
if __name__=='__main__':main()
