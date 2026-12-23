"""PixSort local state. Caller holds the library lock during backup and restore."""
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import hashlib
import json
import os
import re
import sys
import tempfile
import zipfile

FILES=('catalog.json','ratings.json','checks.json','recommend.json','language.json',
       'appearance.json','review-history.jsonl')
NAME=re.compile(r'(auto|manual|before)-\d{8}-\d{12}\.zip')


@dataclass(frozen=True)
class Layout:
    root: Path
    cache: Path
    backup: Path
    legacy: Path | None = None


def locations(home, local=None):
    old=home/'选片数据'
    # A macOS app bundle is normally read-only at runtime. Keep its catalog,
    # thumbnails and backups in the user's standard Library folders.
    if sys.platform=='darwin':
        support=Path.home()/'Library'/'Application Support'/'PixSort'
        cache=Path.home()/'Library'/'Caches'/'PixSort'
        return Layout(support/'Data',cache,support/'Backup',old)
    if (home/'install-language.txt').is_file():
        base=Path(local or os.environ['LOCALAPPDATA'])/'PixSort'
        return Layout(base/'Data',base/'Cache',base/'Backup',old)
    return Layout(old,old/'thumbs',old/'Backup')


def migrate(layout):
    """Copy known state once to an empty destination. Never merge existing catalogs."""
    dst,src=layout.root,layout.legacy
    if not src or dst.exists() or not src.is_dir():
        return False
    dst.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        stage=Path(tmp)/'Data'
        stage.mkdir()
        files=read_state(src)
        if not files:return False
        for name,data in files.items():
            (stage/name).write_bytes(data)
        if read_state(stage)!=files or read_state(src)!=files:
            raise OSError('Migration verification failed')
        stage.rename(dst)
    return True


def read_state(root):
    result={}
    for name in FILES:
        try:result[name]=(root/name).read_bytes()
        except FileNotFoundError:pass
    return result


def digest(files):
    return {name:hashlib.sha256(data).hexdigest() for name,data in files.items()}


def contains_catalog(path):
    try:
        with zipfile.ZipFile(path) as z:return 'catalog.json' in z.namelist()
    except (OSError,zipfile.BadZipFile):return False


def snapshots(folder):
    return sorted((p for p in folder.glob('*.zip') if NAME.fullmatch(p.name)),
                  key=lambda p:p.name.split('-',1)[1],reverse=True)


def unpack(path):
    try:
        with zipfile.ZipFile(path) as z:
            hashes=json.loads(z.read('hashes.json'))
            if not isinstance(hashes,dict) or not set(hashes)<=set(FILES):
                raise ValueError('Invalid file list')
            if sorted(z.namelist())!=sorted([*hashes,'hashes.json']):
                raise ValueError('Invalid backup contents')
            data={name:z.read(name) for name in hashes}
            if digest(data)!=hashes:
                raise ValueError('Backup checksum mismatch')
            return data
    except (zipfile.BadZipFile,ValueError,KeyError,RuntimeError,EOFError) as exc:
        raise OSError('Cannot verify backup: '+path.name) from exc


def backup(layout,kind='manual'):
    if kind not in ('auto','manual','before'):raise ValueError(kind)
    now=datetime.now()
    folder=layout.backup
    folder.mkdir(parents=True,exist_ok=True)
    if kind=='auto':
        if not (layout.root/'catalog.json').is_file():return
        if any(folder.glob(now.strftime('auto-%Y%m%d-*.zip'))):return
    files=read_state(layout.root)
    if not files and kind!='before':return
    path=folder/(kind+now.strftime('-%Y%m%d-%H%M%S%f.zip'))
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        temp=Path(tmp)/path.name
        with zipfile.ZipFile(temp,'x',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
            for name,data in files.items():z.writestr(name,data)
            z.writestr('hashes.json',json.dumps(digest(files)))
        if unpack(temp)!=files:raise OSError('Backup verification failed')
        temp.rename(path)
    if kind=='auto':
        for p in sorted(folder.glob('auto-*.zip'),reverse=True)[7:]:
            if NAME.fullmatch(p.name):
                # Do not rotate unrelated or damaged files.
                try:unpack(p)
                except OSError:continue
                p.unlink()
    return path


def apply(root,files):
    # Only replace the seven application-owned filenames, no extracted paths.
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        for name,data in files.items():
            (Path(tmp)/name).write_bytes(data)
        for name in FILES:
            if name in files:(Path(tmp)/name).replace(root/name)
            else:(root/name).unlink(missing_ok=True)
        if read_state(root)!=files:raise OSError('Restore verification failed')


def recover(layout):
    journal=layout.root/'.restore-pending'
    if journal.exists():
        name=journal.read_text('utf8')
        if not NAME.fullmatch(name) or not name.startswith('before-'):
            raise OSError('Invalid recovery record')
        apply(layout.root,unpack(layout.backup/name))
        journal.unlink()


def validate_catalog(files):
    if 'catalog.json' not in files:return
    try:
        cat=json.loads(files['catalog.json'])
        if not isinstance(cat,dict) or not isinstance(cat.get('data'),dict) or not isinstance(cat.get('albums'),list):
            raise ValueError('Invalid catalog')
        if any(not isinstance(i,dict) or i.get('path')!=p or not i.get('hash') for p,i in cat['data'].items()):
            raise ValueError('Invalid catalog record')
    except ValueError as exc:
        raise OSError('Invalid catalog.json') from exc


def restore(layout,path):
    if path not in snapshots(layout.backup):raise OSError('Unknown backup')
    recover(layout)
    files=unpack(path)
    validate_catalog(files)
    if (layout.root/'catalog.json').exists() and 'catalog.json' not in files:
        raise OSError('Settings-only backup cannot replace a catalog')
    previous=backup(layout,'before')
    journal=layout.root/'.restore-pending'
    temp=journal.with_suffix('.tmp')
    temp.write_text(previous.name,'utf8')
    temp.replace(journal)
    try:
        apply(layout.root,files)
        journal.unlink()
    except Exception:
        recover(layout)
        raise
    return previous
