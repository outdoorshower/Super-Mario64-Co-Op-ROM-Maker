// Equipment and traversal state belongs to the controller slot.
typedef unsigned int u32;
typedef unsigned short u16;
#define W(x) (*(volatile u32 *)(x))
#define H(x) (*(volatile u16 *)(x))
#define B(x) (*(volatile unsigned char *)(x))
#define F(x) (*(volatile float *)(x))
#define P 0x8033b170u
#define ACT W(P+12)
#define SPEED F(P+84)
#define YAW H(P+46)
#define FRAME W(0x8032d5d4u)
#define WALK 0x04000440
#define IDLE 0x0c400201
#include "vehicle.h"
#include "shoulders.h"
#define BODY W(P+136)
#define AREA W(P+144)
#define ID B(0x80580004+i)
#define ART 0x80720000u
#define AVATAR (0x805a8000u+4096*i)
#define POOL 0x8033d488u
#define BACK 0x01000883
#define TANK 0x8064e700u
#define ROT(j,k) H(v+6+6*(j)+2*(k))
typedef struct {
 u32 body,area,id,tick,jet,heading,breath,slam,shock,trick,age,seed,ring;
 float speed,bank,heave,drift,px,pz;
 u32 flames[5],airborne,repeat,fireNow,scaled;
 float original[3];
} State;
_Static_assert(sizeof(State)<=128,"stride");
#define S (*(volatile State*)(0x8071f000u+i*128))
extern int mine(u32),target(u32),wall(float,float,float);
extern void scale(u32,float),position(u32,float,float,float),retire(u32),sound(u32,u32);
extern u32 effect(u32,u32),frame(u32,u32);
static float sn(u16 a){return F(0x80386000u+(a>>4)*4);}
static float cs(u16 a){return F(0x80387000u+(a>>4)*4);}
static float clip(float x,float hi){return x>hi?hi:x< -hi?-hi:x;}
static void action(u32 act){((int(*)(u32,u32,u32))0x80252cf4)(P,act,0);}
static int own(u32 o){return mine(o)&&W(o+0x114)==0x44524147;}
static void endRing(int i){
 if(own(S.ring))retire(S.ring);
 S.ring=0;
}
void rearRestore(u32 body,int i){
 if(S.scaled==0x52454152 && S.body==body && body>=0x80000000u && body<0x807ffda0u)
   for(int k=0;k<3;k++)F(body+44+k*4)=S.original[k];
 S.scaled=0;
}
static void clear(int i){
 rearRestore(S.body,i);
 endRing(i);
 for(int j=0;j<5;j++)if(own(S.flames[j]))retire(S.flames[j]);
 for(int j=0;j<128;j+=4)W(0x8071f000u+i*128+j)=0;
}
void winterReset(void){W(0x8071f500u)=0;for(int i=0;i<4;i++)clear(i);}
static void hit(float x,float y,float z,float r,int burn){
 for(u32 o=POOL;o<POOL+240*0x260;o+=0x260){
  if(!target(o)||W(o+0x134))continue;
  float dx=F(o+160)-x,dy=F(o+164)+60-y,dz=F(o+168)-z;
  if(dx*dx+dy*dy+dz*dz>r*r||wall(x+dx*.5f,y,z+dz*.5f))continue;
  W(o+0x134)=burn?0xc001:0xc004;F(o+176)=burn?22:47;
 }
}
static void fire(int i){
 float s=sn(YAW),c=cs(YAW);
 int end=0;
 for(int j=0;j<5;j++){
  u32 o=S.flames[j];float d=145+86*j,x=F(P+60)+s*d,z=F(P+68)+c*d,y=F(P+64)+264-34*j+sn(FRAME*4500+j*3000)*12;
  if(!S.breath||end||j>14-S.breath||wall(x,y,z)){
   if(own(o))retire(o);
   S.flames[j]=0;end=1;continue;
  }
  if(!own(o)){
   S.flames[j]=o=effect(BODY,0x7a);if(!o)continue;
   W(o+0x114)=0x44524147;H(o+2)&=~4;
  }
  W(o+20)=W(0x80596300)==0x001b0501?0x80596300+128*((FRAME+j)&7):0x807b61c0;
  // Grow the cone toward the far end without allocating extra objects.
  scale(o,4.9f+j*.82f);position(o,x,y,z);hit(x,y,z,164+20*j,1);
 }
 if(S.breath)S.breath--;
}
static void steer(int i,u32 ctrl,int water){
 float stick=F(ctrl+12),limit=water?78:69;
 float goal=stick*(water?1.32f:1.2f);
 if(water&&(H(ctrl+16)&0x8000))goal=limit;
 if(water&&(H(ctrl+16)&0x2000))goal=0;
 if(goal>limit)goal=limit;
 int turn=stick>6?(short)(H(P+36)-S.heading):0;
 float delta=clip(turn,(water?2450:1960)-S.speed*12);
 S.bank+=(delta*.001f-S.bank)*.22f;
 S.heading+=(int)delta;
 goal*=1-.085f*(S.bank<0?-S.bank:S.bank);
 S.speed+=clip(goal-S.speed,goal>S.speed?2.45f:water&&(H(ctrl+16)&0x2000)?5:1.55f);
 YAW=S.heading;
}
#include "party.inc"
#include "rear.inc"
#include "mounts.inc"
#include "tail.inc"
#define JET_JUMP 0x01000889u
// A current-frame mount owns attacks, including the native water jump.
int jetTrigger(int i){
 if(!S.jet||S.tick!=FRAME||S.body!=BODY||S.area!=AREA)return -1;
 return S.fireNow;
}
static void jetMotion(int i,u32 ctrl,int tap){
 steer(i,ctrl,1);
 S.px+=(S.speed*sn(S.heading)-S.px)*.31f;
 S.pz+=(S.speed*cs(S.heading)-S.pz)*.31f;
 if(S.repeat)S.repeat--;
 S.fireNow=(tap&0x4000)||((H(ctrl+16)&0x4000)&&!S.repeat);
 if(S.fireNow)S.repeat=4;
 H(ctrl+18)&=~0xe000;
 int level=(short)H(P+118);
 if(S.airborne){
   // Catch the descent just before the engine switches to plunge recovery.
   if(F(P+76)<=0&&F(P+64)+F(P+76)<=level-76&&F(P+112)<level-80){
     action(0x380022c0);F(P+64)=level-80;
     S.airborne=0;S.heave=F(P+76)=0;W(P+8)|=0x40;
   }
 }else if((tap&0x8000)&&F(P+64)>=level-112&&F(P+108)>level+120){
   action(JET_JUMP);S.airborne=1;F(P+76)=52;S.heave=0;
   sound(0x04378081,BODY);
 }
 if(S.airborne){
   SPEED=S.speed;F(P+72)=F(P+88)=S.px;F(P+80)=F(P+92)=S.pz;
 }
}
// Attack uses the render yaw only. Steering and board speed stay live.
#define BOARD_SPIN 5
void boardSpin(int i){
 if(S.trick!=BOARD_SPIN){S.trick=BOARD_SPIN;S.age=0;}
}
int winterInput(int i,u32 ctrl,int wet){
 if(S.body!=BODY||S.area!=AREA||FRAME-S.tick>2){
  clear(i);S.body=BODY;S.area=AREA;S.heading=YAW;S.seed=(FRAME+37)*(i+1);
 }
 if(S.id!=ID){endRing(i);S.breath=S.slam=S.trick=S.shock=0;S.id=ID;if(!S.jet)S.speed=0;}
 S.tick=FRAME;
 W(0x8071f550u+4*i)=0;
 if(tailInput(i,ctrl,wet)){W(0x8071f550u+4*i)=BODY;return 1;}
 int tap=H(ctrl+18),held=H(ctrl+16);
 if((!wet&&(tap&0x4000)&&rearBoard(i,ctrl))||mountInput(i,ctrl,wet))tap&=~0x4000;
 if(S.flames[0]&&(ID!=20||wet||W(P+124)||vehicle(i,BODY))){S.breath=0;fire(i);}
 if(wet)S.airborne=0;
 if((!wet&&!(S.airborne&&ACT==JET_JUMP))||H(P+174)<0x100||ON_TOP(i)||W(P+124)||W(P+132))
   S.jet=S.airborne=S.repeat=S.fireNow=0;
 else{
  if(tap&0x800){
   S.jet^=1;S.airborne=S.repeat=S.fireNow=0;S.speed=S.bank=S.px=S.pz=S.heave=0;S.heading=YAW;H(ctrl+18)&=~0xc00;
  }
  if(S.jet){
   jetMotion(i,ctrl,tap);
   return 1;
  }
 }
 if(!S.breath&&S.flames[0]){S.breath=0;fire(i);}
 if(wet||W(P+124)||W(P+132)||H(P+174)<0x100||ON_TOP(i)||vehicle(i,BODY)||(ACT&0x1c0)>=0xc0)return 0;
 int ground=ACT==WALK||ACT==IDLE||ACT==0x0c008220||ACT==0x0c008221||ACT==0x0c008222;
 if(ID==20){
  if((tap&0x8000)&&(held&0x2000)&&ground){
   action(BACK);F(P+76)=94;S.slam=1;H(ctrl+18)&=~0xa000;
  }
  if((tap&0x4000)&&!S.breath){S.breath=14;sound(0x50558080,BODY);}
  H(ctrl+18)&=~0x4000;
  if(S.breath)fire(i);
 }else if(ID>=21&&ID<=25){
  if(ground){
   if(S.speed<1)S.heading=YAW;
   steer(i,ctrl,0);
   if(S.speed>3&&ACT==IDLE)action(WALK);
   SPEED=S.speed;
   if(tap&0x8000){
    action(0x03000880);F(P+76)=77;H(ctrl+18)&=~0x8000;
    S.seed=S.seed*1664525u+1013904223u+FRAME;
    S.trick=1+(S.seed>>30);S.age=0;sound(0x04378081,BODY);
   }
  }
 }
 return 0;
}
int jetStep(int i,u32 out){
 if(!S.jet||S.body!=BODY||S.tick!=FRAME||S.area!=AREA)return 0;
 float goal=(short)H(P+118)-80;
 S.heave=clip(S.heave*.56f+(goal-F(P+64))*.32f,45);
 F(out)=S.px;F(out+4)=S.heave;F(out+8)=S.pz;
 H(P+44)=0;YAW=S.heading;return 1;
}
static void boss(int i,u32 body){
 if(ACT==BACK&&!S.slam){S.slam=1;F(P+76)=92;}
 if(S.shock)S.shock--;
 if(S.slam&&!(ACT&0x800)){
  if(!(ACT&0x7000)){
   endRing(i);
   u32 o=S.ring=effect(body,0x7a);
   if(o){
    u32 node=0x8071f300u+32*i;
    W(node)=0x001b0101;W(node+4)=W(node+8)=node;W(node+20)=W(ART+120);
    W(o+0x114)=0x44524147;W(o+20)=node;H(o+2)&=~4;
    position(o,F(P+60),F(P+64)+2,F(P+68));
   }
   W(TANK)=body;W(TANK+4)=AREA;W(TANK+8)=FRAME;W(TANK+12)=1<<i;
   for(int k=0;k<3;k++)F(TANK+16+4*k)=F(P+60+4*k);
   ((void(*)(int,int,int))0x8028aef0)(220,20,-32768);
   sound(0x306e2080,body);S.shock=14;W(P+8)|=0x50013;
   hit(F(P+60),F(P+64)+55,F(P+68),640,0);
  }
  S.slam=0;
 }
 if(S.shock&&own(S.ring))scale(S.ring,1+(14-S.shock)*.2f);
 else if(S.ring)endRing(i);
 // Use native 44-joint animations, advancing independently of the player's saved action.
 int anim=S.breath?6:S.slam?7:S.shock?8:ACT==WALK?13:12;
 u32 src=W(0x807183a8+4*anim)|0x80000000u;
 if(src<0x80704300||src>=0x807183a8||H(src+10)!=44)return;
 u32 tmp=AVATAR+256,idx=tmp+64,v=tmp+640;
 if(W(body+60)!=tmp)W(AVATAR+4)=W(body+60);
 for(int j=0;j<24;j+=4)W(tmp+j)=W(src+j);
 W(tmp+12)=v&0xffffff;W(tmp+16)=idx&0xffffff;
 int t=S.breath?25+2*(14-S.breath):S.slam?20:S.shock?14-S.shock:FRAME%H(src+8);
 for(int j=0;j<135;j++){
  u32 p=(W(src+16)|0x80000000u)+4*j;
  int n=H(p),off=H(p+2)+(t<n?t:n-1);
  H(v+2*j)=H((W(src+12)|0x80000000u)+2*off);W(idx+4*j)=0x10000+j;
 }
 H(v)=H(v+4)=0;H(v+2)=S.jet?245:S.slam?152:H(v+2);
 W(body+60)=tmp;
}
void winterPose(int i,u32 body){
 if(!body||S.body!=body)return;
 extern void squadPose(int,u32);squadPose(i,body);
 if(ID==20)boss(i,body);
 if(T.owner==i+1&&T.player==body&&ID!=3&&ID!=9&&ID<20){
  u32 v=W(body+60)==AVATAR+256?AVATAR+768:frame(body,AVATAR);
  if(v){
   ROT(2,2)=-1600;
   for(int j=4;j<=8;j+=4){
    ROT(j,2)=-16384;ROT(j+1,1)=j==4?4500:-4500;
    ROT(j+1,2)=18800;ROT(j+2,2)=4200;
   }
  }
 }
 if(ROOF_NPC.rider==i+1){roofPose(i,body);return;}
 if(ON_TOP(i)&&SEATED(i).rear){rearPose(i,body,SEAT(1).passenger==i+1);return;}
 if(S.jet){
  F(body+36)+=27+sn(FRAME*4100)*3;
  H(body+26)=-S.speed*13+sn(FRAME*4100)*510;H(body+28)=S.heading;H(body+30)=(int)(S.bank*1900);
  if(ID==9){
   // The wheeled rig has seven joints, not the humanoid hip chain.
   u32 v=AVATAR+768;
   if(W(body+60)==AVATAR+256){
    for(int k=0;k<24;k++)H(v+2*k)=0;
    B(AVATAR+61)=135;H(v+2)=230;
    ROT(2,0)=1600;ROT(4,0)=-1300;ROT(5,0)=ROT(6,0)=-6700;
    ROT(5,2)=2200;ROT(6,2)=-2200;
   }
  }else if(ID<20||ID==26){
   int rig=ID==26?12:ID;
   u32 v=W(body+60)==AVATAR+256?AVATAR+768:frame(body,AVATAR);
   if(!v)return;
   if(ID==15){
    extern void silkRide(u32,int);
    silkRide(v,BIKE);H(v+2)=375;H(v+4)=-35;return;
   }
   if(ID==3){
    for(int j=0;j<63;j++)H(v+2*j)=0;
    H(v+2)=365;ROT(0,1)=ROT(1,2)=16384;ROT(2,2)=2300;
    ROT(7,2)=ROT(11,2)=-9300;ROT(14,2)=ROT(20,2)=-7600;
    ROT(15,2)=ROT(21,2)=8500;return;
   }
   static const short hip[]={278,321,388,0,410,287,410,291,299,0,295,300,428,356,312,0,350,350,350,350};
   for(int j=0;j<63;j++)H(v+2*j)=0;
   H(v+2)=hip[rig];H(v+4)=rig==12?0:-95;
   ROT(0,1)=16384;ROT(1,2)=16384;ROT(2,2)=3400;ROT(3,2)=-3200;
   for(int j=4;j<=8;j+=4){
    int sign=j==4?1:-1;
    ROT(j,2)=-16384;ROT(j+1,1)=sign*2300;ROT(j+1,2)=rig==12?25300:29000;ROT(j+2,2)=7000;
    ROT(j+8,2)=-16384;ROT(j+9,1)=-sign*5500;
    int fold=(ID==5||ID==7||ID==8||ID==10||ID==11||ID==14)?5000:1200;
    ROT(j+9,2)=-28000-fold;ROT(j+10,2)=12200+fold+((ID==5||ID==7)?7000:0);ROT(j+11,2)=15800;
   }
  }
 }else if(ID>=21&&ID<=25&&!vehicle(i,body)){
  if(S.trick==BOARD_SPIN){
   if((ACT&0x21c0)>=0xc0||ON_TOP(i)||H(P+174)<0x100){S.trick=0;return;}
   H(body+28)+=++S.age*4096;
   hit(F(P+60),F(P+64)+42,F(P+68),142,0);
   if(S.age>=16)S.trick=0;
   return;
  }
  if(!(ACT&0x800)){S.trick=0;H(body+30)=(int)(S.bank*1300);}
  if(S.trick&&ID>=24)hit(F(P+60),F(P+64)+42,F(P+68),142,0);
  if(S.trick&&ID<24){
   int t=++S.age;if(t>32)t=32;
   int angle=t*2048;
   if(S.trick==1||S.trick==4)H(body+28)+=angle;
   if(S.trick==2||S.trick==3)H(body+26)=S.trick==2?angle:-angle;
   if(S.trick==4)H(body+30)=angle;
   if(S.trick!=1)F(body+36)+=68*(1-cs(angle));
   hit(F(P+60),F(P+64)+42,F(P+68),142,0);
  }
 }
}
void winterDraw(int i,u32 body){
 if(S.body!=body||FRAME-S.tick>1||S.id!=ID)return;
 void(*append)(u32,int)=(void*)0x8027b904;
 if(S.jet&&ID<27){
  int color=ID==26?12:ID==25?9:ID==24?21:ID;
  append(W(ART+4*color),1);append(W(ART+96),1);
  if(!S.airborne&&S.speed>12)append(W(ART+100+4*((FRAME>>1)&3)),1);
 }
 if(ID==20&&S.shock&&!S.ring)append(W(ART+120),1);
 if(ID>=21&&ID<=23){
  int k=S.trick==BOARD_SPIN?1:S.trick?(S.age<5?1:2+(S.trick-1)%3):S.bank>.35f?1:S.bank<-.35f?2:0;
  append(W(ART+128+20*(ID-21)+4*k),1);
 }
}
// Expanding the switch tree leaves a smaller temporary list arena on some maps.
// Only the CPU's 12-byte master-list links live here. RSP data stays in its own pool.
u32 renderLink(u32 pool,int bytes){
 const u32 scratch=0x8075d000;
 if(W(pool+4)+bytes<=W(pool)){
  W(scratch)=16;
  return ((u32(*)(u32,int))0x80278ab8)(pool,bytes);
 }
 if(W(scratch+4)!=FRAME||W(scratch+8)!=pool){W(scratch)=16;W(scratch+4)=FRAME;W(scratch+8)=pool;}
 u32 pos=W(scratch);
 if(pos<16||pos+bytes>0x3000)pos=16;
 W(scratch)=pos+bytes;return scratch+pos;
}
#include "wardrobe.inc"
