def check(base,window):
    import rawpy
    from pathlib import Path
    import engine as E
    from PIL import Image
    E.enable_heif()
    landscape=Path(__file__).resolve().with_name('landscape.png')
    sample=base/'sample.jpg'
    with Image.open(landscape) as im:
        im.convert('RGB').resize((960,640)).save(sample,quality=93)
    import localvision as V,semantics as S
    if V.LITE:
        with V.Session() as session:
            result=E.inspect(sample,None,vision=session)
            assert not result.get('ai') and session.process is None and not session.error
    else:
        with V.Session() as session:
            sample_ai=E.inspect(landscape,None,vision=session)
            assert sample_ai.get('ai'),session.error
            assert S.genre(sample_ai)!='待确认',str(sample_ai['ai'])
            worker=session.process
            known={}
            copy=base/'duplicate.jpg'
            copy.write_bytes(sample.read_bytes())
            first=E.inspect(sample,None,known,vision=session,defer=True)
            duplicate=E.inspect(copy,None,known,vision=session,defer=True)
            last=E.inspect(landscape,None,known,vision=session,defer=True)
            session.flush()
            E.group([first,duplicate,last])
            assert first['ai']==duplicate['ai'] and first['score']==duplicate['score']
            assert last['ai']==sample_ai['ai'] and not session.error
        assert worker.poll()==0
        assert not hasattr(window,'rules') and not hasattr(window,'series') and 'body' in sample_ai['ai']
    pics=[]
    with Image.open(sample) as im:
        for ext in ('jpg','png','tiff','webp','heic','avif','bmp'):
            f=base/('样片.'+ext)
            if ext=='heic':
                f.write_bytes((landscape.parent/'tests/fixtures/sample.heic').read_bytes())
            else:im.resize((480,320)).save(f)
            pics.append(E.inspect(f,base/'thumbs'))
    groups=E.group(pics)
    assert all(not i['best'] or i['score']>=80 for i in pics)
    groups=E.group(pics,minimum=0)
    assert len(groups)==1 and sum(i['best'] for i in pics)==3
    pics[0]['album']='样片'
    assert E.digest(E.export(pics[0],base/'out'))==pics[0]['hash']

    import ratings
    from PySide6.QtCore import Qt,QPointF,QEvent
    from PySide6.QtGui import QMouseEvent
    from PySide6.QtWidgets import QApplication
    window.data={i['path']:i for i in pics}
    window.goto(1)
    QApplication.processEvents()
    window.format_filter.setCurrentIndex(window.format_filter.findData('JPG'))
    assert window.grid.count()==1
    window.format_filter.setCurrentIndex(0)
    window.strictness.setValue(0)
    assert window.cap.count()==8 and not window.include_copies.isChecked()
    for cap in range(1,9):
        window.cap.setCurrentIndex(window.cap.findData(cap))
        expected=0 if cap==1 and groups[0][0].get('tied') else min(cap,len(pics))
        assert sum(i['best'] for i in pics)==expected
    window.strictness.setValue(100)
    assert not any(i['best'] for i in pics)
    window.strictness.setValue(84)
    window.cap.setCurrentIndex(window.cap.findData(3))
    grid=window.grid
    it=grid.item(0)
    item=window.data[it.data(Qt.UserRole)]
    area=ratings.card_area(grid.visualItemRect(it))
    for level in (1,10,7,0):
        pos=QPointF(area.left()+12*level-6 if level else area.right()-10,area.center().y())
        event=QMouseEvent(QEvent.MouseButtonPress,pos,pos,Qt.LeftButton,Qt.LeftButton,Qt.NoModifier)
        QApplication.sendEvent(grid.viewport(),event)
        assert ratings.Ratings(base).get(item)==level and not it.isSelected()
    from viewer import Viewer,decode
    from PySide6.QtCore import QSize
    import time
    for i in pics:
        frame=decode(i['path'],QSize(320,240),True)
        assert frame[0].size()==QSize(480,320),i['path']
    v=Viewer()
    v.resize(320,240)
    v.show()
    v.open(pics[0])
    for native in (False,True):
        v.change(native)
        deadline=time.monotonic()+6
        while not v.frame and time.monotonic()<deadline:
            QApplication.processEvents()
            time.sleep(.01)
        expected=480 if native else min(480,v.bounds().width())
        assert v.frame and v.frame[0].width()==expected,(v.bounds(),native,expected,v.frame[0].size() if v.frame else getattr(v.decoder,'error','timeout'))
    original=v.frame[0].cacheKey()
    for n in (.125,.375,.995,1.,1.27,8.):
        v.zoom_to(n)
        QApplication.processEvents()
        assert abs(v.scale()-n)<1e-6 and not v.busy and v.frame[0].cacheKey()==original
        assert v.target(v.frame[0]).width()==round(480*n)
    v.clear()
    v.close()
    assert not list((base/'thumbs').iterdir())


    from tones import Histogram,measure
    from PySide6.QtGui import QImage,QColor
    img=QImage(3,1,QImage.Format_RGB888)
    img.setPixelColor(0,0,QColor(0,2,2))
    img.setPixelColor(1,0,QColor(9,255,255))
    img.setPixelColor(2,0,QColor(128,128,128))
    stats=measure(img)
    assert stats['ends']==[1,1] and stats['bins'][3][128]==1
    chart=Histogram()
    chart.resize(294,225)
    chart.set_stats(stats)
    assert chart.plot.edge(0)==(1,1) and chart.plot.edge(1)==(1,6)
    for name in ('RGB','亮度','R','G','B'):
        chart.buttons[name].click()
        assert chart.plot.mode==name and not chart.grab().isNull()
    chart.close()
    from shooting import extract,CaptureInfo
    from PIL.TiffImagePlugin import IFDRational
    meta=Image.Exif()
    meta[271]='Brand'
    meta[272]='Camera'
    meta[34665]={42036:'50mm Prime',33437:IFDRational(28,10),33434:IFDRational(1,250),34855:400,37386:IFDRational(50)}
    tagged=base/'exif-test.jpg'
    Image.new('RGB',(10,10)).save(tagged,exif=meta)
    fields=extract(tagged)
    assert fields==('Brand Camera','50mm Prime','50 mm','400','f/2.8','1/250 s'),fields
    from PySide6.QtGui import QFontDatabase
    if QApplication.platformName()=='offscreen':QFontDatabase.addApplicationFont('C:/Windows/Fonts/msyh.ttc')
    panel=CaptureInfo()
    panel.resize(294,125)
    panel.show()
    QApplication.processEvents()
    panel.display(fields)
    assert tuple(f.text() for f in panel.fields)==fields
    panel.display(extract(pics[0]['path']))
    assert not any(panel.values)
    panel.close()

    from PySide6.QtGui import QPixmapCache
    # Hidden windows need an explicit paint to request lazy thumbnails.
    grid.scrollToItem(grid.item(0))
    grid.viewport().grab()
    until=time.monotonic()+8
    while time.monotonic()<until:
        QApplication.processEvents()
        if QPixmapCache.find(item['hash']) is not None:break
        time.sleep(.005)
    assert QPixmapCache.find(item['hash']) is not None
    grid.item(0).setSelected(True)
    window.rate(item['path'],9)
    window.stars_filter.setCurrentIndex(window.stars_filter.findData(9))
    assert grid.count()==1 and grid.item(0).isSelected()
    window.search.setText('no-files-match')
    assert not grid.count() and len(window.selected())==1
    window.filter.setCurrentIndex(5)
    assert grid.count()==1 and grid.item(0).isSelected()
    window.clear_checks()
    assert not window.selected() and not grid.count()


    import library as L, assessment as R
    assert R.WEIGHTS==(20,20,15,15,15,15)
    assert all(len(i['parts'])==6 and i['score']==sum(i['parts']) for i in pics)
    window.filter.setCurrentIndex(0)
    window.sort_by.setCurrentIndex(1)
    assert grid.count()==7
    grid.item(0).setSelected(True)
    target=window.selected()[0]
    window.sort_by.setCurrentIndex(2)
    assert len(window.selected())==1
    chooser=L.Destinations(window,[target],True)
    for name in ('样片','交付'):
        chooser.entry.setText(name);chooser.create()
    assert chooser.chosen()==['样片','交付']
    window.collect(chooser.chosen(),chooser.albums)
    chooser.close()
    assert window.sidebar.item(0).text().startswith(L.ALL)
    assert L.members(window.data[target['path']])==['样片','交付']
    window.sidebar.setCurrentRow(3)
    assert grid.count()==1 and window.delete.isEnabled()
    record=window.data[target['path']]
    assert len(L.export_plan([record],None))==2
    A=R
    import judging as J
    assert A.grade([3,2,4,3,4,2])==(295,295)
    assert A.grade([2,2,4,4,4,None])==(260,320)
    window.set_score(record,dict(levels=[4]*6,status='合格',reasons=['样片']*6,types=[0]*6))
    assert window.data[target['path']]['score']==100
    assert window.data[target['path']]['score_units']==400
    window.set_score(record,dict(levels=[2,2,4,4,4,None],status='合格'))
    result=window.data[target['path']]
    assert result['score'] is None and result['range_units']==[260,320] and not result['best']
    window.set_score(record,dict(levels=[4]*6,status='待核验'))
    assert not window.data[target['path']]['best']
