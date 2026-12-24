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
#define AREA W(P + 144)
#define TAG 0x534b4954u
extern void position(u32, float, float, float), scale(u32, float),
    sound(u32, u32), retire(u32);
extern int target(u32), mine(u32);
extern u32 effect(u32, u32);
typedef struct {
  u32 body, area, id, held, cool, last, ready, pose, carrying, mounted, push, lock;
  float x, y, z;
} Player;
#define PLAY ((volatile Player*)0x805e4020u)
#define FRAME W(0x8032d5d4u)
#define ART 0x80581000u
#define NODE(k) (ART+320+32*(k))
#define KIDS(id) ((unsigned)((id)-24)<2)
enum { STAR, RED, BOLT, BOMB, ICEBALL, CHUTE };
typedef struct {u32 obj,area,life,kind,owner;float x,y,z,dx,dz;} Shot;
typedef struct {u32 body,area,id,star,freeze,floatTime,shock,spin,action,boost;} Status;
typedef struct {u32 obj,area,pilot,life;float x,y,z,dx,dy,dz,speed;} Beam;
typedef struct {u32 seed,used[6];Status p[4];Shot shots[20];
 u32 bolt,last[4],fired[4];Beam air[20];} Items;
#define I (*(volatile Items*)0x8058f800u)
_Static_assert(sizeof(Items)<2048,"item pool");
extern int wall(float,float,float);
extern void freeze(u32);
static float sn(u16 a){return F(0x80386000u+(a>>4)*4);}
static float cs(u16 a){return F(0x80387000u+(a>>4)*4);}
static int ours(u32 o){return mine(o)&&W(o+0x114)==TAG;}
static int active(int i){
 volatile Player *p=&PLAY[i];
 return p->body&&p->area==AREA&&p->id==B(AV+i)&&(!i||B(AV+i-4));
}
static int hostile(u32 o){return target(o)&&!W(o+0x134);}
static void clear(volatile Shot *q){
 if(ours(q->obj))retire(q->obj);
 q->obj=0;
}
void itemReset(void){
 for(int i=0;i<20;i++)if(ours(I.air[i].obj))retire(I.air[i].obj);
 for(int i=0;i<20;i++)clear(&I.shots[i]);
 for(u32 n=0;n<sizeof(Items);n+=4)W(0x8058f800u+n)=0;
}
static float sq(float x,float y,float z){return x*x+y*y+z*z;}
#include "air.inc"
static void strike(int owner,int k,float x,float y,float z,float range){
 for(u32 o=POOL;o<END;o+=0x260){
  if(!hostile(o))continue;
  if(range&&sq(F(o+160)-x,F(o+164)+60-y,F(o+168)-z)>range)continue;
  W(o+0x134)=0xc001;
 }
 for(int j=0;j<4;j++){
  volatile Player *p=&PLAY[j];
  if(j==owner||!active(j)||I.p[j].star)continue;
  if(range&&sq(p->x-x,p->y+60-y,p->z-z)>range)continue;
  I.p[j].shock=k==BOLT?18:8;
  p->push=1+((u16)(FRAME*1131+j*16000));p->lock=0;
 }
}
static void spawn(int i,int k){
 volatile Status *s=&I.p[i];
 I.used[k]++;
 if(k==STAR)s->star=150;
 if(k==BOLT){
  strike(i,k,0,0,0,0);
  sound(0x50558081,BODY);
 }else sound(k==STAR?0x701eff81:0x04378081,BODY);
 volatile Shot *q=0;
 for(int j=0;j<20;j++){
   volatile Shot *a=&I.shots[j];
   if(!a->obj){q=a;break;}
   if(!q||a->life<q->life)q=a;
 }
 clear(q);
 u32 o=effect(BODY,0x7a);if(!o)return;
 W(o+0x114)=TAG;W(o+20)=NODE(k);H(o+2)&=~4;scale(o,1);
 q->obj=o;q->area=AREA;q->owner=i;q->kind=k;
 q->life=k==STAR?150:k==BOLT?10:65;
 q->dx=sn(H(P+46));q->dz=cs(H(P+46));
 q->x=F(P+60);q->y=F(P+64)+67;q->z=F(P+68);
 position(o,q->x,q->y,q->z);
}
static void roll(int i,int kid){
 // Use an independent generator so items do not change game RNG.
 u32 r=I.seed;
 if(!r)r=0x9e3779b9u^(FRAME*1664525u)^(i<<17);
 r^=r<<13;r^=r>>17;r^=r<<5;I.seed=r;
 if(kid){spawn(i,BOMB+r%3);return;}
 // Ineligible rolls become shells. Cooldown is shared by all four karts.
 unsigned pick=r%100;
 if(pick<4 && (!I.used[BOLT] || FRAME-I.bolt>=900)){
   I.bolt=FRAME;spawn(i,BOLT);
 }else if(pick>=4 && pick<20 && !I.p[i].star)spawn(i,STAR);
 else spawn(i,RED);
}
int itemProtected(int i){return I.p[i].body==BODY&&I.p[i].area==AREA&&I.p[i].id==B(AV+i)&&I.p[i].star;}
int itemInput(int i,u32 ctrl,int kart,int enabled){
 volatile Status *s=&I.p[i];
 int id=B(AV+i);
 if(s->body!=BODY||s->area!=AREA||s->id!=id){
  s->body=BODY;s->area=AREA;s->id=id;
  s->star=s->shock=s->spin=s->freeze=s->floatTime=s->action=s->boost=0;
 }
 if(s->star){
   s->star--;if((short)H(P+38)>=0&&H(P+38)<3)H(P+38)=3;
   PLAY[i].push=0;PLAY[i].lock=3;
   if(!(FRAME&3))W(P+8)|=0x10000;
   strike(i,STAR,F(P+60),F(P+64)+60,F(P+68),112*112);
 }
 if(s->floatTime){
   if(s->floatTime==48&&enabled){((int(*)(u32,u32,u32))0x80252cf4)(P,0x0100088c,0);F(P+76)=54;}
   if(F(P+76)<-6)F(P+76)=-6;
   s->floatTime--;
 }
 if(s->freeze||s->shock){
   if(s->freeze)s->freeze--;
   if(s->shock)s->shock--;
   F(ctrl+12)=0;H(ctrl+18)&=~0xe000;
   F(P+84)=0;
   return 1;
 }
 int pilot=ON_TOP(i)?SEATED(i).carrier:(u32)i;
 if(enabled && pilot<4 && B(GEAR(pilot)+28)==PLANE &&
    vehicle(pilot,pilot==i?BODY:SEATED(i).obj)){
   airFire(i,id,ctrl,pilot);
   return 1;
 }
 int kid=KIDS(id);
 int pound=ACT==LAND&&s->action!=LAND;
 s->action=ACT;
 if(enabled && id>=21 && id<=25 && (H(ctrl+18)&0x4000) &&
    !ON_TOP(i) && !vehicle(i,BODY) && (ACT&0x1c0)<0xc0){
   extern void boardSpin(int);
   boardSpin(i);
   s->spin=0;
   H(ctrl+18)&=~0x4000;
   if(kid){roll(i,1);s->boost=!!(ACT&0x800);}
   return 1;
 }
 if(!enabled||(!kid&&!kart))return 0;
 if(!(ACT&0x800))s->boost=0;
 int tap=H(ctrl+18);
 if((tap&0x4000)|| (kid&&(pound||(ACT==0x03000880&&!s->boost)))){
   roll(i,kid);
   if(kid&&(ACT&0x800))s->spin=18,s->boost=1;
   if(kart)H(ctrl+18)&=~0x4000;
 }
 return kart||kid;
}
void itemPose(int i,u32 body){
 volatile Status *s=&I.p[i];
 if(s->shock||s->freeze)H(body+30)+=(FRAME&2)?2200:-2200;
 if(!KIDS(B(AV+i)))return;
 if(!(ACT&0x800))s->spin=0;
 if(s->spin){
   int t=18-s->spin--;int phase=t*3641;
   if(B(AV+i)==24){
    H(body+26)+=phase;H(body+30)+=(int)(sn(phase)*6600);
    F(body+36)+=56*(1-cs(phase));
   }else{
    H(body+28)+=phase*2;H(body+30)+=(int)(sn(phase)*7800);
    F(body+36)+=15*(1-cs(phase));
   }
 }
}
void itemDraw(int i){
 volatile Status *s=&I.p[i];
 void(*draw)(u32,int)=(void*)0x8027b904;
 if(s->shock)draw(W(ART+16),1);
 if(s->freeze)draw(W(ART+24),1);
 if(s->floatTime)draw(W(ART+28),1);
}
static void update(volatile Shot *q){
 int owner=q->owner,k=q->kind;
 u32 o=q->obj;
 if(!o)return;
 if(!ours(o)||q->area!=AREA||!active(owner)||!q->life){clear(q);return;}
 q->life--;
 volatile Player *p=&PLAY[owner];
 H(o+28)=FRAME*2500;
 if(k==STAR||k==BOLT){
  if(k==STAR&&!I.p[owner].star){clear(q);return;}
  position(o,p->x+55*sn(FRAME*2300),p->y+(k==STAR?145:90),p->z+55*cs(FRAME*2300));return;
 }
 float x=q->x,y=q->y,z=q->z,dist=1.e10f,dx=0,dy=0,dz=0;
 u32 enemy=0;int other=-1;
 for(u32 a=POOL;a<END;a+=0x260){
   if(!hostile(a))continue;
   float u=F(a+160)-x,v=F(a+164)+60-y,w=F(a+168)-z,d=sq(u,v,w);
   if(d<dist){dist=d;enemy=a;dx=u;dy=v;dz=w;}
 }
 if(!enemy||k!=RED)for(int j=0;j<4;j++){
   if(j==owner||!active(j)||I.p[j].star)continue;
   volatile Player *b=&PLAY[j];
   float u=b->x-x,v=b->y+60-y,w=b->z-z,d=sq(u,v,w);
   if(d<dist){dist=d;other=j;enemy=0;dx=u;dy=v;dz=w;}
 }
 int hit=dist<78*78;
 if(!hit){
  float step=k==RED?44:49;
  if(k==RED&&(enemy||other>=0)){
   float len;__asm__("sqrt.s %0,%1":"=f"(len):"f"(dist));
   q->dx=dx/len;q->dz=dz/len;y+=step*dy/len;
  }
  x+=step*q->dx;z+=step*q->dz;
  if(!wall(x,y,z)&&q->life){q->x=x;q->y=y;q->z=z;position(o,x,y,z);return;}
 }
 if(k==BOMB){strike(owner,k,x,y,z,210*210);sound(0x50558081,o);}
 else if(hit&&enemy){
  if(k==ICEBALL)freeze(enemy);
  else {if(k==CHUTE)F(enemy+176)=58;W(enemy+0x134)=0xc005;}
 }else if(hit&&other>=0){
  if(k==ICEBALL)I.p[other].freeze=55;
  else if(k==CHUTE)I.p[other].floatTime=48;
  else PLAY[other].push=1+H(o+28);
 }
 clear(q);
}
void itemTick(void){airTick();for(int j=0;j<20;j++)update(&I.shots[j]);}
