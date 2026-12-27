"""Local appearance estimates for fixed-camera close-ups, before grading."""
import json,math,statistics as stats,subprocess as sp
from pathlib import Path

MODES=('auto','bare','light','full','off')
LABELS=dict(bare='素颜',light='淡妆',full='精致妆容',off='关闭美颜')
W,H=540,960
N=W*H
FF=['ffmpeg','-nostdin','-v','error','-xerror']
def q(values,f=.5):
    a=sorted(values)
    return a[round((len(a)-1)*f)]
def times(ed):
    length=sum(b-a for a,b,_ in ed)
    count=min(13,max(7,math.ceil(length/300)),length)
    for i in range(count):
        at=int((i+.5)*length/count)
        start,end,offset=next(e for e in ed if e[2]<=at<e[2]+e[1]-e[0])
        yield round((start+at-offset)/30,5)

def features(frame,mark):
    ex,ey,r,nx,ny,span,score,ns=mark
    if not (73<=ex<=197 and 99<=ey<=216 and score>=122 and ns>=34 and abs(r)<=.14
            and 55<=span<=78 and 28<=ny-ey<=56 and abs(nx-ex)<=17):
        return None
    scale=min(1.10,max(.91,.38+span/108))
    yaw=nx-ex+(ny-ey)*r
    def zone(x,y,w,h):
        rows=[]
        for j in range(y-h,y+h+1):
            for i in range(x-w,x+w+1):
                a=round(ex+(i-r*j)*scale+yaw*max(0,min(j/39,1)))
                b=round(ey+(j+r*i)*scale)
                if not(4<=a<266 and 4<=b<476):continue
                p=2*b*W+2*a
                uv=b*270+a
                rows.append((frame[p],frame[N+uv],frame[N+N//4+uv],p))
        return rows
    cheeks=[zone(x,25,10,7) for x in (-32,32)]
    forehead=zone(0,-39,16,7)
    face=forehead+cheeks[0]+cheeks[1]
    Y,U,V=[q(t[k] for t in face) for k in range(3)]
    if Y<65 or V<127 or U>140:return None
    lip=zone(0,round((ny-ey)/scale)+29,16,13)
    lids=zone(-31,-8,10,4)+zone(31,-8,10,4)
    under=zone(-31,11,10,3)+zone(31,11,10,3)
    def local(p,d):
        return (frame[p-d]+frame[p+d]+frame[p-W*d]+frame[p+W*d])/4
    detail=[abs(y-local(p,2)) for y,u,v,p in face]
    shadows=[local(p,9)-y for y,u,v,p in zone(-39,50,9,14)+zone(39,50,9,14)]
    pale=[]
    for j in range(300,448,6):
        for i in range(20,250,7):
            a=j*270+i
            cb,cr=frame[N+a],frame[N+N//4+a]
            if 155<frame[2*j*W+2*i]<231 and abs(cb-128)+abs(cr-128)<22:
                pale.append(cr-cb)
    cheekY=[q(t[0] for t in c) for c in cheeks]
    vals=dict(luma=Y,highlight=q((t[0] for t in face),.95),skin_cb=U,skin_cr=V,
              side_light=abs(cheekY[0]-cheekY[1]),cast=q(pale) if len(pale)>=25 else None,
              texture=q(detail,.80),blemish=q(shadows,.96),under_eye=stats.mean(cheekY)-q(t[0] for t in under),
              lip=q((t[2] for t in lip),.9)-V,lid=Y-q((t[0] for t in lids),.35),
              shadow=q((t[2] for t in lids),.7)-V,
              blush=stats.mean(q(t[2] for t in c) for c in cheeks)-q(t[2] for t in forehead))
    return {k:None if v is None else round(v,2) for k,v in vals.items()}

def measure(src,ed,tracker):
    samples=[]
    for t in times(ed):
        frame=sp.check_output(FF+['-ss',str(t),'-threads','4','-i',src,'-an','-frames:v','1',
             '-vf','scale=540:960:flags=area:out_color_matrix=bt709:out_range=tv,format=yuv420p','-f','rawvideo','pipe:1'])
        if len(frame)==N*3//2:samples.append((t,frame))
    if not samples:return []
    # Keep exact source samples for human review before the final render.
    cols=min(4,len(samples))
    rows=math.ceil(len(samples)/cols)
    sp.run(FF+['-n','-f','rawvideo','-pix_fmt','yuv420p','-s','540x960','-i','pipe:0',
        '-vf',f'scale=216:384:in_color_matrix=bt709:out_color_matrix=bt601,tile={cols}x{rows}',
        '-frames:v','1','-q:v','2','look.jpg'],input=b''.join(f for _,f in samples),check=True)
    small=sp.check_output(FF+['-f','rawvideo','-pix_fmt','yuv420p','-s','540x960','-i','pipe:0',
        '-vf','scale=270:480:flags=area,format=gray','-f','rawvideo','pipe:1'],input=b''.join(f for _,f in samples))
    marks=sp.check_output([tracker,'--fresh'],input=small).decode().splitlines()
    if len(marks)!=len(samples):raise ValueError('抽帧和跟踪数量不符')
    return [dict(second=t,values=features(f,list(map(float,row.split())))) for (t,f),row in zip(samples,marks)]

# Ratios relative to the approved V6 look, stored as a single choice per take.
PRESETS={
    'bare': (1.,1.,1.,1.,1.),
    'light':(.5,1.,.6,.5,.50),
    'full': (.2,.8,.3,.2,.18),
    'off': (0.,0.,0.,0.,0.),
}
KEYS=('white','slim','spot','smooth','tone')
def evidence(v):
    # Compare neighbouring areas. A red lip alone never establishes a full look.
    return (int(v['lip']>=19)+int(v['lip']>=27),
            int(v['lid']>=34 or v['shadow']>=5)+int(v['lid']>=47 or v['shadow']>=9),
            int(v['blush']>=4)+int(v['blush']>=8))
def decide(samples,requested='auto',prebeautified='auto'):
    rows=[s['values'] for s in samples if s['values']]
    med={}
    if rows:
        for k in rows[0]:
            vals=[r[k] for r in rows if r[k] is not None]
            med[k]=stats.median(vals) if vals else None
    reasons=[]
    def note(s):reasons.append(s)
    enough=len(rows)>=max(4,math.ceil(.55*len(samples)))
    if not enough:
        inferred='off'
        note('可用人脸样本不足，停用美颜，检查构图和遮挡')
    else:
        lip,eye,cheek=evidence(med)
        votes=[sum(evidence(r)) for r in rows]
        high=sum(n>=3 for n in votes)/len(rows)
        low=sum(n==0 for n in votes)/len(rows)
        if sum(bool(x) for x in (lip,eye,cheek))>=2 and high>=.6:
            inferred='full'
            note('多个区域持续有明显妆色，优先保留眼妆和唇色')
        elif (low>=.75 and not (lip or eye or cheek) and 110<=med['luma']<=180
              and med['side_light']<19 and med['texture']>=1 and med['highlight']<201):
            inferred='bare'
            note('未见多处明显妆色，建议素颜档')
        else:
            inferred='light'
            note('只有局部妆色或光线干扰，按淡妆保护')
        if max(r['luma'] for r in rows)-min(r['luma'] for r in rows)>38 or (high>.20 and low>.20):
            inferred='full'
            note('抽样差异较大，使用较低强度并人工复核')
    mode=inferred if requested=='auto' or not enough else requested
    if requested!='auto' and enough:note('使用指定档位')
    w,s,p,g,c=PRESETS[mode]
    suspect=bool(enough and med['texture']<=.75 and med['blemish']<4.5 and med['lid']>=15)
    protect=prebeautified=='yes' or (prebeautified=='auto' and suspect)
    if suspect:note('细节偏少，可能已有美颜，也可能来自压缩或柔焦')
    if mode!='off':
        if protect:
            s=g=0.
            w=min(w,.15);p=min(p,.20);c=min(c,.16)
            note('保护已有美颜，关闭二次磨皮和瘦脸')
        if enough:
            if med['luma']>=175 or med['highlight']>=202:
                w*=.4;c*=.5
                note('肤色已亮，减弱提亮和调色')
            if med['highlight']>=218:
                w=c=0.
                note('高光接近过曝，关闭提亮和调色')
            if med['luma']<105 or med['side_light']>=22:
                w*=.6;g*=.6;p*=.7
                note('光线不足或左右光差大，减弱皮肤处理')
            if med['cast'] is not None and (med['cast']<0 or med['cast']>13):
                c*=.35
                note('明亮低饱和区域偏色，减弱固定色调')
            if med['blemish']<3.25:
                p*=.5
                note('脸颊局部反差小，降低祛痘强度')
            if med['under_eye']>26:
                note('眼下阴影明显，保留眼妆与眼下结构，核实光线')
    levels=dict(zip(KEYS,[round(v,4) for v in (w,s,p,g,c)]))
    return dict(requested=requested,prebeautified=prebeautified,possible_filter=suspect,
                inferred=inferred,mode=mode,label=LABELS[mode],levels=levels,notes=reasons,
                valid=len(rows),attempted=len(samples),median=med,samples=samples)

def analyze(src,ed,tracker,mode,prior):
    result=decide(measure(src,ed,tracker),mode,prior)
    Path('look.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    print('画面预检',result['label'],result['levels'], '，'.join(result['notes']),flush=True)
    return result


