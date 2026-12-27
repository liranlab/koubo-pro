"""单人竖屏剪辑。每次建立独立工程，默认无包装。"""
from pathlib import Path
import argparse,hashlib,json,math,os,re,shutil,statistics,subprocess as sp,sys
from edit import parse,audio,subtitles
import look
HERE=Path(__file__).resolve().parent
DB=Path(os.environ['KOUBO_DBS_SKILLS']).resolve() if os.getenv('KOUBO_DBS_SKILLS') else None
PAUSE=HERE/'vendor/dbs-video-pause/scripts/cut.py'
FONT=os.getenv('KOUBO_FONT','Microsoft YaHei')
CSC=Path(os.getenv('WINDIR','C:/Windows'))/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
PY=[sys.executable,'-B','-X','utf8']
FF=['ffmpeg','-nostdin','-n','-xerror','-v','error']
MODULES='script-flow video-pause video-navigation video-info-overlay title-cover-intro content-risk-check social-data'.split()
def check(condition,message):
    if not condition:raise ValueError(message)
def dump(name,data):
    Path(name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
def probe(f):
    data=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',f]))['streams']
    v=[s for s in data if s['codec_type']=='video']
    a=[s for s in data if s['codec_type']=='audio']
    check(len(v)==len(a)==1 and a[0]['channels']<=2,'需先明确主画面和单声道或双声道原声')
    return v[0],a[0]
def inspect(src):
    v,a=probe(src)
    w,h=v['width'],v['height']
    if any(abs(s.get('rotation',0))%180==90 for s in v.get('side_data_list',[])):w,h=h,w
    check(abs(w/h-9/16)<.003 and v.get('color_transfer') not in ('arib-std-b67','smpte2084'),'当前配置只接受 9:16 SDR')
    check(abs(float(v.get('start_time',0)))<=.034 and abs(float(a.get('start_time',0)))<=.034,'先将音画起点对齐再导入')
    return dict(path=str(src),size=src.stat().st_size,mtime=src.stat().st_mtime_ns,duration=float(v['duration']))
def doctor():
    check(PAUSE.is_file(),'未找到随包提供的气口检测脚本')
    print('字幕字体',FONT,'请确认本机已安装并有使用权限')
    if DB:
        for name in MODULES:
            print(name,'found' if (DB/('dbs-'+name)/'SKILL.md').is_file() else 'optional / missing')
    check(CSC.is_file() and shutil.which('ffprobe'),'检查 .NET Framework 和 ffprobe')
    filters=sp.check_output(['ffmpeg','-hide_banner','-filters'],text=True,errors='replace')
    check('libx264' in sp.check_output(['ffmpeg','-hide_banner','-encoders'],text=True,errors='replace'),'缺少 libx264')
    for key in ('ass','rubberband','guided','loudnorm','colorbalance','blend'):
        check(' '+key+' ' in filters,'缺少 '+key)
    print('Windows / FFmpeg OK')
def prepare(src,model):
    sp.run(PY+[HERE/'prepare.py',src,'.']+(['--model',model] if model else []),check=True)
    # 仅供 DB 检测。视频轨从零开始，音频按原时间轴保留，不编码进成片。
    duration=inspect(src)['duration']
    sp.run(FF+['-f','lavfi','-i','color=s=90x160:r=30','-i',src,'-map','0:v','-map','1:a:0','-t',str(duration),'-c:v','libx264','-preset','ultrafast','-af','aresample=48000:async=1:first_pts=0','-c:a','alac','pause_proxy.mp4'],check=True)
    rows=['方案dB\t原片起点秒\t原片终点秒\t建议删除秒']
    for db in (-35,-40):
        report=sp.run(PY+[PAUSE,'pause_proxy.mp4','unused.mp4','--dry-run','--db',str(db)],capture_output=True)
        if not report.stdout.strip():
            raise RuntimeError(report.stderr.decode('utf8','replace'))
        data=json.loads(report.stdout.splitlines()[0])
        if report.returncode:
            data['warning']=report.stderr.decode('utf8','replace').strip()
            print('电平或时长异常，舍弃此档删点',db,data['warning'])
        dump(f'pause{db}.json',data)
        if report.returncode:continue
        rate=data['fps']
        rows.extend(f'{db}\t{a/rate:.3f}\t{b/rate:.3f}\t{(b-a)/rate:.3f}' for a,b in data['cuts'])
    Path('pause.tsv').write_text('\n'.join(rows),encoding='utf-8-sig')
def timeline(plan,duration):
    check(__debug__,'请禁用 Python 的 -O 模式')
    ed,caps,effects,dur=parse(plan)
    check(ed and caps and ed[-1][1]<=round(duration*30),'缺少剪口、字幕或超出原片')
    for a,b,t in caps:
        check(b-a>=.02 and not re.search(r'[{}\\]',t) and len(t)<=14,'检查字幕长度或时码 '+t)
    return ed,caps,dur,len(effects)
def make_subs(caps,dur):
    for stem,speed in [('normal',1),('fast',1.2)]:
        n=round(dur*30/speed)
        cues=[(a/speed,min(b/speed,n/30),t) for a,b,t in caps]
        check(all(b-a>=.01 for a,b,_ in cues),'末句短于一帧，请微调末尾')
        check(FONT.strip() and not re.search(r'[,\r\n]',FONT),'字体名称无效')
        subtitles(Path(stem),cues,[],n/30,FONT)
        f=Path(stem+'.ass')
        ass=f.read_text(encoding='utf-8-sig')
        ass=re.sub(r'^Style: Focus,.*\n','',ass,flags=re.M)
        ass=ass.replace('&H0016100D','&H00000000').replace('100,100,1,0,1,5,2','100,100,0,0,1,4.3,0').replace('540,1440','540,1442')
        ass=re.sub(r'\\fs\d+',r'\\fs92',ass)
        sizes=iter(min(92,980//len(txt)) for _,_,txt in cues)
        ass=re.sub(r'\\fs92',lambda m:r'\fs'+str(next(sizes)),ass)
        check(ass.count(r'\pos(540,1442)\fs')==len(cues) and '4.3,0,5' in ass,'字幕基准变化')
        f.write_text(ass,encoding='utf8')
    dump('editorial.json',[dict(start=a,end=b,line=t,review=bool(re.search(r'\d|保证|承诺|一定|绝对|百分之',t))) for a,b,t in caps])
def runpipe(first,second,out=None):
    dec=sp.Popen(first,stdout=sp.PIPE)
    try:
        res=sp.Popen(second,stdin=dec.stdout,stdout=out)
    finally:dec.stdout.close()
    check(not res.wait() and not dec.wait(),'管道异常')
def compile_filter(name):
    sp.run([CSC,'/nologo','/optimize+','/out:'+name+'.exe',HERE/(name+'.cs')],check=True)
def assess(src,ed,args):
    compile_filter('Track')
    return look.analyze(src,ed,Path('Track.exe').resolve(),args.makeup,args.prebeautified)
def tracking(ed,n):
    compile_filter('NaturalV6')
    with open('landmarks.txt','wb') as f:
        runpipe(FF+['-i','plate.mp4','-vf','scale=270:480:flags=area,format=gray','-f','rawvideo','pipe:1'],[Path('Track.exe').resolve(),'--fresh'],f)
    data=[list(map(float,line.split())) for line in Path('landmarks.txt').read_text().splitlines()]
    check(len(data)==n,'跟踪帧数错误')
    cuts=[e[-1] for e in ed]+[n]
    flagged=[];repaired=[]
    with open('tracking.txt','w') as f:
        for first,last in zip(cuts,cuts[1:]):
            def at(i):return data[max(first,min(last-1,i))]
            def med(i,k):return statistics.median(at(i+d)[k] for d in range(-2,3))
            def avg(i,k,w=3,limit=4):
                num=den=0
                for j in range(i-w,i+w+1):
                    m=med(j,k)
                    v=m+max(-limit,min(limit,at(j)[k]-m))
                    weight=math.exp(-((j-i)/(w*.62))**2)
                    num+=v*weight
                    den+=weight
                return num/den
            bad=set()
            # Repair brief excursions only when both anchors of the same take agree.
            for i in range(first+1,last):
                prev=at(i-1)
                if prev[6]<120 or (abs(prev[0]-at(i)[0])<=11 and abs(prev[1]-at(i)[1])<=12):continue
                end=next((j for j in range(i+1,min(last,i+13)) if at(j)[6]>=120
                          and abs(at(j)[0]-prev[0])<10 and abs(at(j)[1]-prev[1])<10),None)
                if end is None:continue
                for j in range(i,end):
                    weight=(j-i+1)/(end-i+1)
                    data[j]=[a+(b-a)*weight for a,b in zip(prev,at(end))]
                    repaired.append(j)
            for i in range(first,last):
                x,y,r,u,v,b,q,s=at(i)
                if not (73<=x<=197 and 99<=y<=216 and q>=120 and s>=30 and abs(r)<=.17 and 55<=b<=78 and 28<=v-y<=56 and abs(u-x)<=22) or (i>first and (abs(x-at(i-1)[0])>11 or abs(y-at(i-1)[1])>12)):
                    bad.add(i)
            flagged.extend(sorted(bad))
            for i in range(first,last):
                fade=min([abs(i-j) for j in range(i-7,i+8) if j in bad]+[7])/7
                if not fade:
                    print('0 0 0 0 0 1 0',file=f)
                    continue
                x=avg(i,0)
                ny=avg(i,4)
                dist=max(36,min(47,ny-avg(i,1)))
                roll=avg(i,2,5,.02)
                scale=min(1.1,max(.91,.38+avg(i,5,7)/108))
                yaw=max(-16,min(16,avg(i,3,4,2)-x+dist*roll))
                values=(x,ny-dist,roll,yaw,dist,scale,fade)
                if not (68<=x<=202 and 94<=ny-dist<=221):
                    flagged.append(i)
                    values=(0,0,0,0,0,1,0)
                print(*(round(v,5) for v in values),file=f)
    dump('tracking_review.json',dict(frames=n,skip_frames=sorted(flagged),interpolated=repaired,ratio=len(flagged)/n))
    print('未施加人脸效果的帧数',len(flagged),'/',n,flush=True)

def render(n,levels):
    for key,frames in [('normal',n),('fast',round(n/1.2))]:
        if key=='fast':
            sp.run(FF+['-i','normal.mix.wav','-af',f'rubberband=tempo=1.2:pitch=1.0:transients=crisp:window=short,apad,atrim=end_sample={frames*1600},alimiter=limit=0.88:level=0:latency=1','-ar','48000','fast.mix.wav'],check=True)
    m=round(n/1.2)
    graph=f'[0:v]split[a][b];[a]ass=normal.ass[v0];[b]settb=1/90000,setpts=N*2500,fps=30,tpad=stop_mode=clone:stop=1,trim=end_frame={m},ass=fast.ass[v1]'
    src=sp.Popen(FF+['-threads','4','-i','plate.mp4','-pix_fmt','yuv420p','-f','rawvideo','pipe:1'],stdout=sp.PIPE)
    settings=[str(levels[k]) for k in ('white','slim','spot','tone')]
    beauty=sp.Popen([Path('NaturalV6.exe').resolve(),'--tracking','tracking.txt',*settings],stdin=src.stdout,stdout=sp.PIPE)
    src.stdout.close()
    cmd=FF+['-progress','progress.log','-f','rawvideo','-pix_fmt','yuv420p','-s','1080x1920','-framerate','30','-colorspace','bt709','-i','pipe:0','-i','normal.mix.wav','-i','fast.mix.wav','-filter_complex',graph]
    for k,(key,count) in enumerate([('normal',n),('fast',m)]):
        cmd+=['-t',str(count/30),'-map',f'[v{k}]','-map',f'{k+1}:a','-c:v','libx264','-threads','5','-crf','16','-maxrate','18M','-bufsize','32M','-preset','veryfast','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:a','aac','-b:a','224k','-movflags','+faststart',key+'.mp4']
    out=sp.Popen(cmd,stdin=beauty.stdout)
    beauty.stdout.close()
    check([p.wait() for p in (out,beauty,src)]==[0,0,0],'导出中断')
    sp.run(FF+['-i','fast.mp4','-vf','scale=720:1280:flags=lanczos','-c:v','libx264','-crf','21','-preset','veryfast','-maxrate','2200k','-bufsize','4400k','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart','phone.mp4'],check=True)
    for key,count in (('normal',n),('fast',m),('phone',m)):
        name=key+'.mp4'
        v,a=probe(name)
        check(int(v['nb_frames'])==count and abs(float(v['duration'])-float(a['duration']))<1/30 and v['avg_frame_rate']=='30/1',name+' 音画未对齐')
        sp.run(FF+['-i',name,'-f','null','-'],check=True)
    for j,t in enumerate([.14,.52,.90],1):
        sp.run(FF+['-ss',str(int(t*n)/30),'-i','normal.mp4','-frames:v','1','-q:v','2',f'still{j}.jpg'],check=True)
def main():
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest='action',required=True)
    sub.add_parser('doctor')
    for action in ('prepare','check','build','look'):
        q=sub.add_parser(action)
        q.add_argument('source',type=Path)
        if action in ('check','build'):q.add_argument('plan',type=Path)
        if action!='check':q.add_argument('work',type=Path)
        if action!='check':
            q.add_argument('--makeup',choices=look.MODES,default='auto')
            q.add_argument('--prebeautified',choices=('auto','yes','no'),default='auto')
        if action=='prepare':q.add_argument('--model',type=Path)
    args=p.parse_args()
    if args.action=='doctor':return doctor()
    src=args.source.resolve(strict=True)
    info=inspect(src)
    if args.action in ('prepare','look'):
        model=args.model.resolve(strict=True) if getattr(args,'model',None) else None
        args.work.mkdir(parents=True,exist_ok=False)
        os.chdir(args.work)
        dump('source.json',info)
        assess(src,[(0,max(1,round(info['duration']*30)),0)],args)
        if args.action=='look':return
        return prepare(src,model)
    plan=args.plan.resolve(strict=True)
    ed,caps,dur,excluded=timeline(plan,info['duration'])
    n=round(dur*30)
    print(f'{n} 帧，{dur:.3f} 秒，{len(ed)} 段，{len(caps)} 条字幕，忽略 {excluded} 条包装指令',flush=True)
    if args.action=='check':return
    args.work.mkdir(parents=True,exist_ok=False)
    os.chdir(args.work)
    shutil.copyfile(plan,'plan.txt')
    result=assess(src,ed,args)
    levels=result['levels']
    dump('review.json',dict(source=info,frames=n,cuts=ed,subtitles=caps,profile='中文口播 V6 · '+result['label'],levels=levels,plan_sha256=hashlib.sha256(plan.read_bytes()).hexdigest()))
    make_subs(caps,dur)
    audio(src,Path('normal'),ed,dur,voice_only=True)
    sp.run(PY+[HERE/'plate.py',src,'plan.txt','.','look.json'],check=True)
    tracking(ed,n)
    render(n,levels)
    print('解码与时长校验通过，仍需检查跟踪记录、画面、字幕和试听。')
if __name__=='__main__':main()
