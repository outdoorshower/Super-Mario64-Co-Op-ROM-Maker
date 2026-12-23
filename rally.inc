// The wired profile maps GC Y to C-left, L to Z. Read the port mailbox
// before simulation swaps any of the four player banks.
#define CHORD 0x24020000u
// Separate the roster button from the game's held swimming controls.
// Track edges by physical port so a controller reorder cannot replay one.
#define LOOK_HELD B(SLOTS+0x80a)
#define LOOK_TAP B(SLOTS+0x80b)
#define LATCH B(SLOTS+0x808)
extern int wall(float,float,float);
// The original partner bank omits area and controller pointers.
static u32 areaOf(u32 p) { return W((p==Q?P:p)+144); }
static int playable(u32 p) {
  return W(p+136) && areaOf(p) && H(p+174)>=0x100 && W(p+12) &&
         (W(p+12)&0x1c0)!=0x100 && !W(p+132);
}
#define GUIDE B(SLOTS+0x809)
#define PARTY __attribute__((section(".party"),noinline))
static int door(u32 a) {
  return (a>=0x1320 && a<=0x1322) || a==0x132e || a==0x132f || a==0x1331;
}
static void PARTY regroup(int caller,int crossing) {
  u32 src=state(caller);
  int rank=0,used=0;
  unsigned axis=(H(src+46)>>4)*4;
  float x=F(src+60),y=F(src+64),z=F(src+68);
  int wet=(W(src+12)&0x2000)!=0;
  // Release links before a seat can pull a recalled player away again.
  if(!crossing) SEAT(0).passenger=SEAT(1).passenger=W(0x80594100)=0;
  for(int i=0;i<4;i++) {
    W(0x8064e610+64*i)=W(0x8064e614+64*i)=0;
    W(0x8064e500+32*i)=0;
  }
  for(int i=0;i<4;i++) {
    u32 dst=state(i);
    if(i==caller || !B(SLOTS+i) || (!playable(dst) && !(crossing && door(W(dst+12)) && W(dst+136) && H(dst+174)>=0x100)) || areaOf(dst)!=areaOf(src)) continue;
    // A recall bypasses the native cannon launch. Restore the render bit
    // and let the barrel reset without applying the launch velocity.
    if(W(dst+12)==0x1371){
      H(W(dst+136)+2)|=1;
      u32 barrel=W(dst+128),view=W(dst+148);
      if(barrel>=0x80000000u && barrel<=0x807ffeb0u && !(barrel&3)){
        W(barrel+0x14c)=2;
        if(view>=0x80000000u && view<=0x807fffdcu && !(view&3) &&
           W(view+32)==barrel) W(view+32)=0;
        if(W(dst+120)==barrel)W(dst+120)=0;
      }
      W(dst+128)=0;
    }
    // Dismount first so a moving vehicle cannot restore its previous position.
    if(!(crossing && CARRYING(i) && SEAT(SEAT(1).carrier==i && SEAT(1).passenger).rear)){
      W(0x80763f00+64*i)=0;
      B(0x80763f1c+64*i)=0;
    }
    W(0x8071f010+128*i)=0;
    W(0x8071f034+128*i)=0;
    float dx=0,dz=0,h=F(src+112);
    u32 floor=W(src+104);
    // Keep inside the doorway during traversal. Fan out on its far side.
    if(crossing!=1) {
      int order=rank++;
      for(int k=0;k<4;k++){
        int n=(order+k)&3;
        if(used&(1<<n))continue;
        float offset=(n<2?88.f:176.f)*(n&1?-1:1);
        float ax=offset*F(0x80387000+axis),az=-offset*F(0x80386000+axis);
        u32 f=0;
        float height=((float (*)(float,float,float,u32*))0x80381900)(x+ax,y+50,z+az,&f);
        if(!f || height>y+24 || (!wet && height<F(src+112)-45) ||
           wall(x+ax*.5f,y+65,z+az*.5f) || wall(x+ax,y+65,z+az)) continue;
        used|=1<<n; dx=ax; dz=az; h=height; floor=f; break;
      }
    }
    F(dst+60)=x+dx; F(dst+64)=y+4; F(dst+68)=z+dz;
    W(dst+104)=floor; F(dst+112)=h;
    W(dst+116)=W(src+116);
    W(dst+96)=W(dst+100)=0;
    F(dst+108)=F(src+108);
    for(int k=72;k<96;k+=4) W(dst+k)=0;
    H(dst+44)=H(dst+48)=0;
    H(dst+46)=H(src+46);
    W(dst+12)=wet?(W(dst+124)?0x380022c1:0x380022c0):
                  (W(dst+124)?0x0100088d:0x0100088c);
    W(dst+20)=W(dst+24)=W(dst+28)=0;
    sync_body(dst);
  }
}

#define TRANSIT __attribute__((section(".selector"),noinline))
int TRANSIT carryScene(int slot,u32 action){
  return action==0x133d || door(action) || SEAT_GRACE(slot);
}
// Refresh both anchors before either controller runs. Room loads can move
// the two players farther apart than the normal saddle separation limit.
static TRANSIT void carryAcross(int crossing){
  for(int i=0;i<4;i++)if(SEAT_GRACE(i))SEAT_GRACE(i)--;
  for(int n=0;n<3;n++){
    int saddle=n==2;
    u32 s=0x80594100u;
    if(saddle && !W(s))continue;
    int j=(saddle?W(s+8):SEAT(n).passenger)-1;
    int i=saddle?W(s+4):SEAT(n).carrier;
    if((unsigned)j>=4 || (unsigned)i>=4 || i==j || !B(SLOTS+i)||!B(SLOTS+j))continue;
    u32 a=state(i),b=state(j),o=W(a+136),r=W(b+136);
    if(!o||!r||!areaOf(a)||H(a+174)<0x100||H(b+174)<0x100)continue;
    if(crossing||W(a+12)==0x133d)SEAT_GRACE(i)=4;
    if(!SEAT_GRACE(i))continue;
    if(saddle){
      W(s+12)=areaOf(a); W(s+16)=o; W(s+20)=0; W(s+44)=r;
      F(s+28)=F(a+60); F(s+32)=F(a+64)+115; F(s+36)=F(a+68);
      W(s+40)=H(a+46); W(s+48)=W(a+104); W(s+52)=W(a+112);
    }else{
      SEAT(n).area=areaOf(a); SEAT(n).obj=o; SEAT(n).body=r;
      SEAT(n).tick=W(0x8032d5d4); SEAT(n).yaw=H(a+46);
      SEAT(n).floor=W(a+104); SEAT(n).ground=F(a+112);
      SEAT(n).x=F(a+60); SEAT(n).y=F(a+64)+SEAT(n).height; SEAT(n).z=F(a+68);
      if(SEAT(n).rear){
        u32 g=0x80763f00u+64*i;
        W(g)=o; W(g+4)=areaOf(a); W(g+12)=W(0x8032d5d4);
      }
    }
    if(crossing && j+1!=GUIDE && !W(b+124) && !W(b+132)){
      W(b+12)=0x0100088c;
      for(int k=60;k<=68;k+=4)W(b+k)=W(a+k);
      F(b+64)+=saddle?115:SEAT(n).height;
      sync_body(b);
    }
  }
}
// Only the opener owns the native key, star, animation and warp scripts.
static void PARTY doors(void) {
  if(!DUAL || COUNT!=4) { GUIDE=0; return; }
  int last=GUIDE-1,leader=-1;
  for(int i=0;i<4;i++){
    u32 p=state(i),a=W(p+12);
    if(!B(SLOTS+i)||!W(p+136)||!areaOf(p)||H(p+174)<0x100||!door(a)) continue;
    // A warp can initialize both controllers with the same door exit.
    if(ON_TOP(i) || (W(0x80594100u) && W(0x80594108u)==i+1))continue;
    if(leader<0 || i==last)leader=i;
    if(a==0x1322){leader=i;break;}
  }
  GUIDE=leader+1;
  if(leader>=0)regroup(leader,1);
  else if(last>=0 && last<4 && B(SLOTS+last) && playable(state(last)))regroup(last,2);
  carryAcross(leader>=0||last>=0);
}
static void __attribute__((section(".selector"),noinline)) gather(void) {
  unsigned down=0,looks=0;
  int caller=-1;
  for(int i=0;i<4;i++) {
    unsigned port=B(SLOTS+i);
    u32 input=rawKeys(port);
    if(input&0x04000000u)looks|=port;
    if((input&CHORD)==CHORD) {
      down|=port;
      if(!(LATCH&port) && caller<0) caller=i;
    }
  }
  LOOK_TAP=looks&~LOOK_HELD&~down;
  LOOK_HELD=looks;
  LATCH=down;
  if(caller<0 || !DUAL || COUNT!=4) return;
  u32 src=state(caller);
  if(!playable(src)) return;
  if(!GUIDE)regroup(caller,0);
}
