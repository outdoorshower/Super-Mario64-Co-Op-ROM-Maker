// Independent from flight and water pulses, so a beam cannot cancel a slam.
typedef struct {
  u32 owner,area,start,seen;
  float x,y,z;
} Tremor;
#define QUAKE (*(volatile Tremor*)0x8064e700u)
static void shockTurn(int i) {
  volatile Tremor *q=&QUAKE;
  if (!q->owner || FRAME-q->start>1 || q->area!=W(P+144) || (q->seen&(1u<<i))) return;
  q->seen|=1u<<i;
  if (W(P+136)==q->owner || H(P+174)<0x100 || W(P+124) || W(P+132) ||
      (ACT&0x1c0)>=0xc0 || ON_TOP(i) || (W(0x80594100)&&W(0x80594108)==i+1)) return;
  float x=F(P+60)-q->x,z=F(P+68)-q->z,y=F(P+64)-q->y;
  if(x*x+z*z>640*640 || y>180 || y< -180 ||
     wall(q->x+x*.5f,q->y+65,q->z+z*.5f)) return;
  u16 yaw=((u16 (*)(float,float))0x8037a9a8)(z,x);
  ((int (*)(u32,u32,u32))0x80252cf4)(P,0x0100088c,0);
  H(P+46)=H(P+56)=yaw;
  F(P+84)=34;
  F(P+76)=24;
  F(P+72)=F(P+88)=34*sn(yaw);
  F(P+80)=F(P+92)=34*cs(yaw);
}
static void shockFrame(int i,u32 body,volatile View *v) {
  volatile Tremor *q=&QUAKE;
  if(v->id==4 && v->last==0x008008a9 && ACT==0x0080023c) {
    q->owner=body;
    q->area=W(P+144);
    q->start=FRAME;
    q->seen=1u<<i;
    q->x=F(P+60);
    q->y=F(P+64);
    q->z=F(P+68);
    // Use the engine's damped pitch shake after it applies the landing.
    ((void(*)(int,int,int))0x8028aef0)(160,20,-32768);
  }
}
