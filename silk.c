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
static void shoot(int i){
 float sx=sn(YAW),sz=cs(YAW);
 S.shot=9;S.reach=460;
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
 for(u32 o=0x8033d488u;o<0x8033d488u+240*0x260;o+=0x260){
   if(!target(o)||W(o+0x134))continue;
   float x=F(o+160)-X,y=F(o+164)-Y,z=F(o+168)-Z,d=x*sx+z*sz,l=x*sz-z*sx;
   if(d<0||d>=S.reach||l*l>10000||y*y>16900)continue;
   int blocked=0;
   for(float k=40;k<d;k+=56)if(wall(X+sx*k,Y+65,Z+sz*k)){blocked=1;break;}
   if(!blocked){best=o;S.reach=d;}
 }
 if(!best)return;
 S.enemy=best;S.pc=W(best+0x1cc);S.behavior=W(best+0x20c);
 S.flags=W(best+0x8c);S.interact=W(best+0x130);
 W(best+0x1cc)=STOP;W(best+0x8c)=1;W(best+0x130)=0;W(best+0x9c)=~0u;
 S.life=120;S.stage=BOUND;
}
static void fall(void){
 if(ACT!=FALL)((int(*)(u32,u32,u32))0x80252cf4)(P,FALL,0);
}
int silkInput(int i,u32 ctrl){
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
 int near=wall(X+32*sn(YAW),Y+65,Z+32*cs(YAW));
 if(!air&&S.mode!=CLING&&S.mode!=ZIP&&S.mode!=ROOF)S.mode=FREE;
 if((tap&0x8000)&&S.mode>=SWING&&S.mode<=ROOF){
   int m=S.mode;S.mode=FREE;S.cool=6;fall();
   if(m==CLING)YAW=S.heading+32768;
   SPEED=m==SWING?54:24;VY=m==ROOF||m==ZIP?-16:46;
 }else if(!S.cool&&near&&(held&0x2000)&&S.mode!=CLING&&S.mode!=ROOF){
   S.mode=CLING;S.heading=YAW;S.time=0;
 }else if(!air&&(held&0x2000)&&(tap&0x4000)&&roof){
   S.mode=ZIP;S.time=0;
 }else if(air&&(tap&0x8000)){
   S.mode=SWING;S.time=0;
 }else if(air&&(tap&0x2000)){
   S.mode=KICK;S.time=0;
 }else if(tap&0x4000){
   shoot(i);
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
   int x=(short)H(ctrl),y=(short)H(ctrl+2);
   YAW=S.heading;SPEED=0;VY=y>12?13:y< -12?-13:0;
   if(!wall(X+32*sn(YAW),Y+65,Z+32*cs(YAW))){S.mode=FREE;VY=28;SPEED=19;}
   else if(roof&&F(P+108)-Y<190&&y>12){S.mode=ROOF;YAW+=32768;}
   else if(x>15||x< -15){YAW+=x>0?-16384:16384;SPEED=10;}
 }else if(S.mode==SWING){
   int turn=(short)(H(P+36)-YAW);
   if(mag)YAW+=turn>1800?1800:turn< -1800?-1800:turn;
   SPEED=40+18*sn(t*1100);VY=12-22*cs(t*1100);
   if(t>=29||near){S.mode=FREE;VY=37;}
 }else{
   if(S.mode==KICK){VY=-53;SPEED=38;}
   else if(t>9){S.mode=FREE;return 1;}
   W(P+4)|=0x200000;impactEnemies(0);
 }
 return 1;
}
#define ROT(j,k) H(v+6+6*(j)+2*(k))
int silkPose(int i,u32 body,u32 a){
 int mode=S.mode;
 if(!mode&&!S.shot&&S.stage!=LIFT)return 0;
 u32 v=frame(body,a);
 if(!v)return 0;
 if(mode==CLING||mode==ROOF){
   int t=(int)(sn(FRAME*3600)*4800);
   H(body+26)=mode==CLING?-16384:32768;
   if(mode==CLING){H(body+28)=S.heading;F(body+36)+=65;}
   else F(body+36)=F(P+108)-5;
   ROT(5,2)=7000+t;ROT(9,2)=7000-t;
   ROT(13,2)=22600-t;ROT(17,2)=22600+t;ROT(14,2)=ROT(18,2)=10300;
 }else if(mode==KICK||(mode==STRIKE&&S.combo)){
   ROT(2,2)-=4300;ROT(13,2)=24200;ROT(14,2)=0;
   ROT(17,2)=20100;ROT(18,2)=14300;
 }else if(mode==SWING||mode==ZIP||S.stage==LIFT){
   ROT(5,2)=ROT(9,2)=500;ROT(6,2)=ROT(10,2)=0;
   ROT(13,2)=21100;ROT(14,2)=9800;
   ROT(17,2)=29300;ROT(18,2)=4000;
 }else{ROT(9,2)=15200;ROT(10,2)=0;}
 return 1;
}
// Two crossed ribbons in the avatar's local coordinates, buffered per frame.
void silkDraw(int i,u32 body){
 if(!S.shot&&S.mode!=SWING&&S.mode!=ZIP&&S.stage!=BOUND)return;
 u32 buf=0x807c0000u+1024*(i+4*(FRAME&1)),d=buf,v=buf+256;
 int up=S.mode==SWING||S.mode==ZIP;
 float y=up?S.mode==ZIP?F(P+108)-Y:425:80,z=up?S.mode==ZIP?0:306-20*(int)S.time:S.reach;
 float x=0;
 if(!up&&S.stage==BOUND&&valid(i)){
    u32 o=S.enemy;
    float dx=F(o+160)-X,dz=F(o+168)-Z;
    x=dx*cs(YAW)-dz*sn(YAW);z=dx*sn(YAW)+dz*cs(YAW);y=F(o+164)+44-Y;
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
