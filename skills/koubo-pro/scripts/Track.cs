using System;
using System.IO;
using System.Threading.Tasks;
class Track {
 static bool fresh;
 const int W=270,H=480;
 int[] s=new int[W*H];
 int box(int x,int y,int w,int h){
   int i=(y-h)*W+x-w,j=i+2*h*W;
   return s[j+2*w]-s[j]-s[i+2*w]+s[i];
 }
 int bar(int x,int y,int w,int h){
    return box(x,y-h*2,w,h)+box(x,y+h*2,w,h)-2*box(x,y,w,h);
 }
 double peak(int x,int y,int w,int h, int dx,int dy,out int bx,out int by){
    bx=x;by=y;double best=-1e6;
    for(int j=-dy;j<=dy;j++)
     for(int i=-dx;i<=dx;i++){
       double v=bar(x+i,y+j,w,h)/(8.0*w*h)-i*i*.11-j*j*.29;
       if(v>best){best=v;bx=x+i;by=y+j;}
     }
    return best;
 }
 string find(byte[] f,int off){
   for(int y=44;y<=300;y++){
    int sum=0;
    for(int i=y*W;i<(y+1)*W;i++){sum+=f[off+i];s[i]=sum+s[i-W];}
   }
   int X=0,Y=0;
   double best=-1e6;
   for(int y=85;y<=211;y+=2)
    for(int x=82;x<=188;x+=2){
      double v=(bar(x-32,y,14,5)+bar(x+32,y,14,5))*.00175+(bar(x-31,y+21,12,5)+bar(x+31,y+21,12,5))*.0012
      +(box(x,y,7,6)-box(x-32,y,7,6)/2-box(x+32,y,7,6)/2)*.002
      -Math.Pow((x-135)*.045,2);
      if(v+132<best||v<31)continue;
      double ns0=0;
      for(int j=52;j<=74;j+=2) for(int i=-16;i<=16;i+=2){
        int u=x+i,t=y+j;
        double b=(bar(u-9,t,4,3)+bar(u+9,t,4,3))/192.0
       + (box(u,t,3,2)*2-box(u-9,t,3,2)-box(u+9,t,3,2))/90.0
       -.042*i*i-.048*(j-62)*(j-62);
        if(b>ns0)ns0=b;
      }
      v+=ns0*1.06;
      if(v>best){best=v;X=x;Y=y;}
    }
   if(fresh && (X==0 || Y>199))return "0 0 0 0 0 0 0 0";
   int ax,ay,bx,by,lx,ly,rx,ry;
   peak(X-32,Y,13,4,9,7,out ax,out ay);peak(X+32,Y,13,4,9,7,out bx,out by);
   peak(ax+2,ay+21,11,4,8,8,out lx,out ly);peak(bx-2,by+21,11,4,8,8,out rx,out ry);
   double ex=(ax+bx+lx+rx)*.25,ey=(ly+ry)*.5;
   double roll=(by-ay+ry-ly)/125.0;
   int nx=0,ny=0;
   double ns=-1e6;
   for(int y=(int)ey+27;y<=ey+57;y++)
    for(int x=(int)ex-22;x<=ex+22;x++){
     int dy=(int)Math.Round(roll*9);
     double v=(bar(x-9,y-dy,4,2)+bar(x+9,y+dy,4,2))/128.0
       + (box(x,y,3,2)*2-box(x-9,y-dy,3,2)-box(x+9,y+dy,3,2))/90.0
       -.045*Math.Pow(x-ex+roll*41,2)-.068*Math.Pow(y-ey-41,2);
     if(v>ns){ns=v;nx=x;ny=y;}
    }
   return String.Join(" ",ex,ey,roll,nx,ny,bx-ax,Math.Round(best,1),Math.Round(ns,1));
 }
 static void Main(string[] args){
   fresh=args.Length==1 && args[0]=="--fresh";
   if(fresh){
    System.Globalization.CultureInfo.DefaultThreadCurrentCulture=System.Globalization.CultureInfo.InvariantCulture;
    using(var input=Console.OpenStandardInput()){
     var batch=new byte[48*W*H];
     while(true){
      int used=0;
      while(used<batch.Length){
       int got=input.Read(batch,used,batch.Length-used);
       if(got==0)break;
       used+=got;
      }
      if(used==0)break;
      if(used%(W*H)!=0)throw new InvalidDataException();
      var rows=new string[used/(W*H)];
      Parallel.For(0,rows.Length,()=>new Track(),(i,state,t)=>{rows[i]=t.find(batch,i*W*H);return t;},t=>{});
      foreach(string row in rows)Console.WriteLine(row);
     }
    }
    return;
   }
   throw new ArgumentException("Expected --fresh");
 }
}
