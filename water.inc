static void releaseWater(int i) {
  volatile Water *p = &WATER(i);
  if (p->rider && p->rider <= 4 && WATER(p->rider-1).carrier == i+1)
    WATER(p->rider-1).carrier = 0;
  if (p->carrier && p->carrier <= 4 && WATER(p->carrier-1).rider == i+1)
    WATER(p->carrier-1).rider = 0;
  p->carrier = p->rider = 0;
}
static int present(volatile Water *q) {
  return q->wet && FRAME - q->tick <= 1 && q->area == W(P+144);
}
static void waterInput(int i, u32 ctrl, volatile View *v) {
  volatile Water *p = &WATER(i);
  int id = v->id;
  int wet = swim() && H(P+174) >= 0x100;
  if (!wet || !present(p) || p->body != v->body || p->id != id ||
      (p->rider && !present(&WATER(p->rider-1))) ||
      (p->carrier && !present(&WATER(p->carrier-1)))) {
    releaseWater(i);
    p->punch = 0;
  }
  p->wet = wet;
  p->tap = p->boost = 0;
  if (!wet) return;
  p->id = id;
  p->body = v->body;
  p->area = W(P+144);
  p->tick = FRAME;
  p->x = F(P+60);
  p->y = F(P+64);
  p->z = F(P+68);
  p->yaw = H(P+46);
  int tap = H(ctrl+18);
  if (p->carrier) {
    if (tap & 0x8000) releaseWater(i);
    else H(P+46) = p->yaw = WATER(p->carrier-1).yaw;
  }
  if (id < 3 && !p->carrier) return;
  if (p->punch) p->punch--;
  if (id == AQUA && !p->carrier) {
    p->boost = F(ctrl+12) > 5 || (H(ctrl+16)&0x8000);
    if (p->boost) H(ctrl+16) |= 0x8000;
  }
  if (!(tap & (FAMILY(id)?0x4800:0x4000))) return;
  H(ctrl+18) &= ~0x4000;
  if (p->rider) {
    releaseWater(i);
    return;
  }
  if (p->punch > 3) return;
  float dx = sn(p->yaw), dz = cs(p->yaw);
  if (!p->carrier && id >= 8 && id <= 11) {
    float best = FAMILY(id)?185*185:165*165;
    int slot = -1;
    for (int j=0;j<4;j++) {
      volatile Water *q = &WATER(j);
      if (j==i || !present(q) || q->rider || q->carrier || q->id != B(AV+j))
        continue;
      float x=q->x-p->x, y=q->y-p->y, z=q->z-p->z;
      float d=x*x+y*y+z*z;
      if (d<best && (FAMILY(id) || x*dx+z*dz>=-8) && !wall(p->x+x*.5f,p->y+55,p->z+z*.5f)) {
        best=d;
        slot=j;
      }
    }
    if (slot>=0) {
      p->rider=slot+1;
      WATER(slot).carrier=i+1;
      return;
    }
  }
  p->tap=1;
  p->punch=10;
  if (id!=SWIMMER && id!=AQUA && !wall(p->x+dx*50,p->y+50,p->z+dz*50))
    strike(&FIN(i),p->x+dx*64,p->y+56,p->z+dz*64,90);
}
// Return a velocity to the normal swim solver so walls, floors and ceilings
// still constrain passengers. Break the link before a warp can drag anyone.
static int tow(int i,u32 out) {
  volatile Water *p=&WATER(i);
  if (!p->carrier) return 0;
  volatile Water *q=&WATER(p->carrier-1);
  float reach=FAMILY(q->id)?-34:108;
  float x=q->x+reach*sn(q->yaw)-F(P+60), z=q->z+reach*cs(q->yaw)-F(P+68);
  float y=q->y+(FAMILY(q->id)?115:8)-F(P+64);
  if (!present(q)||x*x+y*y+z*z>300*300||wall(q->x+.5f*reach*sn(q->yaw),q->y+55,q->z+.5f*reach*cs(q->yaw))) {
    releaseWater(i);
    return 0;
  }
  F(out)=x; F(out+4)=y; F(out+8)=z;
  return 1;
}
