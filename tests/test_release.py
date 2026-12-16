"""Release metadata, corrupt preferences and failed catalog writes."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import app
import languages
from ratings import Ratings
from version import VERSION, COPYRIGHT


with TemporaryDirectory() as tmp:
    folder=Path(tmp)
    root=folder/'data'
    (folder/'install-language.txt').write_bytes(b'\xff')
    qt=app.init(root)
    assert languages.UI==languages.FILES=='zh'
    assert qt.applicationVersion()==VERSION
    w=app.Main()
    try:
        with patch('app.notice') as message:
            w.about()
            assert VERSION in message.call_args.args[2] and COPYRIGHT in message.call_args.args[2]
        for code in ('zh','en'):
            languages.configure(qt,code,code)
            def check_dialog():
                d=qt.activeModalWidget()
                tabs=d.findChild(app.QTabWidget)
                assert tabs.count()==4
                assert all(tabs.widget(i).toPlainText() for i in range(tabs.count()))
                d.accept()
            app.QTimer.singleShot(10,check_dialog)
            w.documents()
        languages.configure(qt,'zh','zh')
        w.data={'sample':{'path':'sample','hash':'abc'}}
        w.marked={'sample':'abc'}
        w.save()
        w.save_checks()
        before=app.STATE.read_bytes(),w.draft.read_bytes()
        with patch.object(app.QMessageBox,'question',return_value=app.QMessageBox.Yes), \
             patch('app.write_catalog',side_effect=OSError('full')),patch('app.notice') as warning:
            w.clear_session()
            warning.assert_called_once()
        assert w.data['sample']['hash']=='abc' and w.marked=={'sample':'abc'}
        assert (app.STATE.read_bytes(),w.draft.read_bytes())==before
        with patch.object(app.QMessageBox,'question',return_value=app.QMessageBox.Yes):
            w.clear_session()
        assert w.data==w.marked=={} and w.draft.read_text('utf8')=='{}'
    finally:
        w.close()
    for broken in (b'\xff',b'{',b'[]',b'{"k": 11}'):
        path=root/'ratings.json'
        path.write_bytes(broken)
        stars=Ratings(root)
        assert stars.damaged
        try:
            stars.set(dict(path='x',hash='abc'),3)
        except OSError:
            pass
        else:
            raise AssertionError('Damaged file was writable')
        assert path.read_bytes()==broken
    languages.save(qt,root,'en','zh')
    languages.load(qt,root)
    assert languages.tr('关于择影')=='About PixSort' and languages.FILES=='zh'
    print('PASS version, about, language, catalog rollback, damaged ratings')
