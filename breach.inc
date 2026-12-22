// A fast breach keeps the swimming stroke but uses the native air collision
// step. Only the swimmer that launched owns the change to the jump animation.
#define WATER_JUMP 0x01000889u
#define FLUTTER 0x300024d2u
typedef struct {
  u32 age, blend, stroke, area;
  float planar, vertical;
  int pitch;
} Arc;
#define ARC(i) (*(volatile Arc *)(0x8064e500u + 32 * (i)))
_Static_assert(sizeof(Arc)<=32,"arc stride");

static float climb(u32 ctrl) {
  int tilt=(short)H(ctrl+2);
  return -.0105f*(tilt>72?72:tilt< -72?-72:tilt);
}
static void course(float planar,float vertical) {
  u16 yaw=H(P+46);
  F(P+84)=planar;
  F(P+72)=F(P+88)=planar*sn(yaw);
  F(P+80)=F(P+92)=planar*cs(yaw);
  F(P+76)=vertical;
}

// Called at the ordinary water jump animation site. No additional animation
// loads while the same stroke continues across the surface.
int breachAnim(u32 player,int original) {
  unsigned i=SLOT;
  if (player==P && i<4 && V(i).id==SWIMMER && ARC(i).age &&
      V(i).body==W(P+136) && V(i).tick==FRAME)
    original=ARC(i).stroke;
  return ((int (*)(u32,int))0x802509b8)(player,original);
}

static int crossing(int i,volatile View *v,u32 ctrl) {
  volatile Arc *a=&ARC(i);
  if (!a->age) return 0;
  if (ACT!=WATER_JUMP || a->area!=W(P+144) || a->age>48 ||
      (W(P+4)&4) || W(P+124) || W(P+132)) {
    a->age=0;
    return 0;
  }
  int level=(short)H(P+118);
  if (F(P+76)<0 && F(P+64)<=level-76 && F(P+112)<level-80) {
    a->age=0;
    if (H(ctrl+16)&0x8000) {
      // Skip the stationary plunge recovery and ease back into steering.
      a->vertical=F(P+76);
      a->blend=9;
      ((int (*)(u32,u32,u32))0x80252cf4)(P,FLUTTER,0);
      H(P+44)=-6200;
      F(P+84)=14;
      v->dive=32;
    }
    return 0;
  }
  a->age++;
  return 1;
}

static void launchArc(int i,u32 ctrl,volatile View *v) {
  volatile Arc *a=&ARC(i);
  float rise=climb(ctrl);
  if (a->blend || rise<.34f || v->dive<12 || WATER(i).carrier ||
      (v->pushed && FRAME-v->pushed<8)) return;
  int level=(short)H(P+118);
  if (F(P+64)<level-96 || F(P+108)<=level+120) return;
  int pose=H(v->body+56);
  a->stroke=pose>=170 && pose<=172 ? pose : 172;
  a->area=W(P+144);
  a->age=1;
  a->planar=54*(1-.55f*rise*rise);
  a->vertical=54*rise;
  a->pitch=(short)H(v->body+26);
  ((int (*)(u32,u32,u32))0x80252cf4)(P,WATER_JUMP,0);
  course(a->planar,a->vertical);
}

static void arcPose(int i,u32 body) {
  volatile Arc *a=&ARC(i);
  if (!a->age && !a->blend) return;
  if (a->age && ACT!=WATER_JUMP) {
    a->age=0;
    return;
  }
  // Bank the swimmer along the tangent, easing toward the ordinary stroke
  // as the water starts supporting him again.
  int goal=a->age ? (int)(-F(P+76)*194) : (short)H(body+26);
  int delta=goal-a->pitch;
  a->pitch+=delta>1150?1150:delta< -1150?-1150:delta;
  H(body+26)=a->pitch;
  if (a->blend) a->blend--;
}
