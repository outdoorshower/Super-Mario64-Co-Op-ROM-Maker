// Dedicated slots for the courtyard. Never reset a borrowed object after reuse.
typedef struct {short x,y,z; u16 model; u32 behavior;} Patrol;
typedef struct {u32 obj,deadline;} PatrolSlot;
#define CAMP ((volatile PatrolSlot*)0x80580900u)
#define FIELD __attribute__((section(".yard"),noinline))
static const Patrol patrols[] __attribute__((section(".sites")))={
 {-2600,280,4200,192,0x1300472c},{-350,280,3950,192,0x1300472c},
 {-3600,280,3300,192,0x1300472c},{-4800,322,900,192,0x1300472c},
 {-5600,280,2000,192,0x1300472c},{-3500,432,1000,192,0x1300472c},
 {-4000,280,2000,104,0x0b018000},{-2850,280,3400,104,0x0b018000},
 {-1500,-491,-1200,96,0x0b018100},{1400,3490,-4300,220,0x130046dc},
 {4500,-70,4200,105,0x0b018200}
};
static __attribute__((section(".yardload"),noinline)) void loadYard(void){
 const u32 bank=0x80480000u, pool=0x804d0000u;
 ((void(*)(u32,u32,u32))0x80278504)(bank,0xd43000,0xd89600);
 W(0x8033b42c)=bank&0xffffff;
 W(pool)=0xfff0;W(pool+4)=0;W(pool+8)=W(pool+12)=pool+16;
 for(int k=0;k<32;k+=8){
   u32 geo=((u32(*)(u32,u32))0x8037e0b4)(pool,W(bank+k+4));
   W(W(0x8032ddc4)+4*W(bank+k))=geo;
 }
}
FIELD void courtyard(void){
 u32 now=W(0x8032d5d4),body=W(P+136);
 u32 level=W(0x8033b438);
 if(!body || !level || level>0x3ff000 || W(0x80000510u+level)!=0x44abc0){
   W(0x80580980)=0;return;
 }
 if(W(0x80580980)!=W(P+144)||W(0x8033b42c)!=0x480000){
   loadYard();
   for(int i=0;i<11;i++){CAMP[i].obj=0;CAMP[i].deadline=now+3*i;}
   W(0x80580980)=W(P+144);
 }
 W(0x80580984)=now;
 for(int i=0;i<11;i++){
   const Patrol *p=patrols+i;
   u32 obj=CAMP[i].obj,b=p->behavior;
   if(obj){
     u32 code=(0x80000000u|W(0x8033b400+4*(b>>24)))+(b&0xffffff);
     if((H(obj+116)&1)&&W(obj+524)==code)continue;
     CAMP[i].obj=0;CAMP[i].deadline=now+900+31*i;
   }
   if((int)(now-CAMP[i].deadline)<0)continue;
   float x=F(P+60)-p->x,z=F(P+68)-p->z;
   if(x*x+z*z<160000)continue;
   obj=((u32(*)(u32,u32,u32))0x8029edcc)(body,p->model,b);
   if(!obj)continue;
   CAMP[i].obj=obj;
   W(obj+0x68)=obj;
   W(obj+0x188)=p->model==104?0x10000:0;
   W(obj+0x144)=p->model==104;
   F(obj+160)=F(obj+32)=p->x;F(obj+164)=F(obj+36)=p->y;F(obj+168)=F(obj+40)=p->z;
   return;
 }
}
