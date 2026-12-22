// The wired profile maps GC Y to C-left, L to Z. Read the port mailbox
// before simulation swaps any of the four player banks.
#define CHORD 0x24020000u
#define LATCH B(SLOTS+0x808)
extern int wall(float,float,float);
// The original partner bank omits area and controller pointers.
static u32 areaOf(u32 p) { return W((p==Q?P:p)+144); }
static int playable(u32 p) {
  return W(p+136) && areaOf(p) && H(p+174)>=0x100 && W(p+12) &&
         (W(p+12)&0x1c0)!=0x100 && !W(p+132);
}
static void __attribute__((section(".selector"),noinline)) gather(void) {
  unsigned down=0;
  int caller=-1;
  for(int i=0;i<4;i++) {
    unsigned port=B(SLOTS+i);
    if((rawKeys(port)&CHORD)==CHORD) {
      down|=port;
      if(!(LATCH&port) && caller<0) caller=i;
    }
  }
  LATCH=down;
  if(caller<0 || !DUAL || COUNT!=4) return;
  u32 src=state(caller);
  if(!playable(src)) return;
  float x=F(src+60),y=F(src+64),z=F(src+68);
  int wet=(W(src+12)&0x2000)!=0;
  // Release links before a seat can pull a recalled player away again.
  SEAT(0).passenger=SEAT(1).passenger=W(0x80594100)=0;
  for(int i=0;i<4;i++) {
    W(0x8064e610+64*i)=W(0x8064e614+64*i)=0;
    W(0x8064e500+32*i)=0;
  }
  for(int i=0;i<4;i++) {
    u32 dst=state(i);
    if(i==caller || !B(SLOTS+i) || !playable(dst) || areaOf(dst)!=areaOf(src)) continue;
    // Prefer separate spots. At a cliff fall back to the caller's footprint.
    int side=(i-caller)&3;
    float dx=side==1?92:side==3?-92:0, dz=side==2?92:0;
    u32 floor=0;
    float h=((float (*)(float,float,float,u32*))0x80381900)(x+dx,y+50,z+dz,&floor);
    if(!floor || h>y+24 || (!wet && h<F(src+112)-45) ||
       wall(x+dx*.5f,y+65,z+dz*.5f) || wall(x+dx,y+65,z+dz)) {
      dx=dz=0;
      floor=W(src+104);
      h=F(src+112);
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
