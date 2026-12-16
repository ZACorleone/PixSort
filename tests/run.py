"""Isolate each Qt test in a new process. Run from the repository root."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from PIL import Image, ImageDraw

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parent


def samples(folder):
    folder.mkdir()
    for n in range(6):
        size = (3200, 2000)
        image = Image.new('RGB',size,(25+33*n,60+8*n,155-17*n))
        draw = ImageDraw.Draw(image)
        for y in range(2000):
            draw.line((0,y,3199,y),fill=(25+30*n+y//55,50+y//15,160-17*n+y//25))
        x=420+440*n
        draw.ellipse((x-188,290,x+188,666), fill=(250,214,155))
        for j in range(4):
            y=730+305*j
            draw.polygon([(0,2000),*( (i,y+(i*31+71*n+155*j)%435) for i in range(0,3500,218) ),
                          (3200,2000)],fill=(78-13*j,99-18*j,120-20*j))
        # Fine texture across the focus area makes a blur comparison meaningful.
        for i in range(0,3200,12):
            draw.line((i,0,i,1999),fill=(110,127,147),width=2)
        image.save(folder / f'img{100+n}.jpg',quality=92)


def main():
    if sys.flags.optimize:
        raise RuntimeError('Run tests with assertions enabled')
    env = dict(os.environ, PYTHONUTF8='1', QT_QPA_PLATFORM='offscreen')
    env['PYTHONPATH']=os.pathsep.join([str(ROOT),env.get('PYTHONPATH','')]).rstrip(os.pathsep)
    failures=[]
    selected=[p for p in sorted(TESTS.glob('test_*.py')) if p.stem!='test_caption']
    if len(sys.argv)>1:
        selected=[p for p in selected if p.stem in sys.argv[1:]]
        if len(selected)!=len(set(sys.argv[1:])):raise ValueError('Unknown test name')
    with tempfile.TemporaryDirectory() as name:
        cwd=Path(name)
        for part in ('ai','brand'):(cwd/'build'/part).mkdir(parents=True)
        shutil.copyfile(ROOT/'landscape.png',cwd/'landscape.png')
        samples(cwd/'samples')
        for script in selected:
            print('Running',script.stem,flush=True)
            try:
                result=subprocess.run([sys.executable,str(script)],env=env,cwd=cwd,timeout=100)
                if result.returncode:failures.append(script.name)
            except subprocess.TimeoutExpired:
                failures.append(script.name+' (timeout)')
    print(f'{len(selected)-len(failures)}/{len(selected)} passed',*failures)
    return int(bool(failures))


if __name__=='__main__':
    sys.exit(main())
