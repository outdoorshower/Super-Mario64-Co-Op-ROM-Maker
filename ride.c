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
#include "vehicle.h"
#include "shoulders.h"
typedef struct { u32 body,area,slot,tick,avatar,roll; float speed; unsigned char mode, surface, cool, arm, air, spin, climb, boost; u16 heading,pitch,bank; unsigned char loop,rollTime,right,land,prev; } Ride;
_Static_assert(sizeof(Ride)<=64,"ride stride");
#define R (*(volatile Ride *)(0x80763f00u+64*i))
static void set(u32 act) {
  ((int(*)(u32,u32,u32))0x80252cf4)(P,act,0);
}
static int match(int i,u32 body) {
  return R.body && R.body==body && R.slot==i && R.avatar==B(0x80580004+i)
    && FRAME-R.tick<=1;
}
extern u32 frame(u32,u32);
#define ROT(j,k) H(v+6+6*(j)+2*(k))
extern void silkRide(u32,int);
static int bikePose(int i,u32 body,u32 a) {
  if(!match(i,body)) return 0;
  if(R.avatar==3||R.avatar==9)return 0;
  u32 v=frame(body,a);
  if(!v)return 0;
  if(R.avatar==15){
    silkRide(v,R.mode);
    H(body+28)=YAW;H(body+26)=H(body+30)=0;
    return 1;
  }
  for(int j=0;j<63;j++) H(v+2*j)=0;
  H(v+2)=R.mode==BIKE && R.avatar<6 ? 236 : 320;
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
    if(R.mode==BIKE && ((R.avatar>=10 && R.avatar<=12)||R.avatar==26)){
      int turn=(R.roll>>10)&3;
      int pedal=turn==0?s:turn==2?-s:0;
      ROT(j+9,2)+=pedal*3400;
      ROT(j+10,2)+=pedal*2300;
      ROT(j+11,2)-=pedal*5700;
    }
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
enum {GROUND,VERTICAL,CEILING,GRIP};
static int ahead(int yaw,float h) {
  return wall(F(P+60)+32*sn(yaw),F(P+64)+h,F(P+68)+32*cs(yaw));
}
static void reset(int i,u32 body,int id) {
  R.body=body; R.slot=i; R.avatar=id; R.area=W(P+144);
  R.speed=SPEED>0?SPEED:0; R.roll=0;
  R.pitch=R.bank=R.loop=R.rollTime=R.land=R.prev=0;
  R.surface=R.cool=R.mode=R.arm=R.air=R.spin=R.climb=R.boost=0;
  if(id==6 && B(0x8071f486u)) R.mode=SKATES;
}
static __attribute__((section(".glide"),noinline)) void release(int i,int jump) {
  int grip=R.surface==GRIP && jump;
  if(R.spin && jump){
    DASH=3;
    H(META+28)=R.heading+32768;
  }
  int top=R.surface==CEILING;
  R.surface=R.spin=BALL=0;
  R.cool=7;
  YAW=R.heading+((top||grip)?0:32768);
  SPEED=grip?-29:jump?36:8;
  VY=jump&&!top?52:-12;
}
// Cover the gap between a glide step and the engine's wall collision.
// The near probe remains authoritative while hanging. A far hit only
// advances part of the current stride, never beyond the near probe.
static int __attribute__((section(".glide"),noinline)) gripContact(int yaw) {
  if(ahead(yaw,66)||ahead(yaw,116))return 1;
  if(SPEED<18 && ACT!=DIVE)return 0;
  float x=26*sn(yaw),z=26*cs(yaw);
  if(!wall(F(P+60)+x+32*sn(yaw),F(P+64)+66,F(P+68)+z+32*cs(yaw)))return 0;
  F(P+60)+=x; F(P+68)+=z;
  return 1;
}
#include "board.inc"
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
    if(grip){
      // A dive and a running slide both leave velocity in two places.
      F(P+72)=F(P+80)=F(P+88)=F(P+92)=0;
      SPEED=VY=0;
      H(P+44)=0;
    }
    if(!ahead(yaw,66)&&(!grip||!ahead(yaw,116))) {
      R.surface=R.spin=BALL=0; R.cool=5;
      YAW=yaw; VY=32; SPEED=28; return 1;
    }
    if(W(P+100)&&F(P+108)-F(P+64)<195 && (!grip||(short)H(ctrl+2)>=-12)) {
      if(grip){R.climb=0;return 1;}
      // Crest an inside corner by reversing direction onto its underside.
      R.surface=CEILING; R.heading=yaw+32768;
      YAW=R.heading; SPEED=38; VY=5; return 1;
    }
    int x=(short)H(ctrl), y=(short)H(ctrl+2);
    if(grip&&(tap&0x4000))R.climb=7;
    YAW=yaw; SPEED=0;
    if((grip || R.mode==SKATES) && (x>14||x< -14)){
      int side=yaw+(x>0?-16384:16384);
      if(!ahead(side,66)){YAW=side; SPEED=grip?39:30;}
    }
    VY=grip?(R.climb?48:y>12?39:y< -12?-39:0):R.spin?48:R.mode==SKATES?(y< -12?-38:SPEED>0&&y<12?0:44):32;
    if(R.climb)R.climb--;
    // Keep the native air step for collision, gravity, floors and hazards.
    H(ctrl)=H(ctrl+2)=0;
    F(ctrl+4)=F(ctrl+8)=F(ctrl+12)=0;
    if(VY<0&&F(P+64)-F(P+112)<16) release(i,0);
  }
  if(R.spin){
    W(P+4)|=0x200000; impactEnemies(2);
    if(!mag)release(i,0);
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
#define STUNT __attribute__((section(".stunt"),noinline))
static STUNT void cycle(int i,int id,int down) {
  // Skates remain the first selection for the glider.
  static const unsigned char modes[]={FOOT,SKATES,BIKE,BOARD,PLANE};
  int k=0;
  while(k<4 && modes[k]!=(R.mode==WAVE?BIKE:R.mode))k++;
  do k=(k+(down?4:1))%5;while((k==1&&id!=6)||(k==0&&id==6&&B(0x8071f486u)));
  if(R.surface)release(i,0);
  R.mode=id==14&&k==2?WAVE:modes[k];
  R.pitch=R.bank=R.loop=R.rollTime=R.land=R.prev=0;
  R.air=R.boost=R.spin=0;
  if(id==6)DASH=BALL=B(META+40)=0;
  if(R.mode==PLANE){R.heading=YAW;R.boost=8;}
  if(R.mode==BIKE && (ACT&511)>=0x20 && (ACT&511)<=0x24)set(IDLE);
  R.speed=SPEED>0?SPEED:0;
}
static STUNT void aerobatics(int i,u32 ctrl) {
  // Mask camera buttons while flying. Latch separately because the input
  // backend normally derives button edges from the previous held mask.
  int held=H(ctrl+16)&15, press=(held|H(ctrl+18))&15&~R.prev;
  R.prev=held;
  H(ctrl+16)&=~15; H(ctrl+18)&=~15;
  if(press&4){R.land=1;R.loop=R.rollTime=R.boost=0;}
  if(!R.land&&!R.loop&&!R.rollTime){
    if(press&8)R.loop=72;
    else if(press&3){R.rollTime=18;R.right=press&1;}
  }
  R.pitch=R.bank=0;
  if(R.land){
    VY=-28;
    SPEED=0;
    if(F(P+64)-F(P+112)<=32){R.mode=FOOT;R.land=0;}
  }else if(R.loop){
    int angle=(73-R.loop)*65536/72;
    R.pitch=-angle;
    SPEED=48*cs(angle);
    VY=58*sn(angle);
    if(SPEED<0){SPEED=-SPEED;YAW+=32768;}
    if((VY>0 && F(P+108)-F(P+64)<184) ||
       (VY<0 && F(P+64)-F(P+112)<42) || ahead(YAW,65)){
      R.loop=R.pitch=0;SPEED=VY=0;YAW=R.heading;
    }else R.loop--;
  }else if(R.rollTime){
    int angle=(19-R.rollTime)*65536/18;
    R.bank=R.right?-angle:angle;
    R.rollTime--;
    W(P+4)|=0x200000;
    impactEnemies(0);
  }
  F(P+72)=F(P+88)=SPEED*sn(YAW);
  F(P+80)=F(P+92)=SPEED*cs(YAW);
}
extern int carryScene(int,u32);
int rideInput(int i,u32 ctrl) {
  int id=B(0x80580004+i), tap=H(ctrl+18);

  u32 body=W(P+136);
  if(id==1||id==2||id==4||id==5||(id>=16&&id!=20)){tap&=~0x400;H(ctrl+18)&=~0x400;}
  if(R.mode==BIKE && R.body==body && R.avatar==id && carryScene(i,ACT) &&
      H(P+174)>=0x100 && !(ACT&0x2000)){
    R.tick=FRAME; R.area=W(P+144); return 1;
  }
  if(id>=27||W(P+124)||W(P+132)||H(P+174)<0x100||
      (ACT&0x7000)||(ACT&0x1c0)>=0xc0) {
    // Let native knockback run, but keep the occupied vehicle registered
    // so the rear seat stays valid even when the driver simulates first.
    if(id<27 && R.mode && R.body==body && R.avatar==id && R.area==W(P+144) &&
       H(P+174)>=0x100 && ACT && (ACT&0x1c0)!=0x100 && !(ACT&0x2000) &&
       !W(P+132) && (CARRYING(i) || (id==3 && W(0x80594100u) && W(0x80594108u)))){
      R.tick=FRAME;R.arm=0;return 0;
    }
    R.body=0; R.arm=0; return 0;
  }
  if(!match(i,body)||R.area!=W(P+144))reset(i,body,id);
  R.tick=FRAME; R.arm=0;
  if(id==6 && B(0x8058080cu+i)){
    B(0x8058080cu+i)=0;
    if(R.mode!=FOOT && R.mode!=SKATES){if(R.surface)release(i,0);R.mode=FOOT;}
    if(R.surface)release(i,0);
    R.mode=B(0x8071f486u)?SKATES:FOOT;
    R.spin=R.air=R.boost=0;DASH=BALL=B(META+40)=0;
    tap&=~0xc00;
  }
  if(R.cool)R.cool--;
  if((tap&0xc00) && (H(ctrl+16)&0x2402)!=0x2402 &&
     (R.mode||F(P+108)-F(P+64)>190)){
    H(ctrl+18)&=~0xc00;
    cycle(i,id,tap&0x400);
  }
  if(id==4 && !R.mode)return ram(i,ctrl);
  if(id==4 && R.mode==BIKE && (tap&0x8000)){
    R.mode=FOOT;
    H(ctrl+18)&=~0x8000;
    set(0x03000880);VY=46;SPEED=R.speed*.75f;
    return 1;
  }
  if(R.mode==PLANE) {
    // Use the ordinary air step for level geometry and water transitions.
    if(ACT!=FALL)set(FALL);
    float power=F(ctrl+12);
    if(!R.loop && !R.land && power>6 && F(P+32)>2) {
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

    int keys=H(ctrl+16);
    VY=(keys&0x2000)?-26:(keys&0x8000)||R.boost?32:0;
    if(R.boost)R.boost--;
    if(VY>0 && F(P+108)-F(P+64)<195)VY=0;
    if(VY<=0 && F(P+64)-F(P+112)<30)VY=4;
    aerobatics(i,ctrl);
    H(ctrl+16)&=~0xa000;
    H(ctrl+18)&=~0xe000;
    return 1;
  }
  int spin=id==6&&DASH&&(ACT==ROLL||(DASH==3&&ACT==FALL));
  if(!spin&&(R.mode==BOARD||(R.mode==SKATES&&!R.spin&&R.surface!=GRIP))&&boardStep(i,ctrl))return 1;
  if(R.surface)return traverse(i,ctrl);

  int moving=R.mode==SKATES&&F(ctrl+12)>8&&
      (ACT==WALK||ACT==FALL||(ACT&0x800))&&SPEED>8;
  int grab=id==6&&(R.mode==FOOT||(R.mode==SKATES&&ACT==DIVE&&F(ctrl+12)<=8))&&!spin&&
      (ACT==WALK||ACT==IDLE||ACT==BASH||ACT==0x00800380||
       ACT==0x0c400209||ACT==0x00880456||ACT==0x04000442||
       ((ACT&0x800)&&!(ACT&0x20000)&&ACT!=0x008008a9));
  if(!R.cool&&((grab&&gripContact(YAW))||((spin||moving)&&ahead(YAW,66)))){
    R.heading=YAW; R.surface=grab?GRIP:VERTICAL;
    R.spin=spin?DASH:0; R.climb=0; DASH=BALL=B(META+40)=0;
    return traverse(i,ctrl);
  }
  if(R.mode==SKATES)R.speed=SPEED;
  if(!R.mode||R.mode==SKATES)return 0;
  if(ACT==WALK||ACT==IDLE){
    int board=R.mode==BOARD;
    float goal=F(ctrl+12)*(board?1.06f:.95f);
    if(id==4 && R.mode==BIKE && goal>49)goal=49;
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
  return 1;
}
// One push per half-cycle. The leading knee carries the weight while
// the opposite leg extends out and then folds in for the recovery.
static STUNT void skateStride(u32 v) {
  int phase=FRAME*1489;
  float shift=sn(phase), recovery=cs(phase);
  for(int j=0;j<63;j++)H(v+2*j)=0;
  H(v)=shift*34;
  H(v+2)=146+15*cs(2*phase);
  ROT(0,1)=16384; ROT(1,2)=16384;
  ROT(2,0)=shift*2400; ROT(2,1)=shift*3000; ROT(2,2)=4500;
  ROT(3,1)=-shift*2200; ROT(3,2)=-4000;
  for(int j=4;j<=8;j+=4){
    int side=j==4?1:-1;
    float lead=side*shift,fold=side*recovery;
    if(fold<0)fold=0;
    ROT(j,2)=-16384;
    ROT(j+1,1)=-side*5200; ROT(j+1,2)=-13500+lead*12000;
    ROT(j+2,2)=-8200; ROT(j+3,2)=-2500;
    ROT(j+8,2)=-16384;
    ROT(j+9,1)=-side*(4200-3650*lead);
    ROT(j+9,2)=-20800-8800*lead-2500*fold;
    ROT(j+10,2)=8100+9000*fold;
    ROT(j+11,2)=-19700+8800*lead-4800*fold;
  }
}
extern int silkPose(int,u32,u32);
extern void silkDraw(int,u32);
int ridePose(int i,u32 body,u32 a) {
  if(!match(i,body))return 0;
  if(R.avatar==15&&!R.mode)return silkPose(i,body,a);
  if(R.mode==SKATES&&ACT==WALK&&F(P+32)>6) {float goal=F(P+32)*2.22f;if(goal>71)goal=71;if(SPEED<goal)SPEED=SPEED+4<goal?SPEED+4:goal;}
  if(R.mode==BIKE||R.mode==PLANE){
    int ok=bikePose(i,body,a);
    if(R.mode==PLANE){
      H(body+26)=R.pitch; H(body+30)=R.bank; H(body+28)=R.heading;
      F(body+36)+=56*(1-cs(R.pitch)*cs(R.bank));
    }
    return ok;
  }
  if(R.mode==WAVE){
    u32 v=frame(body,a);
    if(v){
      int t=sn(FRAME*2200)*1800;
      H(v+2)=215+t/120;
      ROT(2,1)=-5400; ROT(2,2)=2200;
      ROT(5,1)=-8300; ROT(5,2)=17400+t;
      ROT(9,1)=2900; ROT(9,2)=18900+t; ROT(10,2)=7400;
      ROT(11,2)=-9000; ROT(13,1)=5700;ROT(17,1)=-5700;
      ROT(14,2)=ROT(18,2)=6800;
    }
    return 1;
  }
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
  if(!R.surface && R.avatar!=15 && !(ACT==WALK||ACT==IDLE||ACT==FALL||(ACT&0x800))) return 0;
  if(R.surface&&(R.mode==BOARD||R.mode==SKATES))boardPose(i,body);
  else if(R.surface){
    int top=R.surface==CEILING;
    H(body+28)=R.heading;
    H(body+26)=top||R.surface==GRIP?0:-16384; H(body+30)=top?32768:0;
    if(R.surface==GRIP) F(body+36)+=12;
    else if(top) F(body+36)=F(P+108)-4;
    else {
      F(body+36)+=64;
      F(body+32)+=38*sn(R.heading);
      F(body+40)+=38*cs(R.heading);
    }
  }
  u32 v=frame(body,a);
  if(v){
    if(R.avatar==15&&R.mode==BOARD){
      if(!R.surface){H(body+26)=H(body+30)=0;H(body+28)=YAW;}
      silkRide(v,BOARD);
      return 1;
    }
    int wave=(int)(sn(FRAME*3600)*5800);
    int grip=R.surface==GRIP;
    if(grip&&SPEED==0&&VY==0)wave=0;
    H(v+2)=R.mode==BOARD?220:160;
    ROT(2,2)=grip?2700:4900;
    if(R.mode==SKATES && B(0x8071f486u)){
      skateStride(v);
      return 1;
    }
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
  if(R.avatar==15&&!R.mode)silkDraw(i,body);
  void (*append)(u32,int)=(void*)0x8027b904;
  if(R.avatar>=16 && R.avatar<20){
    if(R.mode==BIKE){append(W(0x807b6000),1);return;}

  }
  if(R.mode==BIKE){
    int phase=(R.roll>>10)&3;
    if(R.avatar<6){
      const u32 kart=0x80799000u;
      append(W(kart),1);
      append(W(kart+4+4*R.avatar),1);
      append(W(kart+28+4*phase),1);
    }else{
      int cycle=((R.avatar>=10 && R.avatar<=12)||R.avatar==26);
      u32 paint=R.avatar<27?W(ART+4*(53+(R.avatar==26?12:R.avatar))):0;
      append(paint?paint:W(ART),1);
      append(W(ART+4*((cycle?49:1)+phase)),1);
    }
  }else if(R.mode==PLANE && R.avatar<27){
    u32 look=B(0x8071f480u+R.avatar);
    u32 pilot=R.avatar;
    if((pilot==12||pilot==26)&&look&&look<=4){
      pilot=12;look--;
    }
    look&=3;
    append(0x8077c000u+256*pilot+64*look,1);
    if(R.avatar>=16 && R.avatar<20)append(W(0x807b6008+4*(FRAME&3)),1);
  }
  else if(R.mode==WAVE)append(W(0x80790000+4*((FRAME>>2)&1)),1);
  else if(R.mode==BOARD)append(W(ART+24),1);
  else if(R.mode==SKATES&&!BALL&&(R.surface||R.speed>8))
    append(W(ART+((FRAME&1)?28:40)),1);
}
