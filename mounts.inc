// Keep player-owned locomotion in the carrier's simulation bank. Reserve
// seats before character-specific B actions can consume the input.
#define SADDLE 0x80594100u
static int mountContact(u32 o,int punch,int jump,int height){
 if(o<0x80000000u||o>0x807ffda0u)return 0;
 float x=F(o+32)-F(P+60),z=F(o+40)-F(P+68),y=F(P+64)-F(o+36);
 float d=x*x+z*z;
 if(!((punch&&d<145*145&&y>=-90&&y<120&&x*sn(YAW)+z*cs(YAW)>-28)||
      (jump&&d<99*99&&y>height-46&&y<height+45)))return 0;
 return !wall(F(P+60)+x*.5f,F(P+64)+55,F(P+68)+z*.5f);
}
static int joinFriend(int i,int punch,int jump){
 if(punch&&W(SADDLE)&&!W(SADDLE+8)&&!W(SADDLE+24)&&
    W(SADDLE+12)==AREA&&W(SADDLE+4)!=i&&W(SADDLE+20)<=5&&
    mountContact(W(SADDLE+16),1,0,115)){
    W(SADDLE+8)=i+1;W(SADDLE+44)=BODY;
    ACT=0x0100088c;F(P+76)=0;
    return 1;
 }
 for(int j=0;j<4;j++){
   u32 g=GEAR(j),o=W(g),id=W(g+16);
   if(i==j||!FAMILY(id)||!o||FRAME-W(g+12)>1||W(g+4)!=AREA||
      B(g+28)||rearBusy(j)||!mountContact(o,punch,jump,122))continue;
   int n=id-10;
   if(!familySeat(n)||SEAT(n).passenger)continue;
   volatile Shoulders *a=&SEAT(n);
   a->carrier=j;a->avatar=ID;a->area=AREA;a->tick=FRAME;
   a->body=BODY;a->obj=o;a->seated=a->drop=a->side=a->punch=a->rear=0;
   a->floor=W(P+104);a->ground=F(P+112);a->yaw=H(o+28);
   a->x=F(o+32);a->z=F(o+40);a->y=F(o+36)+(a->height=115);
   a->passenger=i+1;
   return 1;
 }
 return 0;
}
typedef struct {u32 obj,area,tick,rider,body,release,walk;} Roof;
#define ROOF_NPC (*(volatile Roof*)0x8071f420u)
static int roofLive(void){
 u32 o=ROOF_NPC.obj;
 return o>=POOL&&o<POOL+240*608&&ROOF_NPC.area==AREA&&
   FRAME-ROOF_NPC.tick<=2&&(H(o+116)&1);
}
// Use the existing rooftop actor. Its local level lights are independent
// of the player model cached by getYoshi.
void roofActor(void){
 u32 o=W(0x80361160u),seg=W(0x8033b414u);
 if(o<POOL||o>=POOL+240*608)return;
 if(ROOF_NPC.obj!=o||ROOF_NPC.area!=AREA||FRAME-ROOF_NPC.tick>3){
   ROOF_NPC.rider=ROOF_NPC.walk=ROOF_NPC.release=0;
   ROOF_NPC.obj=o;ROOF_NPC.area=AREA;
 }
 ROOF_NPC.tick=FRAME;
 if(seg<0x300000&&W(0x80570ffcu)==0x594f5348){
   u32 base=0x80000000u+seg;
   if(W(base+0x241e8)==0x0502348c){
     for(int j=0;j<2;j++){
       u32 p=base+(j?0x1dac0:0x1c540);
       W(p)=W(p+4)=0x102e7e00;W(p+8)=W(p+12)=0x205dff00;
     }
   }
 }
 W(o+0x130)=W(o+0x134)=0;
 if(ROOF_NPC.rider||ROOF_NPC.release)
   ((void(*)(int))0x8029f464)(ROOF_NPC.rider&&ROOF_NPC.walk);
 else ((void(*)(void))(W(o+0x14c)?0x802f8f08u:0x802f9054u))();
}
static int mountInput(int i,u32 ctrl,int wet){
 int punch=H(ctrl+18)&0x4000;
 int jump=(ACT&0x800)&&F(P+76)<0;
 int ok=!wet&&ACT&&!(ACT&0x7000)&&(ACT&0x1c0)<0xc0&&H(P+174)>=0x100&&
    !W(P+124)&&!W(P+132)&&!vehicle(i,BODY)&&!rearBusy(i);
 if(ROOF_NPC.rider==i+1){
   if(!roofLive()||!ok||BODY!=ROOF_NPC.body||(H(ctrl+18)&0x8000)){
     ROOF_NPC.rider=0;ROOF_NPC.release=FRAME;
     if(ok&&(H(ctrl+18)&0x8000)){F(P+64)+=80;action(0x03000880);F(P+76)=48;SPEED=24;H(ctrl+18)&=~0x8000;}
     return 0;
   }
   H(ctrl+18)&=~0xc00;
   return 0;
 }
 if(!ok||(!jump&&!punch))return 0;
 if(roofLive()&&!ROOF_NPC.rider&&FRAME-ROOF_NPC.release>24&&
    mountContact(ROOF_NPC.obj,punch,jump,115)){
   ROOF_NPC.rider=i+1;ROOF_NPC.body=BODY;
   F(P+60)=F(ROOF_NPC.obj+160);F(P+64)=F(ROOF_NPC.obj+164);
   F(P+68)=F(ROOF_NPC.obj+168);F(P+76)=0;action(0x0100088c);
 }else if(!joinFriend(i,punch,jump))return 0;
 H(ctrl+18)&=~0x4000;W(GEAR(i))=0;
 return 1;
}
static void roofPose(int i,u32 body){
 u32 o=ROOF_NPC.obj;
 if(!roofLive()||ROOF_NPC.body!=body)return;
 ROOF_NPC.walk=SPEED>1||SPEED< -1;
 position(o,F(P+60),F(P+64),F(P+68));
 H(o+28)=W(o+0xd4)=W(o+0xc8)=YAW;
 F(body+32)=F(P+60)-35*sn(YAW);F(body+40)=F(P+68)-35*cs(YAW);
 F(body+36)=F(P+64)+(ID==10?53:ID==9?95:72);
 if(ID==3||ID==9||ID==20||(ID>=21&&ID<=23))return;
 u32 v=W(body+60)==AVATAR+256?AVATAR+768:frame(body,AVATAR);
 if(v){H(v)=H(v+4)=0;H(v+2)=175;ROT(0,1)=ROT(1,2)=16384;ROT(2,2)=1600;ROT(3,2)=-1600;}
 if(v)for(int j=13;j<=17;j+=4){
    ROT(j,1)=j==13?-6500:6500;ROT(j,2)=-24300;
    ROT(j+1,2)=14400;ROT(j+2,2)=-8000;
 }
}
