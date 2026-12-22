// One visual per ability. Revalidate each engine slot before touching it.
#define ICE __attribute__((section(".ice"), noinline))
#define JET 0x80571040u
#define MIST 0x80571060u
#define SHELL 0x80571080u
#define STOP 0x805710a0u
typedef struct {
  u32 body, pc, behavior, flags, interact, timer, clock, area, shell;
  float x, y, z, dx, dz;
} Block;
typedef struct {
  u32 obj, tick;
} Visual;
typedef struct {
  Visual jet, mist;
  Block blocks[12];
} Winter;
#define frost (*(volatile Winter *)0x80573000u)
extern void position(u32, float, float, float);
extern void scale(u32, float);
static ICE int visibleFx(u32 o, u32 node) {
  return o >= POOL && o < END && (H(o + 0x74) & 1) && W(o + 20) == node &&
         W(o + 0x110) == node;
}
static ICE u32 drawFx(u32 o, u32 node, float x, float y, float z) {
  if (!visibleFx(o, node)) {
    o = ((u32 (*)(u32, u32, u32))0x8029edcc)(W(P + 136), 0, 0x13002a48);
    if (!o)
      return 0;
    W(o + 20) = W(o + 0x110) = node;
    W(o + 0x9c) = ~0u;
    W(o + 0x130) = W(o + 0x134) = 0;
  }
  position(o, x, y, z);
  return o;
}
static ICE void clean(volatile Visual *v, u32 node) {
  if (v->obj && NOW - v->tick > 1) {
    if (visibleFx(v->obj, node))
      H(v->obj + 0x74) = 0;
    v->obj = 0;
  }
}
static ICE int validBlock(volatile Block *b) {
  u32 o = b->body;
  return o >= POOL && o < END && (H(o + 0x74) & 1) && W(o + 0x1cc) == STOP &&
         W(o + 0x20c) == b->behavior;
}
static ICE void releaseBlock(volatile Block *b, int smash) {
  u32 o = b->body;
  if (visibleFx(b->shell, SHELL))
    H(b->shell + 0x74) = 0;
  if (validBlock(b)) {
    W(o + 0x1cc) = b->pc;
    W(o + 0x8c) = b->flags;
    W(o + 0x130) = b->interact;
    W(o + 0x9c) = 0;
    W(o + 0x134) = 0;
    W(o + 0x154) = b->timer;
    H(o + 0x40) = b->clock;
    if (smash) {
      H(o + 0x74) = 0;
      effect(0x502c8081);
      FX |= 0x10000;
    }
  }
  b->body = 0;
  b->shell = 0;
}
static ICE void freeze(u32 o) {
  for (int i = 0; i < 12; i++) {
    volatile Block *b = &frost.blocks[i];
    if (b->body)
      continue;
    b->body = o;
    b->pc = W(o + 0x1cc);
    b->behavior = W(o + 0x20c);
    b->flags = W(o + 0x8c);
    b->interact = W(o + 0x130);
    b->timer = W(o + 0x154);
    b->clock = H(o + 0x40);
    b->area = W(P + 144);
    b->x = F(o + 160);
    b->y = F(o + 164);
    b->z = F(o + 168);
    b->dx = b->dz = 0;
    b->shell = drawFx(0, SHELL, b->x, b->y, b->z);
    if (!b->shell) {
      b->body = 0;
      return;
    }
    W(o + 0x1cc) = STOP;
    W(o + 0x8c) = 1;
    W(o + 0x9c) = ~0u;
    W(o + 0x130) = W(o + 0x134) = 0;
    return;
  }
}
ICE int melt(float x, float y, float z) {
  for (int i = 0; i < 12; i++) {
    volatile Block *b = &frost.blocks[i];
    if (!b->body)
      continue;
    float u = b->x - x, w = b->z - z;
    if (u * u + w * w < 126 * 126 && absolute(b->y - y) < 178 &&
        validBlock(b)) {
      releaseBlock(b, 0);
      effect(0x50558081);
      return 1;
    }
  }
  return 0;
}
static ICE void shove(void) {
  for (int i = 0; i < 12; i++) {
    volatile Block *b = &frost.blocks[i];
    if (!b->body || b->area != W(P + 144) || b->dx || b->dz)
      continue;
    float x = b->x - F(P + 60), z = b->z - F(P + 68),
          dx = F(0x80386000u + (YAW >> 4) * 4),
          dz = F(0x80387000u + (YAW >> 4) * 4);
    int punch = ACT == PUNCH || ACT == BASH || (FLAGS & 0x700000);
    int r = punch ? 165 : 103;
    if ((punch || absolute(SPEED) > 3) && x * x + z * z < r * r &&
        absolute(b->y - F(P + 64)) < 125 && x * dx + z * dz >= -4) {
      b->dx = dx * 36;
      b->dz = dz * 36;
      effect(0x306e2081);
    }
  }
}
static ICE void iceTick(void) {
  clean(&frost.jet, JET);
  clean(&frost.mist, MIST);
  for (int i = 0; i < 12; i++) {
    volatile Block *b = &frost.blocks[i];
    u32 o = b->body;
    if (!o)
      continue;
    if (!validBlock(b) || b->area != W(P + 144) ||
        !visibleFx(b->shell, SHELL)) {
      releaseBlock(b, 0);
      continue;
    }
    if (b->dx || b->dz) {
      float x = b->x + b->dx, z = b->z + b->dz;
      if (wall(x, b->y + 48, z)) {
        releaseBlock(b, 1);
        continue;
      }
      u32 floor = 0;
      float h = ((float (*)(float, float, float, u32 *))0x80381900)(
          x, b->y + 60, z, &floor);
      if (!floor || h < b->y - 180) {
        releaseBlock(b, 0);
        continue;
      }
      b->x = x;
      b->z = z;
      b->y = h;
    }
    position(o, b->x, b->y, b->z);
    position(b->shell, b->x, b->y, b->z);
    H(o + 0x40) = b->clock;
    W(o + 0x154) = b->timer;
    W(o + 0x9c) = ~0u;
  }
}
static ICE void breath(void) {
  float x = F(P + 60), y = F(P + 64), z = F(P + 68),
        dx = F(0x80386000u + (YAW >> 4) * 4),
        dz = F(0x80387000u + (YAW >> 4) * 4);
  int d = 32;
  while (d < 480 && !wall(x + d * dx, y + 100, z + d * dz))
    d += 32;
  u32 o = frost.mist.obj = drawFx(frost.mist.obj, MIST, x, y + 128, z);
  frost.mist.tick = NOW;
  if (o) {
    H(o + 28) = W(o + 0xd4) = W(o + 0xc8) = YAW;
    H(o + 26) = 860;
    H(o + 30) = NOW * 1800;
    F(o + 52) = (d - 16) / 480.f;
  }
  for (o = POOL; o < END; o += 0x260)
    if (target(o) && !W(o + 0x134)) {
      float u = F(o + 160) - x, w = F(o + 168) - z, t = u * dx + w * dz;
      if (t > 0 && t < d - 16 && absolute(u * dz - w * dx) < 60 + t * .18f &&
          absolute(F(o + 164) - y) < 144)
        freeze(o);
    }
}
static ICE void robotPose(u32 a, u32 obj) {

  if (!AIRBORNE) {
    if (ACT == WALK)
      H(obj + 26) = 1200 + ((PHASE >> 2) & 1) * 200;
    return;
  }
  H(obj + 26) = SPEED > 8 ? 1800 : 0;
  float y = F(P + 64) + 5 * F(0x80386000u + (PHASE % 64) * 256);
  F(obj + 36) = y;
  u32 o = frost.jet.obj =
      drawFx(frost.jet.obj, JET, F(P + 60), y + 5, F(P + 68));
  frost.jet.tick = NOW;
  if (o) {
    H(o + 28) = YAW;
    F(o + 48) = .8f + (NOW % 4) * .12f;
  }
}
static ICE void stand(u32 obj, u32 a) {
  u32 v = frame(obj, a);
  if (!v)
    return;
  for (int i = 0; i < 63; i++)
    H(v + 2 * i) = 0;
  H(v + 2) = 184;
  ROT(0, 1) = 16384;
  ROT(1, 2) = 16384;
  ROT(3, 0) = (int)(F(0x80386000u + (PHASE % 128) * 128) * 850);
  for (int j = 4; j <= 8; j += 4) {
    int sign = j == 4 ? 1 : -1;
    ROT(j, 2) = -16384;
    ROT(j + 1, 2) = -16384;
    ROT(j + 1, 1) = -sign * 1800;
    ROT(j + 2, 2) = 1700;
    ROT(j + 8, 2) = -16384;
    ROT(j + 9, 2) = -16384;
    ROT(j + 9, 1) = -sign * 1800;
    ROT(j + 11, 2) = 16384;
    ROT(j + 11, 1) = sign * 1400;
  }
}

// Local animation channels on the private rig. Axis X pitches a hanging
// arm forward, Y pans the visor, Z rocks the body over the axle.
static void robotRig(u32 a, u32 obj, int pose) {
  u32 v = frame(obj, a);
  if (!v)
    return;
  for (int i = 0; i < 24; i++)
    H(v + 2 * i) = 0;

  unsigned act = ACT & 511;
  int low = (act >= 0x20 && act <= 0x24) || act == 0x48 || act == 0x59;
  B(a+61) = 0;
  if (low && !pose) {
    unsigned tick = ACT == LAST ? B(a+59) : 0;
    B(a+59) = tick < 30 ? tick+1 : 30;
    int depth = act==0x21 && tick<5 ? 30*(tick+1) :
                act==0x22 ? (tick<5 ? 30*(5-tick) : 0) : 150;
    B(a+61) = depth;
    B(a+56)=B(a+57)=0;
    H(obj+26)=H(obj+30)=0;
    H(obj+28)=YAW;
    F(obj+36) = F(P+64)-depth*.25f;
    int swing = act == 0x48 ? (int)(F(0x80386000u+(PHASE%16)*1024)*10300) : 0;
    ROT(5,0)=-5100+swing;
    ROT(6,0)=-5100-swing;
    ROT(5,2)=3000;
    ROT(6,2)=-3000;
    return;
  }
  if (act==0x87 || act==0xa6 || act==0xad || ACT==BACK || ACT==GP)
    B(a+56)=0;
  if (HELD >= 12 && !pose) {
    B(a + 56) = B(a + 57) = 0;
    H(obj + 26) = H(obj + 30) = 0;
    H(obj + 28) = YAW;
    return;
  }
  int attack = ACT == PUNCH || ACT == BASH;
  if (attack && !B(a + 57)) {
    B(a + 56) = 12;
    B(a + 58) ^= 1;
  }
  B(a + 57) = attack;
  if (pose)
    B(a + 56) = 0;
  if (pose || B(a + 56)) {
    int right = pose ? pose <= 12 : B(a + 58);
    int power = pose == 25 ? 10 : powerAt(pose ? pose : B(a + 56));
    int sign = right ? 1 : -1, arm = right ? 5 : 6;
    ROT(2, 1) = -sign * power * 370;
    ROT(2, 0) = power * 240;
    ROT(4, 1) = sign * power * 490;
    ROT(4, 0) = power * 220;
    ROT(arm, 0) = -power * (pose == 25 ? 1850 : 1630);
    ROT(11 - arm, 0) = power * 545;
    if (B(a + 56))
      B(a + 56)--;
    return;
  }
  if (act==0x87 || act==0xa6 || act==0xad) {
    int t=ACT==LAST?B(a+59):0;
    int n = act==0x87 ? 20 : 13;
    B(a+59)=t<n?t+1:n;
    ROT(0,0)=t<n ? (act==0xad ? -1 : 1)*(t+1)*65536/n : 0;
    ROT(2,0)=1900;
    ROT(5,2)=5800;
    ROT(6,2)=-5800;
  } else if (ACT == GP || ACT == BACK) {
    // Backflip does not advance the action timer on every frame.
    int n = ACT == GP ? 9 : 17;
    int tick = ACT == LAST ? B(a + 59) : 0;
    B(a + 59) = tick < n ? tick + 1 : n;
    if (tick < n) {
      ROT(0, 0) = (ACT == GP ? 1 : -1) * (tick + 1) * 65536 / n;
      ROT(4, 0) = 3400;
      ROT(5, 2) = 2900;
      ROT(6, 2) = -2900;
    }
  } else if (ACT == IDLE && HELD < 12) {
    static const short beat[] = {0, 1,  2,  2,  2,  1,  0, 0,
                                 0, -1, -2, -2, -2, -1, 0, 0};
    int step = (PHASE >> 1) & 15;
    int b = beat[step];
    ROT(4, 1) = beat[(step + 2) & 15] * 1700;
    ROT(4, 0) = beat[(step * 2) & 15] * 560;
    ROT(2, 2) = b * 615;
    ROT(2, 1) = b * 800;
    ROT(5, 2) = 2300 + b * 1100;
    ROT(6, 2) = -2300 + b * 1100;
    ROT(5, 0) = -3700 - b * 2350;
    ROT(6, 0) = -3700 + b * 2350;
  } else if (ACT == WALK || AIRBORNE) {
    int b = (int)(F(0x80386000u + (PHASE % 24) * 680) * 1250);
    ROT(4, 0) = -1400;
    ROT(5, 0) = 2400 + b;
    ROT(6, 0) = 2400 - b;
  }
}
