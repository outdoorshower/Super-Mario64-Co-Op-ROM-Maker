// One playable boss per group. Only the active controller bank writes P.
typedef struct {
 u32 owner,slot,player,boss,area,tick,release,age;
 int angle,spin,last,stick;
 float x,y,z;
} Tail;
#define T (*(volatile Tail*)0x8071f500u)
#define TAIL __attribute__((section(".tail"),noinline))
static TAIL int tailInput(int i,u32 ctrl,int wet){
 u32 tap=H(ctrl+18),held=H(ctrl+16);
 int eligible=!wet&&ACT&&!(ACT&0x7000)&&(ACT&0x1c0)<0xc0&&H(P+174)>=0x100&&
    !W(P+124)&&!W(P+132)&&!vehicle(i,BODY)&&!rearBusy(i)&&ROOF_NPC.rider!=i+1;
 if(T.owner&&(FRAME-T.tick>1||T.area!=AREA||T.slot>=4||T.owner>4||
    B(0x80580004+T.slot)!=20||!B(0x80580000+T.slot)||!B(0x80580000+T.owner-1)))
    T.owner=0;
 if(!T.owner&&ID!=20&&eligible&&!(ACT&0x800)&&(tap&0x4000)){
  for(int j=0;j<4;j++){
   volatile State *b=(volatile State*)(0x8071f000u+j*128);
   u32 o=b->body;
   if(i==j||b->id!=20||B(0x80580004+j)!=20||!B(0x80580000+j)||
      b->area!=AREA||FRAME-b->tick>1||b->jet||b->slam||vehicle(j,o)||rearBusy(j)||
      o<0x80000000u||o>0x807ffda0u)continue;
   float x=F(o+32)-F(P+60),y=F(o+36)-F(P+64),z=F(o+40)-F(P+68);
   int a=H(o+28);
   if(x*x+z*z>260*260||y>95||y< -85||x*sn(a)+z*cs(a)<30||
      x*sn(YAW)+z*cs(YAW)<15||wall(F(P+60)+x*.5f,F(P+64)+60,F(P+68)+z*.5f))continue;
   T.owner=i+1;T.slot=j;T.player=BODY;T.boss=o;T.area=AREA;
   T.release=T.age=T.spin=T.stick=0;T.angle=YAW;
   sound(0x50058080,o);break;
  }
 }
 if(!T.owner)return 0;
 if(T.owner==i+1){
  if(!eligible||T.player!=BODY||(ACT&0x800)){T.owner=0;return 0;}
  T.tick=FRAME;
  if(T.release)return 0;
  int x=(short)H(ctrl),y=(short)H(ctrl+2);
  if(x*x+y*y>24*24){
   int a=((short(*)(float,float))0x8037a9a8)((float)y,(float)x);
   int delta=T.stick?(short)(a-T.last):0;
   T.last=a;T.stick=1;
   if(delta<24576&&delta> -24576)T.spin=(int)clip(T.spin+delta/5,7200);
  }else T.stick=0;
  T.angle=(u16)(T.angle+T.spin);T.spin=T.spin*93/100;
  if(!(T.age%12)&&(T.spin>1600||T.spin< -1600))sound(0x50078080,T.boss);
  T.x=F(P+60);T.y=F(P+64);T.z=F(P+68);
  if(T.age&&(!(held&0x4000)||(tap&0x4000)||T.age>270))T.release=1;
  T.age++;
  H(ctrl+18)=0;
  YAW=H(BODY+28)=T.angle;SPEED=F(P+72)=F(P+80)=0;
  return 1;
 }
 if(T.slot!=i)return 0;
 if(!eligible||T.boss!=BODY){T.owner=0;return 0;}
 float s=sn(T.angle),c=cs(T.angle);
 float r=180;
 while(r>0&&wall(T.x+r*s,T.y+85,T.z+r*c))r-=45;
 F(P+60)=T.x+r*s;F(P+64)=T.y+46;F(P+68)=T.z+r*c;
 position(BODY,F(P+60),F(P+64),F(P+68));
 YAW=H(BODY+28)=T.angle;
 H(ctrl+18)=0;
 if(T.release){
  float gain=(T.spin<0?-T.spin:T.spin)/6700.f;
  action(0x0100088c);SPEED=53+gain*69;F(P+76)=36+gain*31;
  F(P+72)=SPEED*s;F(P+80)=SPEED*c;
  H(BODY+26)=0;T.owner=0;sound(0x50058080,BODY);
 }else{
  H(BODY+26)=-3700;SPEED=F(P+72)=F(P+76)=F(P+80)=0;
 }
 return 1;
}
