// One reusable vehicle slot. All movement goes through the native walk,
// fall and jump actions, keeping floor, edge and wall checks in the game.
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
typedef struct { u32 body,area,slot,tick,avatar,roll; float speed; } Ride;
#define R (*(volatile Ride *)0x80763f00u)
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
int rideInput(int i,u32 ctrl) {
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
  H(ctrl+16)&=~0x6000;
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
int ridePose(int i,u32 body,u32 a) {
  if(!match(i,body)) return 0;
  if(!rolling(ACT) || W(P+124)||W(P+132)) {R.body=0;return 0;}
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
void rideDraw(int i,u32 body) {
  if(!match(i,body)) return;
  void (*append)(u32,int)=(void*)0x8027b904;
  append(W(ART),1);
  append(W(ART+4+4*((R.roll>>10)&3)),1);
}
