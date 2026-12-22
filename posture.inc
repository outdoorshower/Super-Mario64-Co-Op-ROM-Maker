// Final mesh transforms only. Never move a hitbox or the camera target.
// Both alternate skeletons supply a private frame through extras().
#define JOINT(j,k) H(values+6+6*(j)+2*(k))
static float unit(float x) { return x<0?0:x>1?1:x; }
static float ease(float x) { x=unit(x); return x*x*(3-2*x); }

static void restartBot(u32 o,u32 values,int f) {
  // Native landing lasts 80 frames. Slide on the back shell, unlock
  // the waist, then catch the wheels on the landing cue at frame 68.
  float down=ease(f/8.f)-ease((f-57)/11.f);
  float snap=sn((f-68)*4096)*unit((80-f)/12.f);
  if(f<68) snap=0;
  float pop= f>57 && f<68 ? sn((f-57)*2979) : 0;
  float brace=ease((f-46)/8.f)-ease((f-62)/7.f);
  float bounce=f>=8 && f<16 ? sn((f-8)*4096) : 0;
  JOINT(0,0)=(int)(-16384*down+2900*snap);
  JOINT(2,0)=(int)(3900*brace-1800*snap);
  JOINT(4,0)=(int)(2200*brace+900*snap);
  JOINT(5,0)=JOINT(6,0)=(int)(-5500*down-9000*brace);
  JOINT(5,2)= (int)(5200*down+4500*pop);
  JOINT(6,2)=-(short)JOINT(5,2);
  F(o+36)=F(P+64)-43*down+9*bounce+38*pop;
  H(o+26)=H(o+30)=0;
}

static void gripEdge(u32 o,u32 values,int wheel,int act,int frame) {
  // Climb-down plays in reverse. Both halves of a slow climb share
  // the same native animation frame counter, even on a model swap.
  float up=act==0x14b?0:act==0x14e?1-ease(frame/10.f):
           ease(frame/(act==0x14f?7.f:26.f));
  float hang=1-up, pull=4*up*hang;
  u16 yaw=H(P+46);
  float back=hang*(wheel?46:56)-14*up;
  F(o+32)=F(P+60)-sn(yaw)*back;
  F(o+40)=F(P+68)-cs(yaw)*back;
  F(o+36)=F(P+64)-(wheel?135:130)*hang+20*pull;
  H(o+28)=yaw;
  H(o+26)=(int)(2900*pull);
  H(o+30)=0;
  if(wheel){
    JOINT(2,0)=(int)(-800*hang);
    JOINT(4,0)=(int)(-2300*hang);
    JOINT(5,0)=JOINT(6,0)=(int)(-24700*hang-3200*pull);
    JOINT(5,2)=(int)(2000*hang);
    JOINT(6,2)=-(short)JOINT(5,2);
  } else {
    JOINT(3,0)=0;
    for(int j=0;j<2;j++) {
      JOINT(6+j*4,2)=(int)(-23229-3100*hang-4000*pull);
      JOINT(7+j*4,2)=(int)(-19858-7800*hang+3600*pull);
      JOINT(15+j*6,2)+=(int)((j?4000:-2500)*hang);
    }
  }
}

static void paddle(u32 o,u32 values,int wheel,u32 phase) {
  float pace=unit(F(P+84)/14.f);
  float wave=sn(phase), sweep=cs(phase);
  float kick=sn(phase*2);
  u16 yaw=H(P+46);
  int pitch=2400+(int)(pace*8400+wave*650)-(short)H(P+44);
  H(o+26)=pitch;
  H(o+28)=yaw;
  H(o+30)=(int)(sweep*(550+1200*pace));
  // Pivot around the chest. The idle stroke keeps the head above water.
  float d=70*sn(pitch);
  F(o+32)=F(P+60)-d*sn(yaw);
  F(o+40)=F(P+68)-d*cs(yaw);
  F(o+36)=F(P+64)+70*(1-cs(pitch))+4*wave;
  for(int j=0;j<2;j++) {
    int side=j?1:-1;
    if(wheel){
      JOINT(5+j,0)=(int)(-9300+side*wave*7400);
      JOINT(5+j,2)=(int)(-side*(4400+2600*sweep));
      JOINT(4,0)=-pitch/2;
    } else {
      JOINT(3,0)=(int)(sweep*850);
      JOINT(3,2)+=pitch/2;
      JOINT(6+j*4,1)=(int)(side*(4000+3000*sweep));
      JOINT(6+j*4,2)+=(int)(wave*6900-2200);
      JOINT(7+j*4,2)+=(int)(sweep*4200);
      JOINT(15+j*6,2)+=(int)(side*kick*(2200+3600*pace));
      JOINT(16+j*6,2)+=(int)(side*sweep*2400);
    }
  }
}
static void posture(int i,u32 o,volatile View *view) {
  u32 a=0x805a8000u+4096*i;
  if(W(o+60)!=a+256) return;
  int wheel=view->id==9;
  int compact=H(a+266)==24;
  if(!wheel && !compact) return;
  u32 values=a+768;
  int action=ACT&511;
  int f=(short)H(o+64);
  if(f<0) f=0;
  if(wheel && ACT==0x20467) restartBot(o,values,f);
  else if(wheel && (ACT==0x1928 || ACT==0x192a || ACT==0x192c)){
    JOINT(0,0)=-(int)(7600*ease(view->timer/16.f));
    JOINT(5,2)=6700;
    JOINT(6,2)=-6700;
  } else if(action>=0x14b && action<=0x14f) {
    if(compact) f=(short)H(0x80580610u+64*i);
    gripEdge(o,values,wheel,action,f<0?0:f);
  } else if(swim() && !WATER(i).carrier && !WATER(i).rider && !WATER(i).punch) {
    paddle(o,values,wheel,H(a+36)*2304);
  }
}
#undef JOINT
