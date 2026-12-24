// One webbed enemy per port. Restore the original behavior even on hot unplug.
typedef unsigned int u32;
typedef unsigned short u16;
#define W(x) (*(volatile u32 *)(x))
#define H(x) (*(volatile u16 *)(x))
#define B(x) (*(volatile unsigned char *)(x))
#define F(x) (*(volatile float *)(x))
#define P 0x8033b170u
#define ACT W(P+12)
#define X F(P+60)
#define Y F(P+64)
#define Z F(P+68)
#define SPEED F(P+84)
#define VY F(P+76)
#define YAW H(P+46)
#define FRAME W(0x8032d5d4u)
#define FALL 0x0100088c
#define STOP 0x805710a0u
#define sn(y) F(0x80386000u+(((u16)(y))>>4)*4)
#define cs(y) F(0x80387000u+(((u16)(y))>>4)*4)
extern int wall(float,float,float),target(u32);
extern void position(u32,float,float,float),impactEnemies(int);
extern u32 frame(u32,u32);
enum {FREE,SWING,ZIP,CLING,ROOF,KICK,STRIKE};
enum {BOUND=1,LIFT,THROW};
typedef struct {
 u32 tick,area,body,mode,time,heading,shot,cool,combo;
 u32 enemy,behavior,pc,flags,interact,stage,life,updated;
 float dx,dz,dy,reach;
 float ax,ay,az;
 u32 riding,stuckUntil,victim,room;
} Web;
#define S (*(volatile Web*)(0x807bf000u+i*128))
_Static_assert(sizeof(Web)<=128,"web state");
static int valid(int i){
 u32 o=S.enemy;
 return o>=0x8033d488u&&o<0x80360e88u&&(H(o+0x74)&1)&&W(o+0x1cc)==STOP&&W(o+0x20c)==S.behavior;
}
static void freeEnemy(int i,int hit){
 if(valid(i)){
  u32 o=S.enemy;
  W(o+0x1cc)=S.pc;W(o+0x8c)=S.flags;W(o+0x130)=S.interact;
  W(o+0x9c)=0;W(o+0x134)=hit?0xc005:0;
 }
 S.enemy=S.stage=0;
}
void silkTick(void){
 for(int i=0;i<4;i++){
  if(!S.enemy||S.updated==FRAME)continue;
  S.updated=FRAME;
  if(!valid(i)||S.area!=W(P+144)||FRAME-S.tick>1||!S.life){
    freeEnemy(i,0);continue;
  }
  S.life--;
  if(S.stage==THROW){
    u32 o=S.enemy;
    float x=F(o+160)+S.dx,y=F(o+164)+S.dy,z=F(o+168)+S.dz;
    S.dy-=4;
    if(!S.life||wall(x,y+40,z)||y<F(o+0xe8)){freeEnemy(i,1);continue;}
    position(o,x,y,z);
    for(u32 n=0x8033d488u;n<0x8033d488u+240*0x260;n+=0x260){
      if(n==o||!target(n))continue;
      float a=F(n+160)-x,b=F(n+164)-y,c=F(n+168)-z;
      if(a*a+b*b+c*c<12500){W(n+0x134)=0xc005;freeEnemy(i,1);break;}
    }
  }
 }
}
extern void aimShot(int,u32,volatile float*);
#include "shoulders.h"
__attribute__((section(".net"),noinline))
void webSlow(int i,u32 ctrl){
 if((int)(S.stuckUntil-FRAME)<=0 || S.room!=W(P+144) || S.victim!=W(P+136))return;
 H(ctrl)=H(ctrl+2)=0;
 F(ctrl+4)=F(ctrl+8)=F(ctrl+12)=0;
 H(ctrl+18)&=0x1000;
 if(!(ACT&0x1000))SPEED=F(P+72)=F(P+80)=0;
}
static void shoot(int i,u32 ctrl){
 float sx=sn(YAW),sz=cs(YAW);
 S.shot=9;S.reach=460;
 float aim[3]={sx,0,sz};
 if(ctrl){
   if(S.enemy)freeEnemy(i,0);
   aimShot(4,ctrl,aim);
   S.ax=aim[0];S.ay=aim[1];S.az=aim[2];
   S.reach=1400;
 }
 if(S.stage==LIFT){
   S.stage=THROW;S.life=22;S.dx=64*sx;S.dz=64*sz;S.dy=26;S.shot=0;return;
 }
 if(S.stage==BOUND&&valid(i)){
    u32 o=S.enemy;
    float x=F(o+160)-X,y=F(o+164)-Y,z=F(o+168)-Z;
    if(x*x+y*y+z*z<46000&&!wall(X+x*.5f,Y+65,Z+z*.5f)){
      S.stage=LIFT;S.life=300;S.shot=0;
    }
    return;
 }
 if(S.enemy)return;
 u32 best=0;
 int friend=-1;
 for(int j=-240;j<(ctrl?4:0);j++){
   u32 o=0x8033d488u+(j+240)*0x260;
   if(j<0){
     if(!target(o)||W(o+0x134))continue;
   }else{
     if(j==i||(j&&!B(0x80580000u+j))||(ON_TOP(i)&&SEATED(i).carrier==j)||
        (W(0x80594108)==i+1&&W(0x80594104)==j))continue;
     o=0x805e4020u+60*j;
     if(!W(o)||W(o+4)!=S.area)continue;
     o-=112;
   }
   float x=F(o+160)-X,y=F(o+164)-Y,z=F(o+168)-Z,d=x*sx+z*sz,l=x*sz-z*sx;
   if(ctrl){
     y-=j<0?40:10;
     d=x*aim[0]+y*aim[1]+z*aim[2];
     if(d<24||d>=S.reach||x*x+y*y+z*z-d*d>14400)continue;
   }else if(d<0||d>=S.reach||l*l>10000||y*y>16900)continue;
   int blocked=0;
   for(float k=40;k<d;k+=56)if(wall(X+aim[0]*k,Y+65+aim[1]*k,Z+aim[2]*k)){blocked=1;break;}
   if(!blocked){best=o;friend=j;S.reach=d;}
 }
 if(!best)return;
 if(friend>=0){
   u32 room=S.area;
   i=friend;S.stuckUntil=FRAME+42;S.room=room;S.victim=W(best+112);return;
 }
 S.enemy=best;S.pc=W(best+0x1cc);S.behavior=W(best+0x20c);
 S.flags=W(best+0x8c);S.interact=W(best+0x130);
 W(best+0x1cc)=STOP;W(best+0x8c)=1;W(best+0x130)=0;W(best+0x9c)=~0u;
 S.life=120;S.stage=BOUND;
}
static void fall(void){
 if(ACT!=FALL)((int(*)(u32,u32,u32))0x80252cf4)(P,FALL,0);
}
// Share the board's surface query so diagonal jumps align to the wall.
extern int boardWall(u16,float,float,u16*);
static int contact(u16 yaw,u16 *face){
 return boardWall(yaw,32,66,face)||boardWall(yaw,32,116,face);
}
static void crawl(int i,u32 ctrl,int roof){
 int x=(short)H(ctrl),y=(short)H(ctrl+2);
 int yaw=S.heading;
 u16 face;
 // Consume native air steering and any remaining dive momentum.
 H(ctrl)=H(ctrl+2)=0;
 F(ctrl+4)=F(ctrl+8)=F(ctrl+12)=0;
 F(P+72)=F(P+80)=F(P+88)=F(P+92)=0;
 H(P+44)=0;
 YAW=yaw;SPEED=VY=0;
 if(!contact(yaw,&face)){
   S.mode=FREE;S.cool=5;
   if(y>12){VY=28;SPEED=19;}
   return;
 }
 S.heading=YAW=yaw=face;
 if(roof&&F(P+108)-Y<190&&y>12){
   S.mode=ROOF;YAW+=32768;VY=5;return;
 }
 if(x>=-12&&x<=12)x=0;
 if(y>=-12&&y<=12)y=0;
 if(!x&&!y)return;
 float length;
 __asm__("sqrt.s %0,%1":"=f"(length):"f"((float)(x*x+y*y)));
 float scale=14.0f/(length>64?length:64);
 VY=y*scale;
 if(VY<0&&Y-F(P+112)<16){
   S.mode=FREE;S.cool=6;YAW+=32768;SPEED=8;return;
 }
 if(x){
   int side=yaw+(x>0?-16384:16384);
   if(boardWall(side,32,66,&face)){
     S.heading=face;side=face+(x>0?-16384:16384);
   }
   YAW=side;SPEED=(x<0?-x:x)*scale;
 }
}
#include "vehicle.h"
extern int jetTrigger(int);
int webDispatch(int i,u32 ctrl,int seat,int tap){
 int jet=jetTrigger(i);if(jet>=0)tap=jet;
 if(!seat&&jet<0&&!vehicle(i,W(P+136)))return 0;
 if(FRAME-S.tick>1||S.body!=W(P+136)||S.area!=W(P+144)||!S.riding){
   freeEnemy(i,0);S.shot=0;
 }
 S.body=W(P+136);S.area=W(P+144);S.tick=FRAME;S.mode=FREE;S.riding=1;
 if(S.shot)S.shot--;
 if(tap&&S.body&&H(P+174)>=0x100){shoot(i,ctrl);W(0x805e4000u)++;H(ctrl+18)&=~0x4000;}
 return 1;
}
int silkInput(int i,u32 ctrl){
 S.riding=0;
 int tap=H(ctrl+18),held=H(ctrl+16),air=ACT&0x800;
 u32 body=W(P+136);
 if(FRAME-S.tick>1||S.body!=body||S.area!=W(P+144)){
   freeEnemy(i,0);S.mode=S.time=S.cool=S.shot=S.combo=0;
 }
 S.body=body;S.area=W(P+144);S.tick=FRAME;
 if(!body||W(P+124)||W(P+132)||H(P+174)<0x100||(ACT&0x7000)||(ACT&0x1c0)>=0xc0){
   S.mode=S.shot=0;freeEnemy(i,0);return 0;
 }
 if(S.shot)S.shot--;
 if(S.cool)S.cool--;
 if(S.stage==LIFT&&valid(i))position(S.enemy,X+sn(YAW)*56,Y+144,Z+cs(YAW)*56);
 int roof=W(P+100)&&F(P+108)-Y>100&&F(P+108)-Y<2300;
 u16 face;
 if(!air&&S.mode!=CLING&&S.mode!=ZIP&&S.mode!=ROOF)S.mode=FREE;
 if((tap&0x8000)&&S.mode>=SWING&&S.mode<=ROOF){
   int m=S.mode;S.mode=FREE;S.cool=6;fall();
   if(m==CLING)YAW=S.heading+32768;
   SPEED=m==SWING?54:24;VY=m==ROOF||m==ZIP?-16:46;
 }else if(!S.cool&&S.mode!=CLING&&S.mode!=ROOF&&S.mode!=ZIP
     &&((air&&!(ACT&0x20000))||(held&0x2000))&&contact(YAW,&face)){
   S.mode=CLING;S.heading=face;S.time=0;
 }else if(!air&&(held&0x2000)&&(tap&0x4000)&&roof){
   S.mode=ZIP;S.time=0;
 }else if(S.mode==CLING||S.mode==ROOF){
   // Stay attached until a deliberate jump or the end of the surface.
 }else if(air&&(tap&0x8000)){
   S.mode=SWING;S.time=0;
 }else if(air&&(tap&0x2000)){
   S.mode=KICK;S.time=0;
 }else if(tap&0x4000){
   shoot(i,0);
   if(!air)return 0;
   S.mode=STRIKE;S.time=0;S.combo^=1;
 }else if(!S.mode)return 0;
 H(ctrl+18)&=~0xe000;H(ctrl+16)&=~0x2000;
 if(!S.mode)return 1;
 int t=S.time++;
 int mag=F(ctrl+12)>8;
 fall();
 if(S.mode==ZIP||S.mode==ROOF){
   if(!roof||t>60&&S.mode==ZIP){S.mode=FREE;return 1;}
   if(F(P+108)-Y<188)S.mode=ROOF;
   if(S.mode==ROOF&&mag)YAW=H(P+36);
   SPEED=S.mode==ROOF&&mag?13:0;
   VY=S.mode==ROOF?5:58;
 }else if(S.mode==CLING){
   crawl(i,ctrl,roof);
 }else if(S.mode==SWING){
   int turn=(short)(H(P+36)-YAW);
   if(mag)YAW+=turn>1800?1800:turn< -1800?-1800:turn;
   SPEED=40+18*sn(t*1100);VY=12-22*cs(t*1100);
   if(t>=29){S.mode=FREE;VY=37;}
 }else{
   if(S.mode==KICK){VY=-53;SPEED=38;}
   else if(t>9){S.mode=FREE;return 1;}
   W(P+4)|=0x200000;impactEnemies(0);
 }
 return 1;
}
#define ROT(j,k) H(v+6+6*(j)+2*(k))
// The cartridge rig has longer forearms and lower legs than the stock rig.
// Set both bend axes, including the end joints, on a private pose.
static void basePose(u32 v,int height,int lean){
 for(int j=0;j<63;j++)H(v+2*j)=0;
 H(v+2)=height;
 ROT(0,1)=16384;
 ROT(1,2)=16384;
 ROT(2,2)=lean;
 ROT(3,2)=-lean;
 for(int j=4;j<=8;j+=4){
   ROT(j,2)=-16384-lean;
   ROT(j+8,2)=-16384;
 }
}
static void arm(u32 v,int j,int spread,int shoulder,int elbow){
 ROT(j,0)=j==4?-spread:spread;
 ROT(j+1,2)=shoulder;
 ROT(j+2,2)=elbow;
}
static void leg(u32 v,int j,int spread,int hip,int knee){
 ROT(j,0)=j==12?-spread:spread;
 ROT(j+1,2)=hip;
 ROT(j+2,2)=knee;
 ROT(j+3,2)=-32768-hip-knee;
}
#include "vehicle.h"
void silkRide(u32 v,int mode){
 if(mode==BOARD){
   int balance=(int)(sn(FRAME*1200)*650);
   basePose(v,218,3600);
   arm(v,4,9700+balance,-22000,-3900);
   arm(v,8,10500-balance,-10700,-4400);
   leg(v,12,900,-26100,13200);
   leg(v,16,900,-20100,13200);
 }else{
   int plane=mode==PLANE;
   basePose(v,plane?265:241,plane?1900:3400);
   H(v+4)=plane?-30:-72;
   for(int j=4;j<=8;j+=4){
     arm(v,j,plane?800:4300,plane?-19400:-20100,plane?-14300:-17000);
     leg(v,j+8,plane?5300:4700,plane?-32100:-29300,plane?15200:12400);
   }
 }
}
int silkPose(int i,u32 body,u32 a){
 int mode=S.mode;
 if(S.body!=body||S.area!=W(P+144)||FRAME!=S.tick)return 0;
 if(!mode&&!S.shot&&S.stage!=LIFT)return 0;
 u32 v=frame(body,a);
 if(!v)return 0;
 if(mode==CLING||mode==ROOF){
   int t=(SPEED||VY>5||VY<0)?(int)(sn(FRAME*3600)*3100):0;
   basePose(v,120,1900);
   H(body+26)=mode==CLING?0:-16384;
   if(mode==CLING){
     H(body+28)=S.heading;
     F(body+32)+=15*sn(S.heading);F(body+40)+=15*cs(S.heading);
   }
   else F(body+36)=F(P+108)-44;
   for(int j=4;j<=8;j+=4){
     int phase=j==4?t:-t;
     arm(v,j,5100,19600+phase,10500);
     leg(v,j+8,6200,-25300-phase,14400);
   }
 }else if(mode==KICK||(mode==STRIKE&&S.combo)){
   basePose(v,175,-3600);
   arm(v,4,8200,-9800,-6100);
   arm(v,8,7100,-18900,-8700);
   leg(v,12,1200,-26800,600);
   leg(v,16,2300,-25300,16600);
 }else if(mode==SWING||mode==ZIP||S.stage==LIFT){
   int lift=S.stage==LIFT;
   int swing=mode==SWING?(int)(sn(S.time*1100)*3100):0;
   basePose(v,lift?182:162,-900);
   for(int j=4;j<=8;j+=4){
     arm(v,j,3000,19500+swing,2400);
     leg(v,j+8,1500,lift?-20100:j==4?-26800:-14900,lift?7200:j==4?12600:6300);
   }
 }else{
   // Preserve the stride during a ground shot. Replace the complete
   // shooting chain so a punch cannot twist the wrist behind the head.
   if(mode==STRIKE){
     basePose(v,185,1700);
     arm(v,4,4500,-10500,-9200);
     leg(v,12,1800,-23000,9800);
     leg(v,16,2100,-15600,9000);
   }
   for(int j=8;j<=11;j++)for(int k=0;k<3;k++)ROT(j,k)=0;
   ROT(8,2)=-16384-ROT(2,2);
   arm(v,8,0,-30900,-1800);
 }
 return 1;
}
// Two crossed ribbons in the avatar's local coordinates, buffered per frame.
void silkDraw(int i,u32 body){
 if(S.body!=body||FRAME!=S.tick)return;
 if(!S.shot&&S.mode!=SWING&&S.mode!=ZIP&&S.stage!=BOUND)return;
 u32 buf=0x807c0000u+1024*(i+4*(FRAME&1)),d=buf,v=buf+256;
 int up=S.mode==SWING||S.mode==ZIP;
 float y=up?S.mode==ZIP?F(P+108)-Y:425:80,z=up?S.mode==ZIP?0:306-20*(int)S.time:S.reach;
 float x=0;
 if(S.riding){
   int yaw=H(body+28);
   x=(S.ax*cs(yaw)-S.az*sn(yaw))*S.reach;
   z=(S.ax*sn(yaw)+S.az*cs(yaw))*S.reach;
   y=91+S.ay*S.reach;
 }
 if(!up&&S.stage==BOUND&&valid(i)){
    u32 o=S.enemy;
    float dx=F(o+160)-F(body+32),dz=F(o+168)-F(body+40);
    int a=H(body+28);x=dx*cs(a)-dz*sn(a);z=dx*sn(a)+dz*cs(a);y=F(o+164)+44-F(body+36);
 }
 if(x*x+y*y+z*z>6000000)return;
 for(int k=0;k<8;k++){
   u32 p=v+16*k;
   int edge=k&1?3:-3;
   H(p)=(short)((k&2?x:0)+(k&4?0:edge));
   H(p+2)=(short)((k&2?y:up?134:91)+(k&4&&!up?edge:0));
   H(p+4)=(short)((k&2?z:up?0:38)+(k&4&&up?edge:0));
   H(p+6)=0;W(p+8)=0;W(p+12)=0xe2faffff;
 }
#define CMD(a,b) do{W(d)=a;W(d+4)=b;d+=8;}while(0)
 CMD(0xe7000000,0);CMD(0xb6000000,0x23000);CMD(0xfcffffff,0xfffe793c);
 CMD(0x04700080,v);CMD(0xbf000000,0x000a14);CMD(0xbf000000,0x141e0a);
 CMD(0xbf000000,0x28323c);CMD(0xbf000000,0x3c4632);
 CMD(0xb7000000,0x22000);CMD(0xb8000000,0);
 ((void(*)(u32,int))0x8027b904)(buf,1);
}
