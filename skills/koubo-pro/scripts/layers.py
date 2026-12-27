"""Optional DB navigation and Windows chat overlays for an approved studio export."""
from studio import *
def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('build',type=Path)
    cli.add_argument('request',type=Path)
    cli.add_argument('output',type=Path)
    opt=cli.parse_args()
    check(DB and DB.is_dir(),'设置 KOUBO_DBS_SKILLS 指向单独安装的 dbskill/skills 目录')
    base=opt.build.resolve(strict=True)
    spec=json.loads(opt.request.read_text(encoding='utf-8-sig'))
    check(spec and set(spec)<= {'chapters','chats'} and any(spec.values()),'只接受已确定的 chapters 或 chats')
    src=base/'normal.mp4'
    srt=base/'normal.srt'
    v,a=probe(src)
    n=int(v['nb_frames'])
    check((v['width'],v['height'],v['avg_frame_rate'])==(1080,1920,'30/1'),'只接受本项目原速成片')
    opt.output.mkdir(parents=True,exist_ok=False)
    os.chdir(opt.output)
    dump('request.json',spec)
    inputs=['-i',src]
    graph=[]
    current='0:v'
    if spec.get('chapters'):
        nav=DB/'dbs-video-navigation/scripts/navigation.py'
        def run(*args):
            sp.run(PY+[nav,*args],check=True)
        for args in [('doctor',),('preset-show',),('probe',src),('prepare',srt,'prepared.json')]:run(*args)
        style=json.loads((HERE.parent/'references/nav-style.json').read_text(encoding='utf8'))
        for key in ('font_title_path','font_question_path'):
            style[key]=str(Path(os.environ['WINDIR'])/'Fonts'/style[key])
        source=dict(subtitles=str(srt),sha256=hashlib.sha256(srt.read_bytes()).hexdigest(),video=str(src),video_size=src.stat().st_size)
        chapters=spec['chapters']
        segments=[]
        for i,(t,title) in enumerate(chapters):
            end=chapters[i+1][0] if i+1<len(chapters) else n/30
            check(t<end and 0<=t and title,'检查章节起止')
            segments.append(dict(chapter='part'+str(i+1),title=title,question='',start=t,end=end))
        dump('project.json',dict(schema_version=1,source=source,target=dict(width=1080,height=1920,nav_height=120,fps='30'),duration=n/30,coverage=[0,n/30],subtitle_warnings_reviewed=False,style=style,segments=segments))
        run('validate','project.json')
        run('render','project.json','nav')
        inputs+=['-i','nav/navigation-full.mp4']
        graph+=['[1:v]scale=900:100:flags=lanczos[rail]','[0:v][rail]overlay=90:144:eof_action=pass[heading]']
        current='heading'
    if spec.get('chats'):
        cues=[]
        last=0
        for i,(t,end,role,text) in enumerate(spec['chats']):
            check(last<=t<end<=n/30+.0001 and end-t>=.8 and role and text,'检查气泡内容、时长和重叠')
            last=end
            item=dict(text=text,at=.05,accent=role!=spec['chats'][0][2])
            cues.append(dict(id='qa'+str(i),start=t,duration=end-t,role=role,card=dict(top=260,height=160),font_size_max=48,rows=[dict(type='chain',items=[item])]))
        dump('chat.json',dict(style='chat',width=1080,height=1920,fps=30,frames=n,segments=cues))
        sp.run(['node',HERE/'chat_windows.cjs','.'],check=True)
        folder=Path('chatframes')
        mapping=json.loads((folder/'map.json').read_text())
        blank=(folder/'blank.png').read_bytes()
        p=sp.Popen(FF+['-framerate','30','-c:v','png','-f','image2pipe','-i','pipe:0','-c:v','copy','chat.mov'],stdin=sp.PIPE)
        try:
            for i in range(n):
                k=mapping.get(str(i))
                p.stdin.write(blank if k is None else (folder/f'{k}.png').read_bytes())
        finally:p.stdin.close()
        check(not p.wait(),'气泡编码失败')
        graph.append(f'[{current}][{len(inputs)//2}:v]overlay=0:236:eof_action=pass[both]')
        inputs+=['-i','chat.mov']
        current='both'
    sp.run(FF+inputs+['-filter_complex',';'.join(graph),'-map','['+current+']','-map','0:a:0','-t',str(n/30),'-c:v','libx264','-crf','16','-preset','veryfast','-pix_fmt','yuv420p','-c:a','copy','-movflags','+faststart','layered.mp4'],check=True)
    v,a=probe('layered.mp4')
    check(int(v['nb_frames'])==n and abs(float(v['duration'])-float(a['duration']))<1/30,'叠加时间偏差')
    sp.run(FF+['-i','layered.mp4','-f','null','-'],check=True)
    shutil.copyfile(srt,'layered.srt')
if __name__=='__main__':main()
