"""Render a clean vertical master for the warm portrait profile."""
from edit import *
src,plan,work=map(lambda x:Path(x).resolve(),sys.argv[1:4])
ed,caps,fx,dur=parse(plan)
work.mkdir(exist_ok=True,parents=True)
keep='+'.join(f'between(n,{a},{b-1})' for a,b,_ in ed)
grade="format=yuv420p,guided=radius=5:eps=0.00135:mode=fast:sub=2:planes=1,unsharp=5:5:0.46:5:5:0,eq=contrast=1.105:brightness=0.017:saturation=1.06,colorbalance=rm=0.025:gm=-0.008:bm=0.072:bh=0.026:rh=0.004:bs=0.016,format=yuv420p"
if len(sys.argv)>4:
    levels=json.loads(Path(sys.argv[4]).read_text(encoding='utf8'))['levels']
    g,c=levels['smooth'],levels['tone']
    if not (0<=g<=1 and 0<=c<=1):raise ValueError('无效调色参数')
    if g!=1 or c!=1:
        detail=grade.split('format=yuv420p,',1)[1].split(',eq=')[0]
        grade='format=yuv420p'
        if g:
            grade+=f',split=2[base][tmp];[tmp]{detail}[filtered];[base][filtered]blend=all_expr=A*(1-{g})+B*{g}'
        if c:
            grade+=(f',eq=contrast={1+.105*c:.6f}:brightness={.017*c:.6f}:saturation={1+.06*c:.6f}'
                    f',colorbalance=rm={.025*c:.6f}:gm={-.008*c:.6f}:bm={.072*c:.6f}:bh={.026*c:.6f}:rh={.004*c:.6f}:bs={.016*c:.6f},format=yuv420p')
graph="fps=30,select='"+keep+"',setpts=N/(30*TB),scale=1080:1920:flags=lanczos,setsar=1,"+grade
(work/'grade.txt').write_text(graph)
run('-i',src,'-an','-vf',graph,'-threads',8,'-c:v','libx264','-preset','veryfast','-crf',14,'-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-progress',work/'plate.log',work/'plate.mp4')
