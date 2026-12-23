"""Isolated installation, migration and recovery including the Qt restore action."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import app,storage,languages
from PySide6.QtCore import QTimer

with TemporaryDirectory() as name:
    root=Path(name)
    old=root/'选片数据'
    old.mkdir()
    with patch('sys.platform','darwin'), patch.object(Path,'home',return_value=root):
        mac=storage.locations(root)
        support=root/'Library'/'Application Support'/'PixSort'
        assert mac.root==support/'Data' and mac.backup==support/'Backup'
        assert mac.cache==root/'Library'/'Caches'/'PixSort'
    with patch('sys.platform','win32'):
        assert storage.locations(root).root==old
        (root/'install-language.txt').write_text('en')
        layout=storage.locations(root,root/'local')
    cat=b'{"data":{},"albums":["first"]}'
    (old/'catalog.json').write_bytes(cat)
    (old/'note.jpg').write_bytes(b'private')
    (old/'checks.json').write_text('{}')
    assert storage.migrate(layout)
    assert not (layout.root/'note.jpg').exists()
    assert not storage.migrate(layout)
    f=layout.root/'catalog.json'
    assert f.read_bytes()==cat
    saved=storage.backup(layout,'auto')
    assert saved.is_file() and not storage.backup(layout,'auto')
    f.write_bytes(cat.replace(b'first',b'new'))
    latest=f.read_bytes()
    (layout.root/'ratings.json').write_text('{}')
    (layout.root/'unrelated').write_text('other')
    previous=storage.restore(layout,saved)
    assert f.read_bytes()==cat and not (layout.root/'ratings.json').exists()
    assert (layout.root/'unrelated').read_text()=='other'
    # Simulate interrupted restore.
    (layout.root/'.restore-pending').write_text(previous.name)
    storage.recover(layout)
    assert f.read_bytes()==latest and (layout.root/'ratings.json').exists()
    before=storage.read_state(layout.root)
    original_apply=storage.apply
    def fail_once(folder,files):
        if files['catalog.json']==cat:
            f.write_bytes(b'partial')
            raise OSError('out of space')
        original_apply(folder,files)
    with patch.object(storage,'apply',side_effect=fail_once):
        try:storage.restore(layout,saved)
        except OSError:pass
        else:raise AssertionError
    assert storage.read_state(layout.root)==before
    damaged=storage.backup(layout)
    damaged.write_bytes(b'broken')
    try:storage.restore(layout,damaged)
    except OSError:pass
    else:raise AssertionError
    assert storage.read_state(layout.root)==before
    assert (old/'catalog.json').read_bytes()==cat
    q=app.init(layout.root,layout,root)
    assert languages.UI=='en' and app.CACHE==layout.cache
    seen=[]
    def second():
        w=next(w for w in q.topLevelWidgets() if isinstance(w,app.Main) and w.isVisible())
        seen.append(w.albums)
        w.close()
    def first():
        w=next(w for w in q.topLevelWidgets() if isinstance(w,app.Main) and w.isVisible())
        seen.append(w.albums)
        with patch.object(app.QInputDialog,'getItem',return_value=(saved.name,True)), \
             patch.object(app.QMessageBox,'question',return_value=app.QMessageBox.Yes):
            w.restore_backup()
        QTimer.singleShot(100,second)
    QTimer.singleShot(80,first)
    QTimer.singleShot(5000,q.quit)
    assert app.launch(layout.root,layout=layout,home=root)==0 and seen==[['new'],['first']],seen
    assert not (layout.root/'session.lock').exists()
    for day in range(1,10):
        (layout.backup/f'auto-200101{day:02d}-000000000000.zip').write_bytes(saved.read_bytes())
    saved.rename(layout.backup/'auto-20010110-000000000000.zip')
    storage.backup(layout,'auto')
    assert len(list(layout.backup.glob('auto-*.zip')))==7 and damaged.exists()
    assert previous.exists()
    print('PASS migration, language, portable, automatic/manual backup, rollback, live restore')
