// Dedicated expansion bank, loaded with zeroed player and shot state.
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
#define W(x) (*(volatile u32 *)(x))
#define H(x) (*(volatile u16 *)(x))
#define B(x) (*(volatile u8 *)(x))
#define F(x) (*(volatile float *)(x))
#include "shoulders.h"
#include "water.h"
#include "vehicle.h"
#define P 0x8033b170u
#define AV 0x80580004u
#define POOL 0x8033d488u
#define END (POOL + 240 * 0x260)
#define ACT W(P + 12)
#define GP 0x008008a9
#define LAND 0x0080023c
#define BODY W(P + 136)
extern void position(u32, float, float, float), scale(u32, float),
    sound(u32, u32), retire(u32);
extern int target(u32), mine(u32);
extern u32 effect(u32, u32);
static float sn(u16 a) { return F(0x80386000u + (a >> 4) * 4); }
static float cs(u16 a) { return F(0x80387000u + (a >> 4) * 4); }
extern int wall(float,float,float);
#define AREA W(P+144)
#define FRAME W(0x8032d5d4u)
#define TAG 0x41524d59u
#define NODE(k) (0x807b6100u+32*(k))
enum {MG,ROCKET,GRENADE,SHOTGUN,SHELL,GUNSHIP,BLAST};
typedef struct {u32 obj,area,life,kind; float x,y,z,vx,vy,vz;} Shot;
typedef struct {u32 body,area,last,cool,boost;} Gun;
typedef struct {Gun gun[4]; Shot q[20]; u32 fired[6],blast,hits,marker[4],seen[4];int pitch[4];} Army;
_Static_assert(sizeof(Army)<=0x800,"army state");
#define A (*(volatile Army*)0x807bf200u)
static int ours(u32 o){return mine(o)&&W(o+0x114)==TAG;}
static void hideAim(int i){
 if(ours(A.marker[i]))retire(A.marker[i]);
 A.marker[i]=0;
}
void armyReset(void){
 for(int i=0;i<4;i++)hideAim(i);
 for(int i=0;i<20;i++)if(ours(A.q[i].obj))retire(A.q[i].obj);
 for(u32 j=0;j<sizeof(Army);j+=4)W(0x807bf200u+j)=0;
}
static int fire(int i,int k,int a,int spread,int down){
 for(int j=0;j<20;j++){
  volatile Shot *q=&A.q[j];if(q->obj)continue;
  u32 o=effect(BODY,0x7a);if(!o)return 0;
  W(o+0x114)=TAG;W(o+20)=NODE(k);H(o+2)&=~4;scale(o,1);
  q->obj=o;q->area=AREA;q->kind=k;
  q->life=k==SHOTGUN?10:k==GRENADE?48:k==SHELL||k==ROCKET?55:25;
  float speed=down?8:k==GRENADE?28:k==ROCKET?46:k==SHELL?58:71;
  float s=sn(a),c=cs(a),r=k==SHELL?115:k==GUNSHIP?80:48;
  float side=0;
  if(!down&&k<=SHOTGUN&&k!=GRENADE){
   r=k==ROCKET?75:65;
   side=5.5f;
  }
  q->x=F(P+60)+s*r+c*side;q->z=F(P+68)+c*r-s*side;
  q->y=F(P+64)+(k==GUNSHIP?55:k==SHELL?78:85);
  q->vx=speed*sn(a+spread*820);q->vz=speed*cs(a+spread*820);
  q->vy=down?-65:k==SHOTGUN?(spread%3)*3:k==GRENADE?25:k==GUNSHIP?-5:0;
  if(k==SHOTGUN&&!down&&A.pitch[i]){
   int pitch=A.pitch[i]+(spread%3)*560;
   q->vy=71*sn(pitch);
   q->vx*=cs(pitch);q->vz*=cs(pitch);
  }
  extern void aimShot(int,u32,volatile float*);aimShot(i,W(P+156),&q->vx);
  position(o,q->x,q->y,q->z);A.fired[k]++;return 1;
 }
 return 0;
}
void armyInput(int i,u32 ctrl,int id,int mode,int seat){
 volatile Gun *g=&A.gun[i];u32 now=FRAME;
 if(g->body!=BODY||g->area!=AREA){g->body=BODY;g->area=AREA;g->cool=g->boost=0;}
 int air=ACT&0x800;
 if(!air)g->boost=0;
 int k=mode==BIKE?SHELL:mode==PLANE?GUNSHIP:id-16;
 int held=H(ctrl+16),tap=H(ctrl+18)&0x4000;
 int free=k==SHOTGUN&&!mode&&!seat;
 int aim=free&&(held&0x10);
 int a=H(P+46);
 A.pitch[i]=0;
 if(aim){
  int x=(short)H(ctrl),y=(short)H(ctrl+2);
  a-=x*174;
  int pitch=y*162;
  if(pitch>15000)pitch=15000;
  if(pitch< -15000)pitch=-15000;
  A.pitch[i]=pitch;
  u32 o=A.marker[i];
  if(!ours(o)){
   A.marker[i]=o=effect(BODY,0x7a);
   if(o){W(o+0x114)=TAG;W(o+20)=NODE(MG);H(o+2)&=~4;scale(o,1.3f);}
  }
  A.seen[i]=now;
  if(o){
   float dist=65+360*cs(pitch);
   position(o,F(P+60)+sn(a)*dist,F(P+64)+85+360*sn(pitch),F(P+68)+cs(a)*dist);
  }
  H(ctrl)=H(ctrl+2)=0;
  F(ctrl+4)=F(ctrl+8)=F(ctrl+12)=0;
  H(ctrl+16)&=~0x10;H(ctrl+18)&=~0x10;
 }else if(A.marker[i])hideAim(i);
 H(ctrl+18)&=~0x4000;
 if(!tap&&(!(held&0x4000)||(k!=MG&&k!=GUNSHIP)))return;
 if(now-g->last<g->cool)return;
 int down=free&&!aim&&(held&0x2000);
 int launch=free&&!aim&&(held&0x8000);
 float incoming=F(P+84);
 // Fire behind the runner for a forward boost.
 if(launch&&!down)a+=32768;
 if(!fire(i,k,a,0,down))return;
 g->last=now;g->cool=k==MG||k==GUNSHIP?5:k==SHOTGUN?14:26;
 sound(k==MG||k==GUNSHIP?0x04378081:0x306e2080,BODY);
 if(k!=SHOTGUN)return;
 for(int n=1;n<=3;n++){fire(i,k,a,n,down);fire(i,k,a,-n,down);}
 if(seat||mode)return;
 if(!air)((int(*)(u32,u32,u32))0x80252cf4)(P,0x0100088c,0);
 float speed=launch&&!down?-78:down?(incoming>0?incoming:0):-32*cs(A.pitch[i]);
 if(down)a=H(P+46);
 if(launch||down)H(ctrl+18)&=~0xa000;
 F(P+84)=speed;F(P+72)=F(P+88)=speed*sn(a);F(P+80)=F(P+92)=speed*cs(a);
 if(down||launch){
  if(g->boost<2){
   F(P+76)=down?(g->boost?56:82):(g->boost?32:48);
   g->boost++;
  }
 }else if(!air)F(P+76)=10-22*sn(A.pitch[i]);
 else if(!g->boost){F(P+76)=38-26*sn(A.pitch[i]);g->boost=1;}
 if(down)H(ctrl+18)&=~0x2000;
}
static void impact(volatile Shot *q){
 u32 o=q->obj;
 if(q->kind==ROCKET||q->kind==SHELL||q->kind==GRENADE){
  q->kind=BLAST;q->life=8;W(o+20)=NODE(BLAST);
  sound(0x50558080,o);A.blast++;
 }else{retire(o);q->obj=0;}
}
void armyTick(void){
 for(int i=0;i<4;i++)if(A.marker[i]&&FRAME-A.seen[i]>1)hideAim(i);
 u32 alive=0;
 for(int j=0;j<20;j++){
  volatile Shot *q=&A.q[j];u32 o=q->obj;
  if(!o)continue;
  if(!ours(o)){q->obj=0;continue;}
  if(q->area!=AREA||q->y< -10500){retire(o);q->obj=0;continue;}
  int k=q->kind;
  if(k==BLAST){if(!--q->life)impact(q);else scale(o,.45f*q->life);continue;}
  float x=q->x+q->vx,z=q->z+q->vz,y=q->y+q->vy;
  int hit=wall(x,y,z)||wall((x+q->x)*.5f,y,(z+q->z)*.5f);
  if(!hit){q->x=x;q->z=z;}
  q->y=y;
  u32 floor=0;float h=((float(*)(float,float,float,u32*))0x80381900)(q->x,y+65,q->z,&floor);
  if(k==GRENADE){
   if(hit){q->vx*=-.6f;q->vz*=-.6f;hit=0;}
   q->vy-=2.7f;
   if(floor&&y<h+13&&q->vy<0){q->y=h+13;q->vy*=-.53f;q->vx*=.78f;q->vz*=.78f;}
  }else if(floor&&y<h+5)hit=1;
  position(o,q->x,q->y,q->z);
  if(hit||!--q->life)impact(q);
  if(q->obj)alive|=1u<<j;
 }
 if(!alive)return;
 for(u32 m=POOL;m<END;m+=0x260){
  if(!target(m)||W(m+0x134))continue;
  for(int j=0;j<20;j++)if(alive&(1u<<j)){
   volatile Shot *q=&A.q[j];if(!q->obj)continue;
   float x=F(m+160)-q->x,y=F(m+164)+60-q->y,z=F(m+168)-q->z;
   if(x*x+y*y+z*z>(q->kind==BLAST?40000:6400))continue;
   W(m+0x134)=0xc001;A.hits++;
   if(q->kind!=BLAST)impact(q);
   break;
  }
 }
}

// Both shoulders are siblings of the head. Set them in chest space so
// the gait, crouch and body turn move the hands together.
typedef struct { u32 body,tick,weapon; } Grip;
#define GRIP(i) (*(volatile Grip*)(0x807bfa00u+16*(i)))
extern u32 frame(u32,u32);
void squadPose(int i,u32 body){
 volatile Grip *g=&GRIP(i);
 g->body=0;
 int id=B(AV+i);
 if(id<16||id>19||!body||W(P+124)||W(P+132)||H(P+174)<0x100||
    (ACT&0x7000)||(ACT&0x1c0)>=0xc0||W(0x8071f010u+128*i)||
    (vehicle(i,body)&&B(GEAR(i)+28)!=BOARD))return;
 u32 a=0x805a8000u+4096*i;
 u32 v=W(body+60)==a+256?a+768:frame(body,a);
 if(!v)return;
 // Angles for 100 and 102 unit arms with shoulders at +/-70.
 // Rear wrist (-52,72,22), support wrist (-52,136,22).
 static const short hands[24]={
  -6133,0,0, 0,0,-32403, 0,0,-21852, 0,-6133,5103,
   6204,0,0, 0,0,25381, 0,0,-11470, 0,6204,2472
 };
 for(int k=0;k<24;k++)H(v+30+2*k)=hands[k];
 if(id==18){
  // Cup the grenade instead of reaching for a long barrel.
  H(v+54)=H(v+74)=6553;H(v+64)=28760;H(v+70)=-16658;H(v+76)=4282;
 }
 if(ACT==0x04000440||ACT==0x0c400201){
  // Keep the native root bob, head and leg tracks. Damp stride twist
  // so the muzzle points along the actual shot direction.
  for(int k=0;k<9;k++)H(v+6+2*k)=0;
  H(v+8)=H(v+16)=16384;
 }
 // Allow the whole chest to absorb recoil, without separating the grip.
 volatile Gun *gun=&A.gun[i];
 u32 age=FRAME-gun->last;
 if(gun->body==body&&gun->area==AREA&&gun->cool&&age<4)
    H(v+22)-=(4-age)*(id==16?160:440);
 g->weapon=id-16;g->tick=FRAME;g->body=body;
}
u32 squadWeapon(int i,u32 body,u32 dl){
 volatile Grip *g=&GRIP(i);
 if(!body||g->body!=body||FRAME-g->tick>1||g->weapon>3||
    B(AV+i)!=16+g->weapon||dl!=W(0x807c2080u+512*g->weapon))return 0;
 return W(0x807b6018u+4*g->weapon);
}
