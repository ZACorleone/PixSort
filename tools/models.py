"""Restore the exact optional Windows AI files from a local release ZIP."""
import argparse
import hashlib
import json
import shutil
import tempfile
import zipfile
from pathlib import Path

AI = Path(__file__).resolve().parents[1] / 'ai'
FILES = json.loads((AI / 'manifest.json').read_text('utf8'))


def check_file(path):
    with path.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != FILES[path.name]:
            raise ValueError(f'Checksum mismatch: {path.name}')


def restore(archive):
    with tempfile.TemporaryDirectory(dir=AI) as tmp, zipfile.ZipFile(archive) as bundle:
        if sorted(bundle.namelist()) != sorted(FILES):
            raise ValueError('Unexpected files in AI archive')
        for name in FILES:
            dest = Path(tmp) / name
            with bundle.open(name) as src, dest.open('xb') as out:
                shutil.copyfileobj(src, out)
            check_file(dest)
        for name in FILES:
            if name.endswith('.txt'):
                check_file(AI / name)
            else:
                (Path(tmp) / name).replace(AI / name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', nargs='?', type=Path)
    archive = parser.parse_args().archive
    if archive:
        restore(archive)
    for filename in FILES:
        check_file(AI / filename)
    print('Offline AI files verified.')
