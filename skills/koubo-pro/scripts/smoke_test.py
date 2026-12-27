"""Offline end-to-end check with a generated test pattern. No user footage needed."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess as sp
import sys,json

HERE=Path(__file__).resolve().parent
PY=[sys.executable,'-B','-X','utf8']

def run(*args):
    sp.run(list(map(str,args)),check=True)

def main():
    studio=PY+[HERE/'studio.py']
    run(*studio,'doctor')
    with TemporaryDirectory(prefix='koubo_') as tmp:
        d=Path(tmp)
        source=d/'sample.mp4'
        plan=d/'plan.txt'
        run('ffmpeg','-v','error','-nostdin','-n','-f','lavfi','-i','color=c=navy:s=360x640:d=4:r=30',
            '-f','lavfi','-i','sine=frequency=440:sample_rate=48000:duration=4',
            '-af',"volume=0:enable='between(t,1.2,2.4)'",'-c:a','aac','-c:v','libx264',source)
        plan.write_text('@ 0 1.3\n0 原声与字幕\n@ 2.3 4\n2.3 保留自然的停顿和换气\n',encoding='utf8')
        run(*studio,'prepare',source,d/'pre')
        assert len((d/'pre/pause.tsv').read_text(encoding='utf-8-sig').splitlines())>1
        run(*studio,'check',source,plan)
        run(*studio,'build',source,plan,d/'out')
        assert json.loads((d/'out/look.json').read_text(encoding='utf8'))['mode']=='off'
        assert json.loads((d/'out/review.json').read_text(encoding='utf8'))['frames']==90
        run(*PY,HERE/'deliver.py',d/'out',d/'delivery','demo')
        assert len(list((d/'delivery').glob('*.mp4')))==3
        print('PASS: synthetic clip, silence detection, captions, 90/75 frames, no face, delivery')

if __name__=='__main__':
    main()
