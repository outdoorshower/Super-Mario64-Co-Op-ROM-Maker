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
typedef struct {Gun gun[4]; Shot q[20]; u32 fired[6],blast,hits;} Army;
_Static_assert(sizeof(Army)<0xe00,"army state");
#define A (*(volatile Army*)0x807bf200u)
static int ours(u32 o){return mine(o)&&W(o+0x114)==TAG;}
void armyReset(void){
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
  q->x=F(P+60)+s*r;q->z=F(P+68)+c*r;
  q->y=F(P+64)+(k==GUNSHIP?55:k==SHELL?78:85);
  q->vx=speed*sn(a+spread*820);q->vz=speed*cs(a+spread*820);
  q->vy=down?-65:k==SHOTGUN?(spread%3)*3:k==GRENADE?25:k==GUNSHIP?-5:0;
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
 H(ctrl+18)&=~0x4000;
 if(!tap&&(!(held&0x4000)||(k!=MG&&k!=GUNSHIP)))return;
 if(now-g->last<g->cool)return;
 int a=H(P+46),down=k==SHOTGUN&&!mode&&!seat&&air&&(held&0x2000);
 if(!fire(i,k,a,0,down))return;
 g->last=now;g->cool=k==MG||k==GUNSHIP?5:k==SHOTGUN?21:26;
 sound(k==MG||k==GUNSHIP?0x04378081:0x306e2080,BODY);
 if(k!=SHOTGUN)return;
 for(int n=1;n<=3;n++){fire(i,k,a,n,down);fire(i,k,a,-n,down);}
 if(seat||mode)return;
 if(!air)((int(*)(u32,u32,u32))0x80252cf4)(P,0x0100088c,0);
 float speed=down?-8:-32;
 F(P+84)=speed;F(P+72)=F(P+88)=speed*sn(a);F(P+80)=F(P+92)=speed*cs(a);
 if(!air)F(P+76)=10;
 else if(!g->boost){F(P+76)=down?64:38;g->boost=1;}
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
