// Shots keep their launch mode after a dismount. Five slots per pilot keep
// one held trigger from evicting somebody else's shots.
static int visible(u32 o){
 if(o<POOL || o>=END || (H(o+2)&0x10))return 0;
 // Last rendered camera-space center, 4:3 viewport at 45 degrees.
 float depth=-F(o+0x5c),x=F(o+0x54),y=F(o+0x58);
 return depth>1 && x>=-depth*.552f && x<=depth*.552f &&
        y>=-depth*.414f && y<=depth*.414f;
}
static u32 airModel(int id,int color){
 if(id==9||id==10)return W(0x80780004+color*4);
 if(id>=16&&id<20)return 0x807b61a0;
 if(id==4)return 0x80764040+32*(color&3);
 if(id==26)return 0x80610e20;
 if(id>=13)return 0x8063d000;
 if(id==12)return 0x80610e20;
 return 0x805e5000+32*((id>=8||id==3||id==6)?0:id);
}
static void airFire(int i,int id,u32 ctrl,int pilot){
 int laser=id==9||id==10,rapid=laser||(id>=16&&id<20);
 int tap=H(ctrl+18)&0x4000;
 if(i==pilot)H(ctrl+18)&=~0x4000;
 if(!tap&&!(rapid&&(H(ctrl+16)&0x4000)))return;
 if(I.fired[i]&&FRAME-I.last[i]<(laser?4:rapid?5:3))return;
 volatile Beam *q=&I.air[i*5];
 for(int n=1;n<5;n++){
   volatile Beam *a=&I.air[i*5+n];
   if(!a->obj||a->life<q->life)q=a;
 }
 if(ours(q->obj))retire(q->obj);
 q->obj=0;
 u32 o=effect(BODY,0x7a);if(!o)return;
 W(o+0x114)=TAG;H(o+2)&=~4;scale(o,1);
 W(o+20)=airModel(id,id==4?I.fired[i]&3:I.fired[i]&1);
 I.fired[i]++;I.last[i]=FRAME;W(0x805e4000u)++;
 q->obj=o;q->area=AREA;q->pilot=pilot;q->life=laser?40:48;
 q->speed=laser?168:124;
 u16 yaw=H(P+46);
 q->dx=sn(yaw);q->dz=cs(yaw);q->dy=0;
 extern void aimShot(int,u32,volatile float*);aimShot(i,ctrl,&q->dx);
 q->x=F(P+60)+80*q->dx;q->y=F(P+64)+85;q->z=F(P+68)+80*q->dz;
 H(o+28)=yaw;
 position(o,q->x,q->y,q->z);
 sound(laser?0x24008081u|(36u<<16):0x04378081,BODY);
}
static float root(float d){
 float r;__asm__("sqrt.s %0,%1":"=f"(r):"f"(d));return r;
}
static int angle(float z,float x){
 return ((short(*)(float,float))0x8037a9a8)(z,x);
}
static void airTick(void){
 // Build one list of visible enemies per frame, even with four pilots.
 volatile u32 *list=(volatile u32*)0x8058f400u;int count=-1;
 for(int n=0;n<20;n++){
  volatile Beam *q=&I.air[n];u32 o=q->obj;
  if(!o)continue;
  if(!ours(o)){q->obj=0;continue;}
  int owner=n/5;
  if(!active(owner)||q->area!=AREA||!q->life){retire(o);q->obj=0;continue;}
  if(count<0){
   count=0;
   for(u32 a=POOL;a<END;a+=0x260)if(hostile(a)&&visible(a))list[count++]=a;
  }
  float x=q->x,y=q->y,z=q->z,dist=1.e10f,dx=0,dy=0,dz=0;
  u32 enemy=0;int other=-1;
  for(int j=0;j<count;j++){
   u32 a=list[j];if(W(a+0x134))continue;
   float u=F(a+160)-x,v=F(a+164)+60-y,w=F(a+168)-z,d=sq(u,v,w);
   if(d<dist){dist=d;enemy=a;dx=u;dy=v;dz=w;}
  }
  if(!enemy)for(int j=0;j<4;j++){
   volatile Player *p=&PLAY[j];
   if(j==owner||j==q->pilot||!active(j)||p->mounted||I.p[j].star||!visible(p->body))continue;
   float u=p->x-x,v=p->y+60-y,w=p->z-z,d=sq(u,v,w);
   if(d<dist){dist=d;other=j;dx=u;dy=v;dz=w;}
  }
  float speed=q->speed;
  int hit=dist<=speed*speed;
  if(enemy||other>=0){
    float len=root(dist);
    if(len>.01f){q->dx=dx/len;q->dy=dy/len;q->dz=dz/len;}
    if(hit)speed=len;
    H(o+28)=angle(q->dz,q->dx);
    H(o+26)=-angle(root(sq(q->dx,0,q->dz)),q->dy);
  }
  int blocked=0;
  for(int k=0;k<3;k++){
   x+=q->dx*(speed/3);y+=q->dy*(speed/3);z+=q->dz*(speed/3);
   if(wall(x,y,z)){blocked=1;break;}
  }
  if(!blocked&&hit){
   if(enemy)W(enemy+0x134)=0xc001;
   else if(other>=0){PLAY[other].push=1+H(o+28);PLAY[other].lock=0;}
  }
  if(blocked||hit||!--q->life){retire(o);q->obj=0;continue;}
  q->x=x;q->y=y;q->z=z;position(o,x,y,z);
 }
}
