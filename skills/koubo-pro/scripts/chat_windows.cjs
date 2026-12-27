// Windows overlay renderer. Read DBS HTML/CSS offline and sample the motion on the 30fps timeline.
const fs=require('fs'),path=require('path'),os=require('os'),cp=require('child_process');
const {chromium}=require('playwright');
const wd=path.resolve(process.argv[2]), dir=path.join(wd,'chatframes'),plan=JSON.parse(fs.readFileSync(path.join(wd,'chat.json'),'utf8'));
const build=path.resolve(process.env.KOUBO_DBS_SKILLS,'dbs-video-info-overlay/scripts/build_card.py');
const exe=process.env.KOUBO_CHROME||undefined;
fs.mkdirSync(dir,{recursive:true});
(async()=>{
const browser=await chromium.launch({executablePath:exe,headless:true,args:['--disable-gpu']});
try{
const page=await browser.newPage({viewport:{width:1080,height:160}});await page.route('**/*',r=>r.abort());
const snap=async n=>page.screenshot({omitBackground:true,path:path.join(dir,n+'.png')});
await page.setContent('<body style="background:transparent;margin:0"></body>');await snap('blank');
await page.setViewportSize({width:900,height:100});
await page.setContent('<body style="margin:0;background:black"><div style="width:900px;height:100px;background:white;border-radius:20px"></div></body>');await snap('mask');
await page.setViewportSize({width:1080,height:160});
const map={};
for(const s of plan.segments){
 if(!/^qa\d+$/.test(s.id))throw Error('Invalid cue');
 const project=path.join(dir,s.id);
 cp.execFileSync('python',['-B','-X','utf8',build,path.join(wd,'chat.json'),s.id,project],{env:{...process.env,DBS_VIO_FONT_LABEL:'Microsoft YaHei Bold'}});
 const html=fs.readFileSync(path.join(project,'index.html'),'utf8').replace(/<script[\s\S]*?<\/script>/g,'');
 await page.setContent(html);
 await page.addStyleTag({content:'#root{height:160px}#card{top:0;height:160px;align-items:center;padding:0;width:1080px;left:0}.row{gap:25px}.n{opacity:1;font-family:VioSans,"Microsoft YaHei",sans-serif}.t{border-radius:19px;padding:17px 26px;font-size:45px!important;color:#102432;background:#fffdf3}.n.a .t{background:#a1edbe}.role{background:#13283c;color:#ffe277;font:bold 34px "Microsoft YaHei",sans-serif;padding:14px 17px;border:2px solid #fff7e4;border-radius:16px;box-shadow:0 5px 10px #0004}'});
 const box=await page.evaluate(async role=>{let e=document.createElement("span");e.className='role';e.textContent=role;document.querySelector('.row').prepend(e);await document.fonts.ready;return document.querySelector('.row').getBoundingClientRect().toJSON()},s.role);
 if(box.width>990||box.y<4)throw Error('Cue too wide '+s.id);
 let frozen;
 for(let f=Math.ceil(s.start*30);f<Math.floor((s.start+s.duration)*30);f++){
 const age=f/30-s.start,rem=s.start+s.duration-f/30;
 if(age>.34&&rem>.24&&frozen){map[f]=frozen;continue}
 await page.evaluate(([age,rem])=>{let a=Math.min(1,age/.31),b=Math.min(1,rem/.22),el=document.querySelector('.row');el.style.opacity=Math.min(1,a*1.6,b);el.style.transform='translateY('+(16*(1-a)**3-10*(1-b)**2)+'px) scale('+(1+.18*(2.9*(a-1)**3+1.9*(a-1)**2))+')'},[age,rem]);
 await snap(f);map[f]=f;if(age>=.32)frozen=f
 }
 console.log(s.id,box.width)
}
fs.writeFileSync(path.join(dir,'map.json'),JSON.stringify(map))
}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
