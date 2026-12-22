// Measure only the grounded character's mesh in view space. Each joint
// has its own fixed-point matrix, queued until after graph traversal.
typedef struct {
  float floor, gap, shift;
  u32 count, active, budget, matrices[40];
} Contact;
#define CONTACT(i) (*(volatile Contact *)(0x8064e800u+256*(i)))
#define VIEW_MATRIX(k) (0x8033bae8u+64*(k))
#define UP (VIEW_MATRIX(1)+16)
_Static_assert(sizeof(Contact)<=256,"contact slot");

static void groundState(int i,u32 body,volatile View *v) {
  volatile Contact *c=&CONTACT(i);
  unsigned a=ACT;
  c->active=0;
  c->shift=0;
  if (v->id==1 || v->id==2 || !(a-0x20460u<8 || a==0x21315 || a==0x21316)) return;
  if (!W(P+104) || F(P+64)-F(P+112)>3 || F(P+64)-F(P+112)<-3) return;
  int t=(short)H(body+64);
  // Preserve the launch and the small jump during the robot's restart.
  if(v->id==9 && a==0x20467 && (t<16 || t>=57)) return;
  c->floor=F(P+112);
  c->active=v->id==10?2:1;
}
static float vertical(u32 row) {
  return F(row)*F(UP)+F(row+4)*F(UP+4)+F(row+8)*F(UP+8);
}
static void sampleList(volatile Contact *c,u32 dl,const float *axis,int depth) {
  u32 p=ram(dl);
  if(depth>6 || (p&7)) return;
  while(p>=0x80000400u && p<=0x807ffff8u && c->budget) {
    c->budget--;
    u32 a=W(p),op=a>>24,b=W(p+4);
    if(op==0xb8) return;
    if(op==6) {
      sampleList(c,b,axis,depth+1);
      if(a&0x10000) return;
    } else if(op==4) {
      u32 s=ram(b), bytes=(((a>>20)&15)+1)*16;
      if(s<0x80000400u || s>0x80800000u-bytes || (s&3)) return;
      float low=c->gap;
      for(u32 j=s;j<s+bytes;j+=16) {
        float h=axis[3]+axis[0]*(short)H(j)+axis[1]*(short)H(j+2)+axis[2]*(short)H(j+4);
        if(h<low) low=h;
      }
      c->gap=low;
    }
    p+=8;
  }
}
static void sampleJoint(volatile Contact *c,u32 dl) {
  unsigned n=H(0x8033bae0u);
  if(n<2 || n>=32) return;
  u32 fixed=W(0x8033c2e8u+4*n);
  if(fixed<0x80000400u || fixed>0x803fffc0u || (fixed&7) || c->count>=40) {
    c->active=0;
    return;
  }
  u32 k=0;
  while(k<c->count && c->matrices[k]!=fixed) k++;
  if(k==c->count) c->matrices[c->count++]=fixed;
  // Racket is attached at the wrist but should not prop the body up.
  if((dl&0xffffff)==0x5f8000) return;
  u32 m=VIEW_MATRIX(n);
  float axis[4];
  for(int j=0;j<4;j++) axis[j]=vertical(m+16*j);
  axis[3]-=vertical(VIEW_MATRIX(1)+48)+c->floor;
  sampleList(c,dl,axis,0);
}
static void settle(volatile Contact *c) {
  float gap=c->gap;
  if(!c->active || !c->budget || !((gap>1 && gap<95)||(c->active==2 && gap< -1 && gap> -140))) return;
  c->shift=gap;
  for(int j=0;j<3;j++) {
    int delta=(int)(gap*F(UP+4*j)*65536.f);
    for(u32 k=0;k<c->count;k++) {
      u32 p=c->matrices[k]+24+2*j;
      u32 value=((u32)H(p)<<16)|H(p+32);
      value-=delta;
      H(p)=value>>16;
      H(p+32)=value;
    }
  }
}
