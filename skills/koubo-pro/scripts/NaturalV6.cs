using System;
using System.IO;
using System.Threading.Tasks;
using System.Globalization;
class NaturalV6 {
 static float white=1f,slim=1f,spotLevel=1f,tone=1f;
 const int W=1080,H=1920,N=W*H,U=N,V=N+N/4,F=N*3/2;
 byte[] src=new byte[F],dest=new byte[F];
 static float sat(float a){return a<0?0:a>1?1:a;}
 static float soft(float a){a=sat(a);return a*a*(3-2*a);}
 static float sq(float a){return a*a;}
 static float oval(float x,float y){return soft(1-x*x-y*y);}
 static byte cast(float a){return (byte)(a<16?16:a>240?240:a+.5f);}
 static byte sample(byte[] im,int i,float sh){
  int k=(int)(sh+32)-32;
  return (byte)(im[i+k]+(sh-k)*(im[i+k+1]-im[i+k])+.5f);
 }
 void frame(float[] p){
  float cx=p[0],cy=p[1],slope=p[2],yaw=p[3],nose=p[4],sc=p[5],inv=1/sc;
  int top=Math.Max(4,(int)(cy-106*sc)*4),btm=Math.Min(1500,(int)(cy+154*sc)*4);
  int left=Math.Max(12,(int)(cx-96*sc)*4),right=Math.Min(1068,(int)(cx+96*sc)*4);
  Buffer.BlockCopy(src,0,dest,0,F);
  float strength=4.5f*(1-.75f*soft((Math.Abs(yaw)-3)/11))*(1-.5f*soft((Math.Abs(slope)-.04f)/.10f));
  for(int j=top;j<btm;j+=2){
   for(int x=left;x<right;x+=2){
    float dx=x*.25f-cx,dy=j*.25f-cy;
    float yy=(dy-dx*slope)*inv,xx=(dx+dy*slope)*inv,ny=yy-nose*inv;
    float ax=Math.Abs(xx+yaw*.4f),mouthX=Math.Abs(xx-yaw);
    float shape=oval((ax-54+soft((yy-40)/55)*9)/32,(yy-55)/50)*soft((mouthX-29)/14);
    float sh=(xx>=0?1:-1)*strength*shape*slim;
    int ci=j/2*540+x/2;
    float cb=sample(src,U+ci,sh*.5f),cr=sample(src,V+ci,sh*.5f);
    float mask=soft((1.06f-sq(ax/68)-sq((yy-8)/113))*3.1f);
    float neck=.58f*oval(xx/49,(yy-97)/55);
    float skin=Math.Max(mask,neck)*soft((cr-126)/13)*soft((134-cb)/15)*soft((175-cr)/21);
    float eye=oval((Math.Abs(xx)-31)/22,yy/11);
    float lip=oval(mouthX/32,(ny-30)/20);
    skin*=1-.82f*eye-.9f*lip;
    if(tone<1){
     float eyes=soft((1-sq((Math.Abs(xx)-31)/27)-sq((yy+7)/24))*1.9f);
     float lips=soft((1-sq(mouthX/34)-sq((ny-30)/21))*2);
     skin*=1-(1-tone)*Math.Max(eyes,lips);
    }
    dest[U+ci]=cast(cb+skin*2.6f*tone);
    dest[V+ci]=cast(cr-skin*.55f*tone);
    for(int k=0;k<=W;k+=W)for(int l=0;l<2;l++){
     int i=j*W+x+k+l;
     byte a=sample(src,i,sh);
     float lum=soft((a-68)/66f)*soft((233-a)/48f);
     dest[i]=cast(a+skin*lum*12.3f*white);
    }
   }
  }
 }
 // Post-process only the tracked cheek regions of the V5 result.
 int[] sum=new int[W*1300];
 float mean(int i,int r){
   int a=i-r-W*r,b=a+2*r*W;
   return (sum[b+2*r]-sum[b]-sum[a+2*r]+sum[a])/(4f*r*r);
 }
 float pair(int i,int delta,float m){
   float a=mean(i-delta,7)-m,b=mean(i+delta,7)-m;
   return Math.Max(0,(a+b)*.5f)*soft((40-Math.Abs(a-b))/24)*soft((36-Math.Max(a,b))/14);
 }
 void clear(float[] p){
  float cx=p[0],cy=p[1],sl=p[2],yaw=p[3],nose=p[4],inv=1/p[5];
  int top=(int)(cy+4)*4, bottom=Math.Min(1240,(int)(cy+110)*4);
  Array.Clear(sum,(top-49)*W,W);
  for(int y=top-48;y<=bottom+45;y++){
   int acc=0;
   for(int i=y*W;i<(y+1)*W;i++){acc+=dest[i];sum[i]=acc+sum[i-W];}
  }
  int left=Math.Max(50,(int)(cx-80)*4),right=Math.Min(W-50,(int)(cx+80)*4);
  for(int j=top;j<bottom;j+=2)for(int x=left;x<right;x+=2){
   float dx=x*.25f-cx,dy=j*.25f-cy;
   float yy=(dy-dx*sl)*inv,xx=(dx+dy*sl)*inv,ny=yy-nose*inv;
   float side=Math.Abs(xx+yaw*.14f),mx=Math.Abs(xx-yaw);
   if(side<16 || side>64 || yy<14 || ny>49)continue;
   float area=soft((1-sq((side-41)/24)-sq((ny-9)/39))*2.4f);
   area*=soft((yy-14)/9)*soft((mx-17)/10)*soft((mx-26)/9+sq((ny-30)/18));
   if(area<.002f)continue;
   int ci=(j/2)*540+x/2,i=j*W+x;
   float cb=dest[U+ci],cr=dest[V+ci],m=mean(i,5);
   area*=soft((cr-128)/9)*soft((135-cb)/14)*soft((167-cr)/14)*soft((m-87)/50);
   if(area<.002f)continue;
   int outward=xx>0?1:-1;
   float edge=1;
   for(int z=9;z<=32;z+=7){
    int c=ci+outward*(z/2);
    float a=mean(i+outward*z,4);
    edge=Math.Min(edge,soft((dest[V+c]-131)/10f)*soft((133-dest[U+c])/12f)*soft((23-Math.Abs(a-m))/15));
   }
   area*=edge*soft((60-side)/9f);
   if(area<.002f)continue;
   float h=pair(i,27,m),v=pair(i,32*W,m),u=pair(i,22*W+22,m),d=pair(i,22*W-22,m);
   float ring=(h+v+u+d)*.25f;
   float spot=ring*.60f+Math.Max(Math.Max(h,v),Math.Max(u,d))*.40f;
   float w=area*(xx>0?1f:.70f)*spotLevel;
   if(tone<1)w*=1-(1-tone)*.8f*soft((cr-146)/8)*soft((42-yy)/15);
   float boost=Math.Min(11,spot)*soft((spot-.45f)/3f)*.74f;
   float red=soft((cr-144)/9);
   dest[V+ci]=cast(cr-w*(red*2.7f+soft((spot-1)/5)*1.35f));
   dest[U+ci]=cast(cb-w*soft((spot-1)/6)*.9f);
   for(int k=0;k<=W;k+=W)for(int l=0;l<2;l++){
    int q=i+k+l;
    float a=dest[q],b=mean(q,6)-a;
    float fine=soft((b-2)/7)*soft((53-b)/22)*b*.76f;
    dest[q]=cast(a+w*(boost+fine));
   }
  }
 }
 static void Main(string[] args){
  bool fresh=(args.Length==2 || args.Length==6) && args[0]=="--tracking";
  if(fresh && args.Length==6){
   float[] levels=Array.ConvertAll(new[]{args[2],args[3],args[4],args[5]},x=>float.Parse(x,CultureInfo.InvariantCulture));
   foreach(float level in levels)if(!(level>=0 && level<=1))throw new InvalidDataException();
   white=levels[0];slim=levels[1];spotLevel=levels[2];tone=levels[3];
  }
  if(!fresh)throw new ArgumentException("Expected --tracking");
  var lines=File.ReadAllLines(args[1]);
  if(lines.Length==0)throw new InvalidDataException();
  int total=lines.Length;
  using(Stream input=Console.OpenStandardInput())
  using(Stream output=Console.OpenStandardOutput()){
   var pool=new NaturalV6[8];
   for(int m=0;m<pool.Length;m++)pool[m]=new NaturalV6();
   for(int start=0;start<total;start+=pool.Length){
    int count=Math.Min(pool.Length,total-start);
    for(int k=0;k<count;k++){
     for(int at=0;at<F;){
      int n=input.Read(pool[k].src,at,F-at);
      if(n<1)throw new EndOfStreamException();
      at+=n;
     }
    }
    Parallel.For(0,count,k=>{
     int idx=start+k;
     var p=Array.ConvertAll(lines[idx].Split(' '),a=>float.Parse(a,CultureInfo.InvariantCulture));
     if(fresh && p.Length!=7)throw new InvalidDataException();
     if(fresh && (p[6]<=0 || white+slim+spotLevel+tone==0)){Buffer.BlockCopy(pool[k].src,0,pool[k].dest,0,F);return;}
     if(fresh && (p[0]<68||p[0]>202||p[1]<94||p[1]>221||Math.Abs(p[2])>.2||Math.Abs(p[3])>16||p[4]<36||p[4]>47||p[5]<.9||p[5]>1.11))throw new InvalidDataException();
     pool[k].frame(p);
     if(spotLevel>0)pool[k].clear(p);
     if(fresh && p[6]<1){
      var t=pool[k];float a=p[6];
      for(int q=0;q<F;q++)t.dest[q]=(byte)(t.src[q]+(t.dest[q]-t.src[q])*a+.5f);
     }
    });
    for(int k=0;k<count;k++)output.Write(pool[k].dest,0,F);
   }
  }
 }
}
