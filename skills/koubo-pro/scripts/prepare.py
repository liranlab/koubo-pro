"""Build timestamped listening copies and quiet-gap candidates for Codex."""
from pathlib import Path
import json, sys, subprocess as sp, argparse, math, wave, array
p=argparse.ArgumentParser()
p.add_argument('source',type=Path);p.add_argument('work',type=Path)
p.add_argument('--model',help='Existing local faster-whisper model directory')
args=p.parse_args()
src=args.source.resolve(); work=args.work.resolve()
work.mkdir(parents=True,exist_ok=True)
def ff(*cmd):
    sp.run(['ffmpeg','-v','error','-nostdin','-y',*map(str,cmd)],check=True)
info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(src)]))
(work/'probe.json').write_text(json.dumps(info,indent=2,ensure_ascii=False),encoding='utf8')
wav=work/'voice.wav'
ff('-i',src,'-map','0:a:0','-ac',1,'-ar',16000,wav)
with wave.open(str(wav),'rb') as w:
    length=w.getnframes()/16000
    db=[]
    while raw:=w.readframes(160):
        samples=array.array('h',raw)
        db.append(round(10*math.log10(max(1,sum(x*x for x in samples)/len(samples))/32768**2),2))
level=sorted(db)
threshold=min(-34,max(-56,level[len(db)//2]-14))
voiced=[i for i,x in enumerate(db) if x>=threshold]
gaps=[(a/100,b/100,round((b-a)/100,2)) for a,b in zip([-1]+voiced,voiced+[len(db)]) if b-a>=15]
(work/'gaps.tsv').write_text('start\tend\tseconds\n'+'\n'.join('\t'.join(map(str,row)) for row in gaps),encoding='utf-8')
# Proxy preserves the original audio timebase. No images from the original are included.
ff('-i',wav,'-f','lavfi','-i','color=s=160x284:r=2','-t',length,'-map','1:v','-map','0:a','-c:v','libx264','-preset','ultrafast','-c:a','aac','-b:a','80k',work/'listen.mp4')
print(f'{length:.3f} seconds, quiet threshold {threshold:.1f} dBFS, {len(gaps)} candidate gaps')
if args.model:
    from faster_whisper import WhisperModel
    model=WhisperModel(args.model,device='cpu',compute_type='int8',local_files_only=True)
    segments,_=model.transcribe(str(wav),language='zh',word_timestamps=True,vad_filter=False,condition_on_previous_text=False)
    words=[[round(t.start,3),round(t.end,3),t.word] for seg in segments for t in (seg.words or [])]
    (work/'words.json').write_text(json.dumps(words,ensure_ascii=False),encoding='utf8')
