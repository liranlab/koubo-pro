"""Local, frame-based 9:16 talking-head editor. Python 3.11 / FFmpeg with libass."""
from pathlib import Path
import argparse, subprocess as sp, wave, math, json, array, sys
from itertools import chain
F=30
R=48000
def run(*args):
    sp.run(['ffmpeg','-loglevel','error','-nostdin','-n',*map(str,args)],check=True)
def stamp(t,ass=False):
    n=100 if ass else 1000
    s,m=divmod(round(t*n),n)
    h,s=divmod(s,3600)
    mm,s=divmod(s,60)
    return f'{h}:{mm:02}:{s:02}.{m:02}' if ass else f'{h:02}:{mm:02}:{s:02},{m:03}'
def parse(path):
    edits=[]; cues=[]; accents=[];frames=0
    for raw in path.read_text(encoding='utf-8-sig').splitlines():
        line=raw.strip()
        if not line or line.startswith('#'):continue
        if line.startswith('@'):
            _,a,b=line.split()
            a,b=round(float(a)*F),round(float(b)*F)
            assert b>a>=0 and (not edits or a>=edits[-1][1]),line
            offset=(frames-a)/F
            edits.append((a,b,frames))
            frames+=b-a
        else:
            assert edits,line
            x=line.lstrip('! ').split(maxsplit=1)
            t=float(x[0])
            assert a/F-.02<=t<b/F+.02,line
            time=max(t+offset,edits[-1][2]/F)
            if line.startswith('!'):
                d,k,label=x[1].split(maxsplit=2)
                accents.append((time,time+float(d),k,label))
            else:
                assert not cues or time>cues[-1][0],line
                cues.append((time,x[1]))
    dur=frames/F
    captions=[(t,min(cues[i+1][0] if i+1<len(cues) else dur,t+3.8),txt) for i,(t,txt) in enumerate(cues)]
    return edits,captions,accents,dur
def subtitles(prefix,captions,accents,dur,font):
    prefix.with_suffix('.srt').write_text('\n'.join(f'{i}\n{stamp(a)} --> {stamp(b)}\n{txt}\n' for i,(a,b,txt) in enumerate(captions,1)),encoding='utf-8-sig')
    head=f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Voice,{font},76,&H00FFFFFF,&H00FFFFFF,&H0016100D,&H850E0C0B,-1,0,0,0,100,100,1,0,1,5,2,5,0,0,0,1
Style: Focus,{font},94,&H006CE5FF,&H00FFFFFF,&H00160F0B,&H70100C08,-1,0,0,0,100,100,2,0,1,6,4,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    def line(layer,a,b,style,tag,txt):
        return f'Dialogue: {layer},{stamp(a,True)},{stamp(min(b,dur),True)},{style},,0,0,0,,{{{tag}}}{txt}\n'
    for a,b,txt in captions:
        size=min(78,int(990/max(1,len(txt))))
        head+=line(0,a,b,'Voice',fr'\pos(540,1440)\fs{size}',txt)
    for a,b,k,txt in accents:
        head+=line(1,a,b,'Focus',r'\move(540,1320,540,1295,0,140)\fad(65,115)\fscx88\fscy88\t(0,130,\fscx105\fscy105)\t(130,235,\fscx100\fscy100)',txt)
    prefix.with_suffix('.ass').write_text(head,encoding='utf-8-sig')
def audio(src,prefix,edits,dur,*,voice_only=True):
    if not voice_only:raise ValueError('Only original audio is supported')
    # Each source interval and its picture contain exactly the same number of 30 fps frames.
    graph=[]
    for j,(a,b,_) in enumerate(edits):
        graph.append(f'[0:a]aresample={R},atrim=start_sample={a*1600}:end_sample={b*1600},asetpts=PTS-STARTPTS,afade=in:d=0.008,afade=out:st={(b-a)/F-.013:.6f}:d=0.012[a{j}]')
    graph.append(''.join(f'[a{i}]' for i in range(len(edits)))+f'concat=n={len(edits)}:v=0:a=1,highpass=f=70,loudnorm=I=-16:LRA=8:TP=-2.0,aresample=48000,apad,atrim=duration={dur:.7f}[vocal]')
    limiter='alimiter=limit=0.88:attack=4:release=65:level=false:latency=true[out]'
    if voice_only:
        graph[-1]=graph[-1].split(',apad,atrim=')[0]+',asetpts=N/SR/TB[vocal]'
        limiter=limiter[:-5]+f',asetpts=N/SR/TB,apad,atrim=end_sample={round(dur*R)}[out]'
    graph.append(('[vocal]' if voice_only else '[1:a]pan=stereo|c0=c0|c1=c0[fx];[vocal][fx]amix=inputs=2:duration=first:normalize=0,')+limiter)
    graphfile=Path(str(prefix)+'.audio.txt')
    graphfile.write_text(';\n'.join(graph),encoding='utf8')
    extra=[] if voice_only else ['-i',str(prefix)+'.sfx.wav']
    run('-vn','-i',src,*extra,'-/filter_complex',graphfile,'-map','[out]','-ac',2,'-ar',48000,str(prefix)+'.mix.wav')
