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
#define FALL 0x0100088c
#define ART 0x80764000u
typedef struct { u32 body,area,slot,tick,avatar,roll; float speed; unsigned char mode, surface, cool, arm, air, spin, climb, boost; u16 heading; } Ride;
_Static_assert(sizeof(Ride)<=64,"ride stride");
#define R (*(volatile Ride *)(0x80763f00u+64*i))
static void set(u32 act) {
  ((int(*)(u32,u32,u32))0x80252cf4)(P,act,0);
}
static int rolling(unsigned act) {
  return act==FALL || act==IDLE || act==WALK || act==0x0400044a ||
    act==0x04000445 || act==0x0c00023d || act==0x04000471 ||
    act==0x0c000232 || act==0x00000443 || act==0x00000444;
}
static int match(int i,u32 body) {
  return R.body && R.body==body && R.slot==i && R.avatar==B(0x80580004+i)
    && FRAME-R.tick<=1;
}
static int bikeInput(int i,u32 ctrl) {
  u32 body=W(P+136);
  u16 tap=H(ctrl+18),down=H(ctrl+16);
  unsigned a=ACT&511;
  int crouch=(a>=0x20 && a<=0x24)||a==0x48||a==0x59;
  if (!match(i,body) || R.area!=W(P+144)) R.body=0;
  if(W(P+124)||W(P+132)||H(P+174)<0x100 || (R.body&&!rolling(ACT))) {
    R.body=0;
    return 0;
  }
  if(!R.body) {
    if(!(tap&0x4000) || (tap&0x8000) ||
       !(crouch || ((down&0x2000)&&(ACT==IDLE||ACT==WALK)))) return 0;
    if(F(P+108)-F(P+64)<195) return 0;
    R.body=body; R.slot=i; R.area=W(P+144);
    R.avatar=B(0x80580004+i); R.speed=SPEED>0?SPEED:0; R.roll=0;
    set(IDLE);
    ((void(*)(u32,u32))0x8031eb00)(0x04568081,body+84);
  }
  R.tick=FRAME;
  H(ctrl+16)&=~0x2000;
  H(ctrl+18)&=~0x6000;
  if(tap&0x8000) {
    R.body=0;
    H(ctrl+18)&=~0x8000;
    set(0x03000880);
    F(P+76)=46;
    SPEED=R.speed*.75f;
    return 1;
  }
  if(ACT==FALL) return 1;
  float throttle=F(ctrl+12);
  float goal=throttle>6 ? throttle*.83f : 0;
  if(goal>49) goal=49;
  float speed=R.speed;
  if(SPEED<2 && speed>12) speed=6;
  speed=goal>speed? (speed+4<goal?speed+4:goal) : (speed-5>goal?speed-5:goal);
  if(goal>0) {
    if(ACT!=WALK) set(WALK);
    // Let the engine finish steering. Avoid the on-foot skid turn.
    int diff=(short)(H(P+36)-YAW);
    if(F(P+32)>4) YAW+=diff>3600?3600:diff< -3600?-3600:diff;
    if(diff>20500||diff< -20500) speed=12;
  } else if(speed<=1 && ACT!=IDLE) set(IDLE);
  R.speed=SPEED=speed;
  R.roll+=(int)(speed*64);
  return 1;
}
extern u32 frame(u32,u32);
#define ROT(j,k) H(v+6+6*(j)+2*(k))
static int bikePose(int i,u32 body,u32 a) {
  if(!match(i,body)) return 0;
  if((R.avatar==4 && !rolling(ACT)) || W(P+124)||W(P+132)) {R.body=0;return 0;}
  u32 v=frame(body,a);
  if(!v){R.body=0;return 0;}
  for(int j=0;j<63;j++) H(v+2*j)=0;
  H(v+2)=320;
  ROT(0,1)=16384;
  ROT(1,2)=16384;
  ROT(2,2)=2600;
  ROT(3,2)=-2600;
  for(int j=4;j<=8;j+=4) {
    int s=j==4?1:-1;
    ROT(j,2)=-16384;
    ROT(j+1,2)=24500;
    ROT(j+1,1)=s*2800;
    ROT(j+2,2)=9900;
    ROT(j+8,2)=-16384;
    ROT(j+9,1)=-s*6300;
    ROT(j+9,2)=-28500;
    ROT(j+10,2)=12100;
    ROT(j+11,2)=16384;
  }
  H(body+28)=YAW;
  H(body+26)=H(body+30)=0;
  return 1;
}
#define BASH 0x00800457
#define ROLL 0x0080045a
#define DIVE 0x0188088a
#define META (0x805a8000u+4096*i)
#define DASH B(META+24)
#define BALL B(META+44)
#define VY F(P+76)
#define sn(y) F(0x80386000u+(((u16)(y))>>4)*4)
#define cs(y) F(0x80387000u+(((u16)(y))>>4)*4)
extern int wall(float,float,float);
extern void impactEnemies(int);
#include "vehicle.h"
enum {GROUND,VERTICAL,CEILING,GRIP};
static int ahead(int yaw,float h) {
  return wall(F(P+60)+32*sn(yaw),F(P+64)+h,F(P+68)+32*cs(yaw));
}
static void reset(int i,u32 body,int id) {
  R.body=body; R.slot=i; R.avatar=id; R.area=W(P+144);
  R.speed=SPEED>0?SPEED:0; R.roll=0;
  R.surface=R.cool=R.mode=R.arm=R.air=R.spin=R.climb=R.boost=0;
}
static void release(int i,int jump) {
  int top=R.surface==CEILING;
  R.surface=R.spin=BALL=0;
  R.cool=7;
  YAW=R.heading+(top?0:32768);
  SPEED=jump?36:8;
  VY=jump&&!top?52:-12;
}
static int traverse(int i,u32 ctrl) {
  int tap=H(ctrl+18), mag=F(ctrl+12)>8;
  int grip=R.surface==GRIP;
  if(ACT!=FALL) set(FALL);
  H(ctrl+18)&=~0xe000;
  H(ctrl+16)&=~0x2000;
  if((tap&0x8000)||(!mag&&!grip&&!R.spin)) {
    release(i,tap&0x8000);
    return 1;
  }
  int yaw=R.heading;
  if(R.surface==CEILING) {
    if(!W(P+100)||F(P+108)-F(P+64)>215||ahead(yaw,94)){
      release(i,0); return 1;
    }
    int diff=(short)(H(P+36)-yaw);
    if(mag) R.heading=yaw+=diff>1700?1700:diff< -1700?-1700:diff;
    YAW=yaw; SPEED=42; VY=5;
  } else {
    if(!ahead(yaw,66)) {
      R.surface=R.spin=BALL=0; R.cool=5;
      YAW=yaw; VY=32; SPEED=28; return 1;
    }
    if(W(P+100)&&F(P+108)-F(P+64)<195) {
      if(grip){VY=-6;SPEED=0;return 1;}
      // Crest an inside corner by reversing direction onto its underside.
      R.surface=CEILING; R.heading=yaw+32768;
      YAW=R.heading; SPEED=38; VY=5; return 1;
    }
    int x=(short)H(ctrl), y=(short)H(ctrl+2);
    if(grip&&(tap&0x4000))R.climb=7;
    YAW=yaw; SPEED=0;
    if(grip && (x>14||x< -14)){
      int side=yaw+(x>0?-16384:16384);
      if(!ahead(side,66)){YAW=side; SPEED=12;}
    }
    VY=grip?(R.climb?18:y>12?10:y< -12?-10:0):R.spin?40:32;
    if(R.climb)R.climb--;
    // Keep the native air step for collision, gravity, floors and hazards.
    H(ctrl)=H(ctrl+2)=0;
    F(ctrl+4)=F(ctrl+8)=F(ctrl+12)=0;
    if(VY<0&&F(P+64)-F(P+112)<16) release(i,0);
  }
  if(R.spin){
    W(P+4)|=0x200000; impactEnemies(0);
    if(!--R.spin)release(i,0);
  }
  return 1;
}
static int ram(int i,u32 ctrl) {
  int tap=H(ctrl+18);
  if(ACT!=FALL) R.air=R.boost=0;
  if(R.air && !R.cool && (tap&0x4000) && F(ctrl+12)>8) {
    R.air=0; R.boost=14;
    H(ctrl+18)&=~0x4000;
  }
  int hit=(ACT==BASH && DASH)||(ACT==WALK && SPEED>=18 && (tap&0x4000));
  if(!hit&&!R.boost)return 0;
  if(!R.boost) R.heading=YAW;
  YAW=R.heading;
  R.arm=1;
  if(ahead(YAW,65)||wall(F(P+60)+64*sn(YAW),F(P+64)+65,F(P+68)+64*cs(YAW))) {
    set(FALL); DASH=R.boost=R.arm=0; R.air=1; R.cool=3;
    SPEED=-30; VY=54; W(P+8)|=0x10001;
    H(ctrl+18)&=~0x4000;
    ((void(*)(u32,u32))0x8031eb00)(0x502c8080,W(P+136)+84);
    return 1;
  }
  if(R.boost) {
    --R.boost; SPEED=49; VY=6;
    W(P+4)|=0x100000; impactEnemies(0);
    return 1;
  }
  return 0;
}
int rideInput(int i,u32 ctrl) {
  int id=B(0x80580004+i), tap=H(ctrl+18);
  int family=id>=10&&id<=12;
  u32 body=W(P+136);
  if(!(family||id==6||id==4)||W(P+124)||W(P+132)||H(P+174)<0x100||
      (ACT&0x7000)||(ACT&0x1c0)>=0xc0) {
    R.body=0; R.arm=0; return 0;
  }
  if(!match(i,body)||R.area!=W(P+144))reset(i,body,id);
  R.tick=FRAME; R.arm=0;
  if(R.cool)R.cool--;
  if(id==4) {
    if(!R.mode&&!R.air&&!R.boost&&ACT==WALK&&SPEED>=18&&(H(ctrl+16)&0x2000)) {R.body=0;int b=bikeInput(i,ctrl);if(b&&R.body)R.mode=BIKE;return b;}
    if(R.mode!=BIKE && ram(i,ctrl)) return 1;
    // The cruiser uses a separate lifetime, ending at dismount.
    if(R.mode!=BIKE) {
      if(R.air||R.boost||R.arm)return 0;
      R.body=0;
    }
    int result=bikeInput(i,ctrl);
    if(result&&R.body)R.mode=BIKE;
    return result;
  }
  if((tap&0x800)&&(!family||R.mode||F(P+108)-F(P+64)>190)){
    H(ctrl+18)&=~0x800;
    if(R.surface)release(i,0);
    R.mode=family?(R.mode==BOARD?PLANE:R.mode==PLANE?FOOT:R.mode+1):R.mode?FOOT:SKATES;
    if(R.mode==PLANE){R.heading=YAW;R.boost=8;}
    R.speed=SPEED>0?SPEED:0;
  }
  if(R.mode==PLANE) {
    // Use the ordinary air step for level geometry and water transitions.
    if(ACT!=FALL)set(FALL);
    float power=F(ctrl+12);
    if(power>6 && F(P+32)>2) {
      int turn=(short)(H(P+36)-R.heading);
      R.heading+=turn>2350?2350:turn< -2350?-2350:turn;
    }
    YAW=R.heading;
    float target=power>6?power*1.14f:0;
    if(target>72)target=72;
    if(R.speed<target)R.speed=R.speed+6<target?R.speed+6:target;
    else R.speed=R.speed-5>target?R.speed-5:target;
    if(ahead(YAW,65))R.speed=0;
    SPEED=R.speed;
    F(P+72)=F(P+88)=SPEED*sn(YAW);
    F(P+80)=F(P+92)=SPEED*cs(YAW);
    int keys=H(ctrl+16);
    VY=(keys&0x2000)?-26:(keys&0x8000)||R.boost?32:0;
    if(R.boost)R.boost--;
    if(VY>0 && F(P+108)-F(P+64)<195)VY=0;
    if(VY<=0 && F(P+64)-F(P+112)<30)VY=4;
    H(ctrl+16)&=~0xa000;
    H(ctrl+18)&=~0xe000;
    return 1;
  }
  if(R.surface)return traverse(i,ctrl);
  int spin=id==6&&ACT==ROLL&&DASH;
  int moving=(R.mode==BOARD||R.mode==SKATES)&&F(ctrl+12)>8&&
      (ACT==WALK||ACT==FALL||(ACT&0x800))&&SPEED>8;
  int grab=id==6&&(ACT==DIVE||ACT==BASH||ACT==0x00800380||
      ((tap&0x4000)&&(ACT==WALK||ACT==IDLE||(ACT&0x800))));
  if(!R.cool&&(spin||moving||grab)&&ahead(YAW,66)){
    R.heading=YAW; R.surface=spin||moving?VERTICAL:GRIP;
    R.spin=spin?DASH:0; R.climb=4; DASH=B(META+40)=0;
    return traverse(i,ctrl);
  }
  if(R.mode==SKATES)R.speed=SPEED;
  if(!family||!R.mode)return 0;
  if(ACT==WALK||ACT==IDLE){
    int board=R.mode==BOARD;
    float goal=F(ctrl+12)*(board?1.06f:.95f);
    if(goal>65)goal=65;
    float step=board?3:6;
    if(R.speed<goal)R.speed=R.speed+step>goal?goal:R.speed+step;
    else R.speed=R.speed-step<goal?goal:R.speed-step;
    if(goal>5){
      int d=(short)(H(P+36)-YAW), limit=board?850:2600;
      if(ACT!=WALK)set(WALK);
      if(F(P+32)>4)YAW+=d>limit?limit:d< -limit?-limit:d;
    }
    SPEED=R.speed; R.roll+=(int)(R.speed*64);
  }
  return 0;
}
int ridePose(int i,u32 body,u32 a) {
  if(!match(i,body))return 0;
  if(R.mode==SKATES&&ACT==WALK&&SPEED>10&&F(P+32)>16) {float goal=F(P+32)*1.85f;if(goal>57)goal=57;if(SPEED<goal)SPEED=SPEED+4<goal?SPEED+4:goal;}
  if(R.mode==BIKE||R.mode==PLANE)return bikePose(i,body,a);
  if(R.arm && ACT==FALL){
    u32 v=frame(body,a);
    if(v){ROT(2,0)+=6100;ROT(9,1)-=4000;ROT(10,2)-=11900;}
    H(body+26)=4100;
    return 1;
  }
  if(R.avatar==6)BALL=R.spin!=0;
  if(R.spin){
    H(body+26)=FRAME*12200; H(body+28)=R.heading;
    F(body+36)+=55; return 1;
  }
  if(!R.surface&&R.mode!=BOARD&&!(R.mode==SKATES&&ACT==WALK&&SPEED>8))return 0;
  if(!R.surface && !(ACT==WALK||ACT==IDLE||ACT==FALL||(ACT&0x800))) return 0;
  if(R.surface){
    int top=R.surface==CEILING;
    H(body+28)=R.heading;
    H(body+26)=top?0:-16384; H(body+30)=top?32768:0;
    if(top) F(body+36)=F(P+108)-4;
    else {
      F(body+36)+=64;
      F(body+32)+=38*sn(R.heading);
      F(body+40)+=38*cs(R.heading);
    }
  }
  u32 v=frame(body,a);
  if(v){
    int wave=(int)(sn(FRAME*3600)*5800);
    int grip=R.surface==GRIP;
    H(v+2)=R.mode==BOARD?220:160;
    ROT(2,2)=grip?2700:4900;
    for(int j=4;j<=8;j+=4){
      int s=j==4?1:-1;
      ROT(j+1,2)=grip?26000+s*wave:18000-s*wave;
      ROT(j+1,1)=s*(grip?2400:5700);
      ROT(j+2,2)=grip?3100:5600;
      ROT(j+9,1)=s*(R.mode==BOARD?6200:3600);
      ROT(j+9,2)=-30000+(R.mode==BOARD?s*4300:s*wave);
      ROT(j+10,2)=7200;
    }
  }
  return 1;
}
void rideDraw(int i,u32 body) {
  if(!match(i,body))return;
  void (*append)(u32,int)=(void*)0x8027b904;
  if(R.mode==BIKE){
    append(W(ART),1);
    append(W(ART+4+4*((R.roll>>10)&3)),1);
    if(R.avatar==4)append(W(ART+20),1);
  }else if(R.mode==PLANE)append(W(ART+44),1);
  else if(R.mode==BOARD)append(W(ART+24),1);
  else if(R.mode==SKATES&&!BALL&&(R.surface||R.speed>8))
    append(W(ART+((FRAME&1)?28:40)),1);
}
