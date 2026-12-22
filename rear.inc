// GEAR is keyed by controller even while the engine swaps the main avatar.
static int motorcycle(int j,u32 body){
 u32 g=GEAR(j),id=W(g+16);
 return body>=0x80000000u&&body<0x807ffda0u&&W(g)==body&&W(g+4)==AREA&&
   W(g+8)==j&&FRAME-W(g+12)<=1&&B(g+28)==BIKE&&id>=6&&id<26&&
   !(id>=10&&id<=12)&&!(id>=16&&id<20)&&id!=14;
}
#define RIDE SEAT(n)
int rearValid(int n){
 return RIDE.carrier<4&&motorcycle(RIDE.carrier,RIDE.obj);
}
static void rearAnchor(int n){
 u32 o=RIDE.obj;
 int yaw=H(o+28);
 RIDE.yaw=yaw;
 int back=RIDE.avatar==20?102:65;
 RIDE.x=F(o+32)-back*sn(yaw);
 RIDE.z=F(o+40)-back*cs(yaw);
 RIDE.height=RIDE.avatar==0?48:RIDE.avatar==20?50:RIDE.avatar==9?76:RIDE.avatar==3?42:RIDE.avatar>=21&&RIDE.avatar<=23?75:0;
 RIDE.y=F(o+36)+RIDE.height;
 RIDE.tick=FRAME;
}
void rearSync(int n,int slot){
 if(!rearValid(n)){RIDE.passenger=0;return;}
 if(slot==RIDE.carrier){
   RIDE.floor=W(P+104);RIDE.ground=F(P+112);
 }
 rearAnchor(n);
 u32 r=RIDE.body;
 if(!RIDE.seated||!r)return;
 // Both controller orders draw from the driver's final transform.
 int age=FRAME-RIDE.boarded;
 float rise=age>=0&&age<8?38*sn(age*4096):0;
 F(r+32)=RIDE.x;F(r+36)=RIDE.y+rise;F(r+40)=RIDE.z;
 H(r+28)=RIDE.yaw;H(r+26)=H(r+30)=0;
}
static int rearBusy(int i){
 return ON_TOP(i)||CARRYING(i)||(W(0x80594100)&&W(0x80594108)&&
    (W(0x80594108)==i+1||W(0x80594104)==i));
}
static int rearBoard(int i,u32 ctrl){
 if(!ACT||(ACT&0x7000)||(ACT&0x1c0)>=0xc0||W(P+124)||W(P+132)||
    H(P+174)<0x100||vehicle(i,BODY)||rearBusy(i))return 0;
 int n=SEAT(0).passenger!=0;
 if(RIDE.passenger)return 0;
 float best=145*145;
 int driver=-1;
 for(int j=0;j<4;j++){
   u32 o=W(GEAR(j));
   if(j==i||!motorcycle(j,o)||rearBusy(j))continue;
   float x=F(o+32)-F(P+60),y=F(o+36)-F(P+64),z=F(o+40)-F(P+68);
   float d=x*x+z*z;
   if(d>=best||y>100||y< -100||x*sn(YAW)+z*cs(YAW)<-28)continue;
   if(wall(F(P+60)+x*.5f,F(P+64)+65,F(P+68)+z*.5f))continue;
   best=d;driver=j;
 }
 if(driver<0)return 0;
 RIDE.carrier=driver;RIDE.obj=W(GEAR(driver));RIDE.avatar=ID;
 RIDE.area=AREA;RIDE.floor=W(P+104);RIDE.ground=F(P+112);
 RIDE.body=BODY;RIDE.seated=RIDE.drop=RIDE.side=RIDE.punch=0;
 RIDE.rear=1;RIDE.boarded=FRAME;RIDE.passenger=i+1;
 rearAnchor(n);
 W(GEAR(i))=0;
 H(ctrl+18)&=~0x4000;
 return 1;
}
// Move an occupied rear record if the second pair needs this family seat.
int familySeat(int n){
 if(!RIDE.passenger||!RIDE.rear)return 1;
 if(SEAT(1-n).passenger)return 0;
 for(unsigned k=0;k<sizeof(Shoulders);k+=4)W((u32)&SEAT(1-n)+k)=W((u32)&RIDE+k);
 RIDE.passenger=0;
 return 1;
}
static void rearPose(int i,u32 body,int n){
 if(!RIDE.rear||!RIDE.seated||RIDE.body!=body)return;
 // Fit the long skirt and large shell above the rear wheel. Restore before
 // the next player update, including on controller changes.
 if((ID==0||ID==20)&&!S.scaled){
   for(int k=0;k<3;k++){
     S.original[k]=F(body+44+k*4);
     F(body+44+k*4)*=ID==0?.67f:.55f;
   }
   S.scaled=0x52454152;
 }
 // Dedicated rigs retain their own joint tables.
 if(ID==20||(ID>=21&&ID<=23)){
   H(body+26)=1200+(int)(sn(FRAME*2500)*260);
   return;
 }
 u32 v=W(body+60)==AVATAR+256?AVATAR+768:frame(body,AVATAR);
 if(!v)return;
 int bounce=sn(FRAME*2500)*320;
 if(ID==9){
   ROT(2,0)=1900+bounce;
   ROT(5,0)=ROT(6,0)=-12300;
   ROT(5,2)=2900;ROT(6,2)=-2900;return;
 }
 if(ID==3){
   ROT(2,2)=2100+bounce;ROT(7,2)=-9600;ROT(11,2)=-9600;
   ROT(14,2)=ROT(20,2)=-7600;
   ROT(15,2)=ROT(21,2)=8500;return;
 }
 for(int j=0;j<63;j++)H(v+2*j)=0;
 H(v+2)=ID==0?218:282;ROT(0,1)=ROT(1,2)=16384;
 ROT(2,2)=1800+bounce;ROT(3,2)=-1600;
 for(int j=4;j<=8;j+=4){
   int sign=j==4?1:-1;
   ROT(j,2)=-18184;ROT(j+1,1)=sign*4700;
   ROT(j+1,2)=23800;ROT(j+2,2)=7700-bounce;
   ROT(j+8,2)=-16384;ROT(j+9,1)=-sign*5200;
   ROT(j+9,2)=-26600;ROT(j+10,2)=13000;ROT(j+11,2)=-19168;
 }
}
#undef RIDE
