// One Yoshi is allowed on the roster. All attacks use the active player's pose.
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
#define W(x) (*(volatile u32 *)(x))
#define H(x) (*(volatile u16 *)(x))
#define B(x) (*(volatile u8 *)(x))
#define F(x) (*(volatile float *)(x))
#include "shoulders.h"
#include "vehicle.h"
#define P 0x8033b170u
#define AVATARS 0x80580004u
#define POOL 0x8033d488u
#define END (POOL + 240 * 0x260)
#define TABLE (W(0x8033b44cu) | 0x80000000u)
#define GEOMETRY 0x80593000u
#define VERTICES 0x8055cb88u
#define ORIGINAL 0x80595000u
#define TAG 0x59534849u
typedef struct {
  u32 obj;
  float x, y, z, dx, dz;
  int ticks;
} Shot;
typedef struct {
  u32 ready, filled, phase, hits, tongue, held, area, serial;
  float dx, dz, reach;
  u32 yaw, owner, body;
  Shot fire[3];
  u32 eaten, shots, charge, queued;
  u32 caught;
  float originX, originY, originZ, extent;
  u32 spinRequest, swept[8];
} Attack;
#define A (*(volatile Attack *)0x80594000u)
static float absolute(float f) { return f < 0 ? -f : f; }
static int active(u32 o) { return o >= POOL && o < END && (H(o + 0x74) & 1); }
int target(u32 o) {
  if (!active(o) || W(o + 0x9c) || !(H(o + 2) & 1) || (H(o + 2) & 16))
    return 0;
  // Explicit behavior IDs exclude every player, boss, NPC, switch, and pickup.
  u32 local=W(o+0x20c)-(W(0x8033b42c)|0x80000000u);
  if(local==0x18000||local==0x18100||local==0x18200)return 1;
  switch (W(o + 0x20c) - TABLE) {
  case 0x4580: return B(o+0x189)==1; // ordinary shelled patrol, never the racer
  case 0x472c: // Goomba
  case 0x46dc: // Fly Guy
  case 0x4698: // Swoop
  case 0x5468: // Skeeter
  case 0x2b5c: // Scuttlebug
  case 0x12b4: // Spindrift
  case 0x5120: // Fire Piranha
  case 0x1fbc: // Piranha Plant
  case 0x51e0: // Snufit
  case 0x4a00: // Monty Mole
  case 0x179c: // Bullet Bill
    return 1;
  case 0x3174:
    return W(o + 0x124) == 0; // unheld hostile Bob-omb
  default:
    return 0;
  }
}
void position(u32 obj, float x, float y, float z) {
  F(obj + 160) = F(obj + 32) = x;
  F(obj + 164) = F(obj + 36) = y;
  F(obj + 168) = F(obj + 40) = z;
}
void scale(u32 obj, float r) {
  F(obj + 44) = F(obj + 48) = F(obj + 52) = r;
}
static u32 spawn(u32 parent, u32 model, u32 behavior) {
  return ((u32 (*)(u32, u32, u32))0x8029edcc)(parent, model, behavior);
}
void sound(u32 id, u32 obj) {
  ((void (*)(u32, u32))0x8031eb00)(id | 1u, obj + 0x54);
}
int mine(u32 o) {
  return active(o) && W(o + 0x20c) == TABLE + 0x2a48 && W(o + 0x110) == TAG;
}
void retire(u32 o) {
  if (mine(o))
    H(o + 0x74) = 0;
}
u32 effect(u32 parent, u32 model) {
  u32 o = spawn(parent, model, 0x13002a48);
  if (!o)
    return 0;
  W(o + 0x110) = TAG;
  W(o + 0x130) = W(o + 0x134) = 0;
  W(o + 0x9c) = ~0u;
  return o;
}
static void cheeks(int amount) {
  if (A.charge == (u32)amount)
    return;
  A.charge = amount;
  // Expand the lower sides of the face from an immutable copy, never
  // cumulatively.
  for (int i = 0; i < 0x9a0; i += 16) {
    int x = (short)H(ORIGINAL + i), y = (short)H(ORIGINAL + i + 2),
        z = (short)H(ORIGINAL + i + 4);
    if (x >= 30 && x < 210 && y < 158 && z * z > 4900)
      H(VERTICES + i + 4) = z + z * amount / 12;
  }
}
static void release(void) {
  retire(A.tongue);
  A.tongue = 0;
  if (active(A.held) && W(A.held + 0x110) == TAG)
    H(A.held + 0x74) = 0;
  A.held = 0;
  A.extent = 0;
  A.phase = 0;
  A.queued = 0;
}
int wall(float x, float y, float z) {
  struct {
    float x, y, z, offset, radius;
    u32 count, faces[4];
  } query;
  query.x = x;
  query.y = y;
  query.z = z;
  query.offset = 0;
  query.radius = 36;
  query.count = 0;
  return ((int (*)(void *))0x80380e8c)(&query) > 0;
}
// Make two transparent passes with the game's flame texture, one with a
// smaller warm center. Leave the shared level artwork and behaviors alone.
#define FLAME 0x80596000u
static void flameArt(void) {
  u32 src = W(0x8033b40c) | 0x80000000u;
  if (src >= 0x80300000 || W(src + 0x1b328) != 0xfb000000 ||
      W(src + 0x1b36c) != 0x030172e0)
    return;
  for (int i = 0; i < 64; i += 4)
    W(FLAME + 0x200 + i) = W(src + 0x172e0 + i);
  for (int i = 0; i < 64; i += 16) {
    H(FLAME + 0x200 + i) = (short)H(src + 0x172e0 + i) * 3 / 5;
    H(FLAME + 0x202 + i) = (short)H(src + 0x172e2 + i) * 3 / 5 - 3;
  }
  for (int i = 0; i < 144; i += 4) {
    W(FLAME + i) = W(src + 0x1b320 + i);
    W(FLAME + 0x100 + i) = W(FLAME + i);
  }
  W(FLAME + 12) = 0xff5000ff;
  W(FLAME + 0x10c) = 0xffec6aff;
  W(FLAME + 0x14c) = FLAME + 0x200;
  for (int i = 0; i < 8; i++) {
    u32 n = FLAME + 0x300 + 128 * i;
    W(n) = 0x001b0501;
    W(n + 4) = n;
    W(n + 8) = n;
    W(n + 12) = 0;
    W(n + 16) = 0;
    W(n + 20) = n + 32;
    for (int j = 0; j < 2; j++) {
      u32 q = n + 32 + j * 24;
      for (int k = 0; k < 16; k += 4)
        W(q + k) = W(src + 0x1b3b0 + 24 * i + k);
      W(q + 16) = 0x06000000;
      W(q + 20) = FLAME + j * 256;
    }
    W(n + 80) = 0xb8000000;
    W(n + 84) = 0;
  }
}

// Slots 2-4 borrow the main player state during their turn. Keep a snapshot
// instead of reading another player's bank while it may be swapped out.
extern int safeAction(void);
typedef struct {
  u32 valid, mount, passenger, area, obj, age, delay;
  float x, y, z;
  u32 yaw, riderBody, floor;
  float ground;
  u32 eject, oldBody;
} Saddle;
#define S (*(volatile Saddle *)0x80594100u)
#define FREEFALL 0x0100088c
#define JUMP 0x03000880
static int eligible(void) {
  return W(P + 12) && (W(P + 12) & 0x1c0) < 0xc0 &&
         !W(P + 0x7c) && !W(P + 0x84) && H(P + 0xae) >= 0x100;
}
// One saddle, one shared charge. Never carry a running enemy behavior.
#define RIDING __attribute__((section(".mounted"), noinline))
typedef struct {
  u32 hand, owner, punch, waiting, rebound, side, area;
  Shot tossed;
  float vy;
  u32 hit[8];
  u32 punches, impacts, rebounds;
} Combat;
#define C (*(volatile Combat *)0x80594140u)
_Static_assert(sizeof(Saddle) <= 64 && sizeof(Combat) <= 192, "saddle storage");
static RIDING void clearRider(void) {
  if (C.hand && A.filled)
    cheeks(8);
  retire(C.hand);
  C.hand = C.owner = C.punch = C.waiting = C.rebound = 0;
}
static RIDING void handPose(void) {
  if (!mine(C.hand) || !S.passenger || C.owner != S.riderBody)
    return;
  u32 r = S.riderBody;
  int i = (H(r + 28) >> 4) * 4;
  float s = F(0x80386000u + i), c = F(0x80387000u + i);
  position(C.hand, F(r + 32) + 59 * s + 29 * c, F(r + 36) + 77,
           F(r + 40) + 59 * c - 29 * s);
  H(C.hand + 28) = H(r + 28);
  scale(C.hand, 0.54f);
}
static RIDING void receive(void) {
  if (!A.filled || !mine(A.held) || !S.valid || !S.passenger ||
      S.mount != A.owner || S.area != A.area || A.queued)
    return;
  C.hand = A.held;
  A.held = 0;
  C.owner = S.riderBody;
  C.punch = 0;
  handPose();
}
extern int volley(float, float, float, float, float);
static RIDING void flight(void) {
  if (C.owner && (!S.valid || !S.passenger || S.riderBody != C.owner ||
                  S.area != W(P + 0x90) || B(AVATARS + S.mount) != 3))
    clearRider();
  volatile Shot *q = &C.tossed;
  if (!q->obj)
    return;
  u32 b = q->obj;
  if (!mine(b) || C.area != W(P + 0x90) || --q->ticks <= 0)
    goto end;
  if (volley(q->x, q->y, q->z, q->dx, q->dz)) {
    q->dx = -q->dx * 1.2f;
    q->dz = -q->dz * 1.2f;
    C.vy = 9;
    if (q->ticks < 18)
      q->ticks = 18;
  }
  q->x += q->dx;
  q->z += q->dz;
  q->y += C.vy;
  C.vy -= 2.2f;
  if (wall(q->x, q->y, q->z))
    goto end;
  position(b, q->x, q->y, q->z);
  H(b + 26) += 0x1100;
  for (u32 o = POOL; o < END; o += 0x260) {
    if (!target(o) || W(o + 0x134))
      continue;
    float x = F(o + 160) - q->x, z = F(o + 168) - q->z;
    if (x * x + z * z < 115 * 115 && absolute(F(o + 164) + 60 - q->y) < 115) {
      C.impacts++;
      W(o + 0x134) = 0xc001;
      sound(0x502c8080, b);
      goto end;
    }
  }
  return;
end:
  retire(b);
  q->obj = 0;
}
static RIDING void toss(u32 ctrl) {
  volatile Shot *q = &C.tossed;
  retire(q->obj);
  u32 b = q->obj = C.hand;
  C.hand = C.waiting = A.filled = A.queued = 0;
  C.area = S.area;
  cheeks(0);
  q->x = F(b + 32);
  q->y = F(b + 36);
  q->z = F(b + 40);
  q->dx = 52 * F(0x80386000u + (S.yaw >> 4) * 4);
  q->dz = 52 * F(0x80387000u + (S.yaw >> 4) * 4);
  extern void aimShot(int,u32,volatile float*);
  float velocity[3]={q->dx,2,q->dz};
  aimShot(S.passenger-1,ctrl,velocity);
  q->dx=velocity[0];C.vy=velocity[1];q->dz=velocity[2];
  q->ticks = 18;
  scale(b, 0.8f);
  sound(0x306e2080, S.riderBody);
}
// Apply recoil on the mount's own turn. Never write into a swapped player bank.
static RIDING void recoil(void) {
  if (!C.rebound)
    return;
  C.rebound = 0;
  if (!S.valid || !S.passenger || !eligible() || S.area != W(P + 0x90))
    return;
  if (!(W(P + 12) & 0x800)) {
    ((int (*)(u32, u32, u32))0x80252cf4)(P, FREEFALL, 0);
    F(P + 76) = 10;
  }
  u32 i = (H(P + 46) >> 4) * 4;
  C.rebounds++;
  F(P + 84) = -27;
  F(P + 72) = F(P + 88) = -27 * F(0x80386000u + i);
  F(P + 80) = F(P + 92) = -27 * F(0x80387000u + i);
}
static RIDING void strike(int lifted) {
#define LIFT SEAT((lifted==2))
  volatile u32 *hit = lifted ? LIFT.hit : C.hit;
  float sx = F(0x80386000u + (S.yaw >> 4) * 4),
        sz = F(0x80387000u + (S.yaw >> 4) * 4);
  float x = S.x + 36 * sx, y = S.y - 20, z = S.z + 36 * sz;
  if (lifted) {
    x = LIFT.x;
    y = LIFT.y;
    z = LIFT.z;
  }
#undef LIFT
  if (!lifted && C.punch == 10 &&
      (wall(x + 72 * sx, y, z + 72 * sz) ||
       wall(x + 115 * sx, y, z + 115 * sz))) {
    C.rebound = 1;
    sound(0x502c8080, S.riderBody);
  }
  int i = 0;
  for (u32 o = POOL; o < END; o += 0x260, i++) {
    u32 bit = 1u << (i & 31);
    if ((hit[i >> 5] & bit) || !target(o) || W(o + 0x134))
      continue;
    float dx = F(o + 160) - x, dz = F(o + 168) - z, h = F(o + 164) - y;
    if (dx * dx + dz * dz > 176 * 176 || h < -155 || h > 148 ||
        wall(x + dx * 0.5f, y, z + dz * 0.5f))
      continue;
    hit[i >> 5] |= bit;
    C.punches++;
    W(o + 0x134) = 0xc001;
  }
}
static RIDING void riderInput(u32 ctrl, u32 body) {
  if (C.owner != body)
    clearRider();
  C.owner = body;
  if (C.hand && !mine(C.hand)) {
    C.hand = 0;
    cheeks(A.filled ? 8 : 0);
  }
  if (C.punch)
    C.punch--;
  int press = H(ctrl + 18) & 0x4000;
  if (press && A.phase && A.filled)
    C.waiting = 1;
  else if ((press || C.waiting) && mine(C.hand) && A.filled && !A.queued) {
    toss(ctrl);
    C.punch = 11;
    C.side = 0;
    return;
  } else if (press && !C.punch && !A.filled) {
    C.side = C.side == 1 ? 2 : 1;
    C.punch = 12;
    for (int i = 0; i < 8; i++)
      C.hit[i] = 0;
    sound(0x306e2080, body);
  }
  if (!A.filled || (!A.phase && !C.hand))
    C.waiting = 0;
  if (C.punch >= 7 && C.punch <= 10 && C.side)
    strike(0);
}

static void shoot(u32 body, float x, float y, float z, u16 yaw) {
  clearRider();
  for (int i = 0; i < 3; i++) {
    volatile Shot *s = &A.fire[i];
    retire(s->obj);
    u16 a = yaw + (i - 1) * 0x1000;
    s->dx = F(0x80386000u + (a >> 4) * 4);
    s->dz = F(0x80387000u + (a >> 4) * 4);
    s->x = x + s->dx * 86;
    s->z = z + s->dz * 86;
    s->y = y + 97;
    s->ticks = 23;
    s->obj = effect(body, 0x90);
    if (s->obj) {
      H(s->obj + 2) |= 4;
      scale(s->obj, 2);
      position(s->obj, s->x, s->y, s->z);
    }
  }
  sound(0x50558080, body);
  A.shots++;
  A.filled = 0;
  A.queued = 0;
  cheeks(0);
}
static void eat(u32 o) {
  // Remove the gameplay object. Only its harmless shrinking visual follows the
  // tip.
  u32 ghost = effect(A.body, 0);
  if (ghost) {
    W(ghost + 20) = W(o + 20);
    for (int j = 0; j < 24; j += 4)
      W(ghost + 56 + j) = W(o + 56 + j);
    A.held = ghost;
  }
  W(o + 0x130) = 0;
  W(o + 0x9c) = ~0u;
  H(o + 0x74) = 0;
  A.filled = 1;
  A.eaten++;
  sound(0x30703080, A.body);
}
static void lash(float x, float y, float z) {
  int t = A.phase++;
  float len = t < 8 ? t * 56.0f : (16 - t) * 56.0f;
  if (!A.filled && t <= 8 &&
      wall(x + A.dx * (len + 32), y + 105, z + A.dz * (len + 32))) {
    A.phase = 17 - t;
    len -= 56;
  } else if (!A.filled && t <= 8) {
    u32 best = 0;
    float near = 999;
    for (u32 o = POOL; o < END; o += 0x260) {
      if (!target(o))
        continue;
      float rx = F(o + 160) - x, rz = F(o + 168) - z, h = F(o + 164) - y;
      float f = rx * A.dx + rz * A.dz, r = rx * A.dz - rz * A.dx;
      if (f >= -15 && f < len + 108 && f < near &&
          absolute(r) < 94 + 0.14f * f && h > -130 && h < 190) {
        best = o;
        near = f;
      }
    }
    if (best) {
      eat(best);
      A.phase = 16 - t;
      A.reach = len;
    }
  }
  if (A.filled)
    cheeks(A.phase / 2);
  if (t >= 16) {
    int queued = A.queued;
    receive();
    release();
    A.queued = queued;
    cheeks(A.filled && !C.hand ? 8 : 0);
    return;
  }
  A.originX = x;
  A.originY = y;
  A.originZ = z;
  A.extent = t <= 8 && mine(A.tongue) ? len : 0;
  if (mine(A.tongue)) {
    u32 o = A.tongue;
    position(o, x + 32 * A.dx, y + 134, z + 32 * A.dz);
    W(o + 0xd4) = W(o + 0xc8) = A.yaw;
    H(o + 0x1c) = A.yaw;
    F(o + 52) = len / 448.0f;
  }
  if (mine(A.held)) {
    position(A.held, x + (len + 45) * A.dx, y + 92, z + (len + 45) * A.dz);
    scale(A.held, len / (A.reach + 1));
  }
}
void yoshiInput(u32 ctrl, u32 body, int slot) {
  if (vehicle(slot,body)) return;
  if (ON_TOP(slot) || B(AVATARS + slot) != 3 || W(0x80570ffc) != 0x594f5348)
    return;
  if (A.ready != TAG) {
    for (int i = 0; i < 0x9a0; i += 4)
      W(ORIGINAL + i) = W(VERTICES + i);
    flameArt();
    A.ready = TAG;
  }
  if (A.area != W(P + 0x90)) {
    clearRider();
    retire(C.tossed.obj);
    C.tossed.obj=0;
    release();
    A.area = W(P + 0x90);
    A.filled = 0;
    cheeks(0);
    for (int i = 0; i < 3; i++) {
      retire(A.fire[i].obj);
      A.fire[i].obj = 0;
    }
  }
  A.body = body;
  A.owner = slot;
  A.serial++;
  int hit = H(ctrl + 18) & 0x4000;
  // Accept a B tap during the crouch transition as well as at rest.
  if (!(H(ctrl + 16) & 0x2000) || (W(P + 12) != 0x0c008221 &&
                                  W(P + 12) != 0x0c008220))
    A.spinRequest = 0;
  if (W(P + 12) == 0x0c008221 && hit && (H(ctrl + 16) & 0x2000)) {
    A.spinRequest = 1;
    hit = 0;
  }
  // Keep the native B action for carrying, swimming, menus and scripted
  // actions.
  u32 group = W(P + 12) & 0x1c0;
  if (W(P + 0x7c) || group >= 0xc0) {
    if (A.phase)
      release();
    cheeks(A.filled && !C.hand ? 8 : 0);
    return;
  }
  // Let the native crouching action start its breakdance hit window.
  if (W(P + 12) == 0x0c008220 && (H(ctrl + 16) & 0x2000)) {
    if (A.spinRequest)
      H(ctrl + 18) |= 0x4000;
    A.spinRequest = 0;
    hit = 0;
  } else
    H(ctrl + 18) &= ~0x4000;
  u16 yaw = H(P + 0x2e);
  float x = F(P + 0x3c), y = F(P + 0x40), z = F(P + 0x44);
  if (hit && A.phase && A.filled)
    A.queued = 1;
  if (!A.phase && (hit || A.queued)) {
    if (A.filled)
      shoot(body, x, y, z, yaw);
    else {
      A.yaw = yaw;
      A.dx = F(0x80386000u + (yaw >> 4) * 4);
      A.dz = F(0x80387000u + (yaw >> 4) * 4);
      A.tongue = effect(body, 0);
      if (A.tongue) {
        W(A.tongue + 20) = GEOMETRY;
        scale(A.tongue, 1);
      }
      sound(0x306e2080, body);
      A.caught = 0;
      A.phase = 1;
    }
  }
  if (A.phase)
    lash(x, y, z);
}
extern void tickHoops(void);
extern int melt(float,float,float);
void tickShots(void) {
  extern void courtyard(void);courtyard();
  tickHoops();
  if (A.ready != TAG)
    return;
  flight();
  if (!A.serial && A.phase) {
    release();
    cheeks(A.filled && !C.hand ? 8 : 0);
  }
  A.serial = 0;
  for (int i = 0; i < 3; i++) {
    volatile Shot *s = &A.fire[i];
    u32 b = s->obj;
    if (!mine(b))
      continue;
    if (--s->ticks <= 0) {
      retire(b);
      s->obj = 0;
      continue;
    }
    if (volley(s->x, s->y, s->z, s->dx, s->dz)) {
      s->dx = -s->dx * 1.24f;
      s->dz = -s->dz * 1.24f;
      s->ticks = 23;
    }
    s->x += s->dx * 57;
    s->z += s->dz * 57;
    if (wall(s->x, s->y, s->z)) {
      retire(b);
      s->obj = 0;
      continue;
    }
    position(b, s->x, s->y, s->z);
    if(melt(s->x,s->y,s->z)){retire(b);s->obj=0;continue;}
    W(b + 0xf0) = (s->ticks + i * 2) & 7;
    if (W(FLAME + 0x300) == 0x001b0501)
      W(b + 20) = FLAME + 0x300 + 128 * W(b + 0xf0);
    scale(b, s->ticks < 5 ? s->ticks * 0.67f : 3.35f);
    for (u32 o = POOL; o < END; o += 0x260) {
      if (!target(o))
        continue;
      float dx = F(o + 160) - s->x, dz = F(o + 168) - s->z;
      if (dx * dx + dz * dz > 126 * 126 || absolute(F(o + 164) - s->y) > 178)
        continue;
      u32 coin = spawn(W(P + 0x88), 0x74, 0x1300091c);
      if (coin)
        position(coin, F(o + 160), F(o + 164) + 35, F(o + 168));
      W(o + 0x130) = 0;
      W(o + 0x9c) = ~0u;
      H(o + 0x74) = 0;
      A.hits++;
      sound(0x502c8080, b);
    }
  }
}

static void seat(u32 body) {
  position(body, S.x, S.y, S.z);
  H(body + 0x1a) = H(body + 0x1e) = 0;
  H(body + 0x1c) = S.yaw;
  W(body + 0xd4) = W(body + 0xc8) = S.yaw;
}
// Boarding requires clearance. Once mounted, the carrier owns movement
// even while either player's native action briefly changes on impact.
static RIDING int keepRide(int slot){
  u32 act=W(P+12);
  return act && H(P+174)>=0x100 && !W(P+132) &&
    ((act&0x1c0)!=0x100 || carryScene(slot,act));
}
static void snapshot(u32 body, int slot) {
  int tailSpin = W(P + 12) == 0x00800380 && W(P + 28) == 9;
  int scene = S.valid && S.passenger && S.mount==slot && keepRide(slot);
  if ((!scene && !eligible() && !tailSpin) || W(0x80570ffc) != 0x594f5348 ||
      (!scene && F(P + 0x6c) - F(P + 0x40) < 275)) {
    S.valid = 0;
    return;
  }
  if (!scene && (!S.valid || S.obj != body || S.area != W(P + 0x90) || S.mount != slot)) {
    S.eject = S.passenger = 0;
    S.delay = 0;
  }
  S.valid = 1;
  S.age = 0;
  S.mount = slot;
  S.obj = body;
  S.area = W(P + 0x90);
  S.yaw = H(P + 0x2e);
  S.x = F(P + 60) - 36 * F(0x80386000u + (S.yaw >> 4) * 4);
  u32 action = W(P + 12) & 0x1ff;
  S.y = F(P + 64) + (((action >= 0x20 && action <= 0x24) || action == 0x48 ||
                       action == 0x59 || action == 0x180) ? 76 : 115);
  S.z = F(P + 68) - 36 * F(0x80387000u + (S.yaw >> 4) * 4);
  S.floor = W(P + 0x68);
  S.ground = F(P + 0x70);
  if (S.delay)
    S.delay--;
}
// Either player may run last. Apply the same Z-X-Y transform as the renderer
// after both the native body sync and Yoshi's flip, spin or landing pose.
// Keep a stable upright physics anchor for the camera and jump-off controls.
static RIDING void shoulderSync(int slot);
void alignSeat(int slot) {
  shoulderSync(slot);
  if (!S.valid || !S.passenger ||
      (slot != S.mount && slot + 1 != S.passenger))
    return;
  u32 mount = S.obj, rider = S.riderBody;
  if (W(mount + 20) != 0x80570000u || rider == mount)
    return;
  u32 pitch = (H(mount + 26) >> 4) * 4;
  u32 yaw = (H(mount + 28) >> 4) * 4;
  u32 roll = (H(mount + 30) >> 4) * 4;
  float up = 115 * F(mount + 48), back = -36 * F(mount + 52);
  float side = -up * F(0x80386000u + roll);
  float height = up * F(0x80387000u + roll);
  float sx = F(0x80386000u + pitch), cx = F(0x80387000u + pitch);
  float sy = F(0x80386000u + yaw), cy = F(0x80387000u + yaw);
  float forward = height * sx + back * cx;
  F(rider + 32) = F(mount + 32) + side * cy + forward * sy;
  F(rider + 36) = F(mount + 36) + height * cx - back * sx;
  F(rider + 40) = F(mount + 40) - side * sy + forward * cy;
  H(rider + 26) = H(mount + 26);
  H(rider + 28) = H(mount + 28);
  H(rider + 30) = H(mount + 30);
  handPose();
}
extern void resetHoops(void);
void resetPickup(void) {
  resetHoops();
  clearRider();
  retire(C.tossed.obj);
  C.tossed.obj=0;
  A.caught = 1;
  S.eject = 0;
}
// Check each teammate in their own simulation turn. Retract immediately
// on contact so one swing cannot capture a second passenger or an enemy.
static int pickup(void) {
  if (A.ready != TAG || !A.phase || A.extent <= 0 || A.filled || A.caught ||
      A.area != S.area || A.owner != S.mount ||
      W(P + 12) == 0x008008a9 || H(P + 0x26))
    return 0;
  float x = F(P + 60) - A.originX, z = F(P + 68) - A.originZ;
  float f = x * A.dx + z * A.dz;
  if (f < 20 || f > A.extent + 68 || absolute(x * A.dz - z * A.dx) > 68 ||
      absolute(F(P + 64) - A.originY) > 110)
    return 0;
  A.caught = 1;
  A.phase = 18 - A.phase;

  return 1;
}
// Switch before the first descending air step. The native twirl handles
// stick input, wall contacts, spin sounds, landing and returning to idle.
static void luigiTwirl(int slot) {
  if ((B(AVATARS + slot) != 1 && B(AVATARS + slot) != 5 &&
       B(AVATARS + slot) != 10) ||
      W(P + 12) != 0x01000883 || F(P + 0x4c) > 0)
    return;
  // Start directly in the looping pose, at full spin speed.
  ((int (*)(u32, u32, u32))0x80252cf4)(P, 0x108008a4, 1);
  H(P + 0x3a) = 0;
  H(P + 0x34) = 0x2000;
  F(P + 0x4c) = -1;
}

extern void playHoop(int, u32, int, int);
extern void moves(int slot, u32 ctrl);
#include "shoulders.inc"
// The engine creates new bodies on the first frame after a warp, sometimes
// after poll has already run. Bind the current bank before validating its seat.
static __attribute__((noinline)) void resumeSeat(int slot,u32 body){
  if(H(P+174)<0x100 || !W(P+144))return;
  u32 act=W(P+12);
  int exit=act==0x1322;
  for(int n=0;n<3;n++){
    int saddle=n==2;
    if(saddle && !S.valid)continue;
    unsigned passenger=saddle?S.passenger:SEAT(n).passenger;
    unsigned driver=saddle?S.mount:SEAT(n).carrier;
    if(!passenger||driver>=4||(driver!=slot && passenger!=slot+1))continue;
    if(!exit && !SEAT_GRACE(driver))continue;
    if(exit)SEAT_GRACE(driver)=4;
    int riding=slot+1==passenger;
    // During a room swap the passenger can be the first body at the new spawn.
    // Seed its seat there before the native partner copies our position.
    if(riding && exit){
      if(saddle){S.x=F(P+60);S.y=F(P+64);S.z=F(P+68);S.floor=W(P+104);S.ground=F(P+112);}
      else{SEAT(n).x=F(P+60);SEAT(n).y=F(P+64);SEAT(n).z=F(P+68);SEAT(n).floor=W(P+104);SEAT(n).ground=F(P+112);}
    }
    if(riding && (exit||act==0x0c400201||act==0x04000471)){
      W(P+12)=FREEFALL; W(P+24)=W(P+28)=0;
    }
    if(saddle){
      S.area=W(P+144); S.age=0;
      if(riding)S.riderBody=body;
      else S.obj=body;
    }else{
      SEAT(n).area=W(P+144); SEAT(n).tick=W(0x8032d5d4);
      if(riding)SEAT(n).body=body;
      else SEAT(n).obj=body;
    }
  }
}
RIDING int rideAction(u32 ctrl, u32 body, int slot) {
  resumeSeat(slot,body);
  if(W(0x8071f550u+4*slot)==body && body)return 0;
  int lifted = shoulderTurn(slot, ctrl, body);
  if (lifted)
    return lifted == 1 ? 0 : safeAction();
  if (!S.valid || S.passenger != slot + 1) {
    playHoop(slot, ctrl, 0, 0);
    moves(slot, ctrl);
  }
  luigiTwirl(slot);
  if (B(AVATARS + slot) == 3) {
    recoil();
    int result = safeAction();
    snapshot(body, slot);
    return result;
  }

  if (!S.valid || (CARRYING(slot)))
    return safeAction();
  if (++S.age > 6 || B(AVATARS + S.mount) != 3 || S.area != W(P + 0x90)) {
    S.valid = 0;
    return safeAction();
  }
  int aboard = S.passenger == slot + 1;
  if (aboard ? (S.riderBody!=body || !keepRide(slot) || W(P+124)) : !eligible()) {
    if (aboard)
      S.passenger = 0;
    return safeAction();
  }
  float dx = F(P + 60) - S.x, dy = F(P + 64) - S.y, dz = F(P + 68) - S.z;
  if (!aboard) {
    u32 act = W(P + 12) & 0x1ff;
    if (S.passenger || (!pickup() && (S.delay || !((act >= 0x80 && act <= 0x88) || act == 0x8c) ||
        F(P + 76) >= 0 || dy < -52 || dy > 82 || dx * dx + dz * dz > 124 * 124)))
      return safeAction();
    S.passenger = slot + 1;
    S.riderBody = body;

  }
  W(P + 12) = FREEFALL;
  W(P + 0x18) = W(P + 0x1c) = 0;
  H(P + 0x2c) = H(P + 0x30) = 0;
  H(P + 0x2e) = S.yaw;
  F(P + 60) = S.x;
  F(P + 64) = S.y;
  F(P + 68) = S.z;
  W(P + 0x68) = S.floor;
  F(P + 0x70) = S.ground;
  for (int i = 0x48; i < 0x60; i += 4)
    W(P + i) = 0;
  W(body + 0x134) = 0;
  if (aboard && !SEAT_GRACE(S.mount) && (H(ctrl + 18) & 0x8000)) {
    S.passenger = 0;
    clearRider();
    S.delay = 24;
    W(P + 12) = JUMP;
    F(P + 76) = 48;
    F(P + 84) = 16;
    return safeAction();
  }
  playHoop(slot, ctrl, 1, A.filled || C.hand || C.waiting);
  riderInput(ctrl,body);
  W(body + 0x9c) = 2; // Renew only while seated to avoid a native stomp.
  seat(body);
  u32 camera = W(P + 0x94);
  if (camera) {
    W(camera) = FREEFALL;
    for (int i = 0; i < 12; i += 4)
      W(camera + 4 + i) = W(P + 60 + i);
    H(camera + 0x12) = S.yaw;
  }
  ((int (*)(u32, int))0x802509b8)(P, 0x8e); // seated slide pose
  return 0;
}

// Sweep the tail behind the rendered pose during the six native trip frames.
// Give nearby enemies the same hit status as a standard crouch kick.
static void tailSweep(u16 yaw, int tick) {
  if (!tick)
    for (int i = 0; i < 8; i++)
      A.swept[i] = 0;
  if (!(W(P + 4) & 0x400000))
    return;
  float sx = F(0x80386000u + (yaw >> 4) * 4);
  float sz = F(0x80387000u + (yaw >> 4) * 4);
  int i = 0;
  for (u32 o = POOL; o < END; o += 0x260, i++) {
    u32 bit = 1u << (i & 31);
    if ((A.swept[i >> 5] & bit) || !target(o) || W(o + 0x134))
      continue;
    float x = F(o + 160) - F(P + 60), z = F(o + 168) - F(P + 68);
    float r2 = x * x + z * z, dot = -sx * x - sz * z;
    if (r2 > 180 * 180 || dot < 0 || dot * dot < 0.45f * r2 ||
        absolute(F(o + 164) - F(P + 64)) > 96 ||
        wall(F(P + 60) + x * 0.5f, F(P + 64) + 60, F(P + 68) + z * 0.5f))
      continue;
    A.swept[i >> 5] |= bit;
    W(o + 0x134) = 0xc002;
  }
}

// Advance the hidden animation that drives action changes. The renderer
// advances only the replacement model; use the engine on the saved copy.
void yoshiPose(u32 obj, u32 info) {
  u32 native = info + 8;
  if (W(native + 4))
    H(native + 8) = ((int (*)(u32, u32))0x8037c844)(native, native + 12);
  u32 act = W(P + 12) & 0x1ff;
  u16 yaw = H(P + 0x2e);
  if (H(info + 52) != act) {
    H(info + 52) = act;
    H(info + 54) = 0;
  }
  int tick = H(info + 54);
  if (tick < 1024)
    H(info + 54)++;
  // Native turn and side-flip animations have a built-in half-turn.
  // Yoshi's model faces forward, so use the real heading directly.
  if (act == 1 || act == 0x40 || (act >= 0x43 && act <= 0x45) || act == 0x87 || act == 0x73 ||
      act == 0x33 || act == 0x3d || (act >= 0x52 && act <= 0x5a))
    H(obj + 0x1c) = yaw;
  if (act == 0x83 || act == 0x87 || act == 0xa6 || act == 0xad) {
    // Rotate around the torso instead of the soles of the boots.
    int n = act == 0xa6 || act == 0xad ? 13 : 24;
    u16 angle = tick < n ? (tick * 65536 / n) : 0;
    if (act == 0xa6) angle = -angle;
    float offset = 78 * F(0x80386000u + (angle >> 4) * 4);
    F(obj + 36) += 78 * (1 - F(0x80387000u + (angle >> 4) * 4));
    u16 heading = act == 0x87 ? yaw + 0x4000 : yaw;
    F(obj + 32) += offset * F(0x80386000u + (heading >> 4) * 4);
    F(obj + 40) += offset * F(0x80387000u + (heading >> 4) * 4);
    H(obj + 0x1a) = act == 0x87 ? 0 : -angle;
    H(obj + 0x1e) = act == 0x87 ? angle : 0;
    H(obj + 0x1c) = yaw;
  }
  int spin = act == 0x180 && W(P + 0x1c) == 9;
  if (spin || (act >= 0x20 && act <= 0x24) || act == 0x48 || act == 0x59) {
    float depth = 1;
    if (act == 0x21 && tick < 5) depth = (tick + 1) * 0.2f;
    if (act == 0x22) depth = tick < 5 ? (5 - tick) * 0.2f : 0;
    float wave = act == 0x48 ? F(0x80386000u + (tick % 12) * 1364) : 0;
    F(obj + 48) *= 1 - 0.38f * depth + wave * 0.06f;
    F(obj + 44) *= 1 + 0.12f * depth;
    F(obj + 52) *= 1 + 0.08f * depth;
    H(obj + 0x1a) = 1700 * depth;
    H(obj + 0x1e) = wave * 1150;
    H(obj + 0x1c) = yaw;
    if (spin) {
      if (tick >= 2 && tick < 8)
        H(obj + 0x1c) = yaw + (tick - 2) * 65536 / 6;
      tailSweep(H(obj + 0x1c), tick);
    }
  }
}

// 1..12 for jabs, 13..24 for the other arm, 25 for holding an enemy.
RIDING int riderPose(u32 body) {
  for(int n=0;n<2;n++)
  if (SEAT(n).passenger && SEAT(n).seated && SEAT(n).body == body)
    return SEAT(n).punch ? SEAT(n).punch + (SEAT(n).side ? 0 : 12) : 0;
  if (!S.valid || !S.passenger || C.owner != body || S.riderBody != body)
    return 0;
  if (mine(C.hand))
    return 25;
  return C.punch ? C.punch + (C.side == 2 ? 12 : 0) : 0;
}
