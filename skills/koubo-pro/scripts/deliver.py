"""将已看过的独立工程交付到全新目录。不会发布或上传。"""
from studio import *
from edit import stamp

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('build',type=Path)
    cli.add_argument('destination',type=Path)
    cli.add_argument('title')
    cli.add_argument('--times',type=float,nargs=3,metavar=('正脸','侧脸','微笑'))
    cli.add_argument('--before',type=Path,help='同剪口、同速度的原速旧视频')
    args=cli.parse_args()
    src=args.build.resolve(strict=True)
    dest=args.destination.resolve()
    check(not dest.exists() and not dest.is_relative_to(src),'交付到新目录，禁止覆盖原片或历史成片')
    check(re.fullmatch(r'[\w（）·，！？-]{1,64}',args.title),'用简短文件名，勿含路径或特殊符号')
    meta=json.loads((src/'review.json').read_text(encoding='utf8'))
    n=meta['frames']
    check(hashlib.sha256((src/'plan.txt').read_bytes()).hexdigest()==meta['plan_sha256'],'时间线已修改，请重新构建')
    files=[]
    for name,speed,label in [('normal',1,'原速'),('fast',1.2,'1.2倍速'),('phone',1.2,'手机预览')]:
        v,a=probe(src/(name+'.mp4'))
        count=round(n/speed)
        check(int(v['nb_frames'])==count and abs(float(v['duration'])-float(a['duration']))<1/30 and v['avg_frame_rate']=='30/1','视频时长或帧率异常')
        stem=args.title+'_'+label
        files.append((name+'.mp4',stem+'.mp4'))
        if name=='phone':continue
        expected='\n'.join(f'{i}\n{stamp(x/speed)} --> {stamp(min(y/speed,count/30))}\n{t}\n' for i,(x,y,t) in enumerate(meta['subtitles'],1))
        check((src/(name+'.srt')).read_text(encoding='utf-8-sig')==expected,'字幕与时间线不一致')
        files.append((name+'.srt',stem+'.srt'))
    if args.before:
        v,_=probe(args.before)
        check((v['width'],v['height'],int(v['nb_frames']),v['avg_frame_rate'])==(1080,1920,n,'30/1'),'旧版视频画幅或时轴不同')
        prev=args.before.parent/'review.json'
        if prev.exists():
            old=json.loads(prev.read_text(encoding='utf-8-sig'))
            check(old.get('cuts')==meta['cuts'],'剪点已变化，不可按秒配对')
    times=args.times or [int(t*n)/30 for t in (.14,.52,.9)]
    check(all(0<=t<=(n-1)/30 for t in times),'截图时刻越界')
    dest.mkdir(parents=True)
    for source,target in files:shutil.copyfile(src/source,dest/target)
    for j,t in enumerate(times,1):
        seek=['-ss',str(round(t*30)/30)]
        inputs=seek+['-i',src/'normal.mp4']
        sp.run(FF+inputs+['-frames:v','1','-q:v','2',dest/f'预览{j}.jpg'],check=True)
        if args.before:
            sp.run(FF+seek+['-i',args.before]+inputs+['-filter_complex','[0:v][1:v]hstack,scale=1440:1280:flags=lanczos','-frames:v','1','-q:v','2',dest/f'对比{j}_左旧右新.jpg'],check=True)
    print(dest)
if __name__=='__main__':main()
