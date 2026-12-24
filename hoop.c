// Dedicated expansion bank, loaded with zeroed player and shot state.
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
#define W(x) (*(volatile u32 *)(x))
#define H(x) (*(volatile u16 *)(x))
#define B(x) (*(volatile u8 *)(x))
#define F(x) (*(volatile float *)(x))
#include "shoulders.h"
#include "water.h"
#include "vehicle.h"
#define P 0x8033b170u
#define AV 0x80580004u
#define POOL 0x8033d488u
#define END (POOL + 240 * 0x260)
#define ACT W(P + 12)
#define GP 0x008008a9
#define LAND 0x0080023c
#define BODY W(P + 136)
#define AREA W(P + 144)
#define BALL 7
#define ART 0x805e5000u
#define STORE 0x805e5200u
#define TAG 0x484f4f50u
extern void position(u32, float, float, float), scale(u32, float),
    sound(u32, u32), retire(u32);
extern int target(u32), mine(u32);
extern u32 effect(u32, u32);
typedef struct {
  u32 body, area, id, held, cool, last, ready, pose, carrying, mounted, push, lock;
  float x, y, z;
} Player;
typedef struct {
  u32 obj, area, life, id, owner, flare;
  float x, y, z, dx, dy, dz;
} Orb;
typedef struct {
  u32 launches, slams, bounces, walls, hits, pushes, flash, source;
  Player p[4];
  Orb shots[12]; // three ordinary balls, six slam balls, three mounted spells
  u32 touched[12];
  float root[4][3], release[3];
  u32 owner, sampled;
  Orb extra[12];
  u32 marked[12], punches[4];
} World;
_Static_assert(sizeof(World) <= 0x800, "court state");
#define G (*(volatile World *)0x805e4000u)
// Two additional in-flight projectiles for each controller.
#define FAST ((volatile Orb*)0x805e4b00u)
#define ORB(j) ((j)>=24 ? &FAST[(j)-24] : (j) < 12 ? &G.shots[j] : &G.extra[(j) - 12])
#define MARK(j) (*((j)>=24 ? (volatile u32*)(0x805e4c80u+4*((j)-24)) : (j) < 12 ? &G.touched[j] : &G.marked[(j) - 12]))
#define DISC 10
#define FLOWER 12
static float sn(u16 a) { return F(0x80386000u + (a >> 4) * 4); }
static float cs(u16 a) { return F(0x80387000u + (a >> 4) * 4); }
static int ours(u32 o) { return mine(o) && W(o + 0x114) == TAG; }
static void drop(u32 o) {
  if (ours(o))
    retire(o);
}
static u32 create(int id) {
  u32 obj = effect(BODY, 0x7a);
  if (obj) {
    W(obj + 0x114) = TAG;
    W(obj + 20) = id >= 13 ? 0x8063d000 : id == DISC                      ? 0x80610e00
                  : id == FLOWER                  ? 0x80610e20
                  : id >= 8 || id == 3 || id == 6 ? ART
                                                  : ART + 32 * id;
    H(obj + 2) &= ~4;
    scale(obj, 1);
  }
  return obj;
}
// Flash one outfit at a time even when both seats are occupied.
static void flash(int color) {
  if (G.flash == (u32)color)
    return;
  if (G.flash) {
    u32 id = G.flash - 1;
    if (id == 0) {
      if (G.source == (W(0x8033b410) | 0x80000000u) + 0x8090)
        for (int k = 0; k < 2048; k += 4)
          W(G.source + k) = W(STORE + k);
    } else if (id <= 2) {
      for (int k = 0; k < 48; k += 4)
        W(G.source + k) = W(STORE + k);
    } else {
      u32 list = 0x805a4a00 + (id - 4) * 256;
      for (int i = 0; i < 63 && W(list + 4 * i); i++)
        for (int k = 0; k < 32; k += 4)
          W(W(list + 4 * i) + k) = W(STORE + i * 32 + k);
    }
    G.flash = 0;
  }
  if (!color)
    return;
  int id = color - 1;
  if (id == 0) {
    u32 src = W(0x8033b410) | 0x80000000u;
    if (src < 0x80010000 || src >= 0x80400000)
      return;
    G.source = src += 0x8090;
    for (int k = 0; k < 2048; k += 2) {
      u16 c = H(STORE + k) = H(src + k);
      int r = c >> 11, g = c >> 6 & 31, b = c >> 1 & 31;
      if (r > g + 2 || b > g + 2)
        H(src + k) = (g << 11) | ((r > b ? r : b) << 6) | (g << 1) | (c & 1);
    }
  } else if (id < 3) {
    u32 src = G.source = id == 1 ? 0x807ec000 : 0x807d0000;
    for (int k = 0; k < 48; k += 4)
      W(STORE + k) = W(src + k);
    for (int k = 0; k < 16; k += 4) {
      W(src + k) = W(STORE + 24 + k);
      W(src + 24 + k) = k < 8 ? 0x7f7f7f00 : 0xffffff00;
    }
  } else {
    u32 list = 0x805a4a00 + (id - 4) * 256;
    for (int i = 0; i < 63 && W(list + 4 * i); i++) {
      u32 src = W(list + i * 4);
      for (int k = 0; k < 32; k += 2) {
        u16 c = H(STORE + i * 32 + k) = H(src + k);
        int r = c >> 11, g = c >> 6 & 31, b = c >> 1 & 31;
        if ((id == 4 && r > 15 && g > 12 && b < g / 2) ||
            (id == 5 && b > g + 5 && b > r && r > 4)) {
          int l = id == 4 ? r : b;
          H(src + k) = l * 0x842 + 1;
        } else if (r < 10 && g < 10 && b > g + 2)
          H(src + k) = id == 4 ? 0xfe01 : 0x981f;
      }
    }
  }
  G.flash = color;
}
extern void armyReset(void),armyTick(void),armyInput(int,u32,int,int,int);
void resetHoops(void) {
  extern void itemReset(void);itemReset();
  armyReset();
  extern void winterReset(void);winterReset();
  flash(0);
  for (int i = 0; i < 32; i++)
    drop(ORB(i)->obj);
  for (u32 i = 0x805e4000; i < 0x805e5000; i += 4)
    W(i) = 0;
}
static int launch(int slot, int id, u16 yaw, int slam) {
  int lo = slam ? 3 : id == BALL ? 0 : 9, hi = lo + (slam ? 6 : 3);
  if (id == DISC || id == FLOWER) {
    lo = slam ? 18 : id == DISC ? 12 : 15;
    hi = lo + (slam ? 6 : 3);
  }
  int fast=slam==2;
  if(fast){
    slam=0; lo=24+slot*2; hi=lo+2;
    // Replace the older shot on a rapid third press.
    if(ours(ORB(lo)->obj)&&ours(ORB(lo+1)->obj)){
      int old=ORB(lo)->life<=ORB(lo+1)->life?lo:lo+1;
      drop(ORB(old)->obj); ORB(old)->obj=0;
    }
  }
  for (int j = lo; j < hi; j++) {
    volatile Orb *q = ORB(j);
    if (ours(q->obj))
      continue;
    u32 o = create(id);
    if (!o)
      return 0;
    MARK(j) = 0;
    q->obj = o;
    q->area = AREA;
    q->id = id;
    q->owner = slot;
    q->flare = 0;
    q->life = slam ? 52 : 108;
    float s = sn(yaw), c = cs(yaw);
    q->x = F(P + 60) + 42 * s;
    q->z = F(P + 68) + 42 * c;
    q->y = F(P + 64) + (slam ? 35 : 91);
    if (!slam && id == BALL && G.p[slot].carrying && G.owner == BODY &&
        W(0x8032d5d4) - G.sampled <= 2) {
      q->x = G.release[0];
      q->y = G.release[1];
      q->z = G.release[2];
    }
    q->dx = s * (slam ? 28 : 39);
    q->dz = c * (slam ? 28 : 39);
    q->dy = slam ? 23 : 5;
    if (id == DISC || id == FLOWER) {
      q->life = slam ? 23 : 48;
      q->y = F(P + 64) + (slam ? 35 : id == DISC ? 94 : 65);
      q->dy = slam ? 14 : 0;
    }
    if (id >= 13) {
      q->life = 30;
      q->y = F(P+64)+55;
      q->dx = 58*s;
      q->dz = 58*c;
      q->dy = sn(H(P+44))*42;
    }
    if(fast){
      if(id==4){
        u32 seed=W(0x805e4ca0u)*1664525u+1013904223u+W(0x8032d5d4u);
        W(0x805e4ca0u)=seed;
        int last=B(0x805e4ca4u);
        int food=(seed>>30);
        if(food+1==last)food=(food+1+((seed>>19)%3))&3;
        B(0x805e4ca4u)=food+1;
        W(o+20)=0x80764040u+32*food;
      }
      q->life=30;
      q->dx=96*s; q->dz=96*c;
      q->dy=F(P+76)*.55f;
      q->y=F(P+64)+98;
    }
    extern void aimShot(int,u32,volatile float*);
    if(!slam&&(G.p[slot].mounted==1||G.p[slot].mounted==2))aimShot(slot,W(P+156),&q->dx);
    position(o, q->x, q->y, q->z);
    H(o + 28) = yaw;
    G.launches++;
    return 1;
  }
  return 0;
}
static int reflect(volatile Orb *q) {
  struct {
    float x, y, z, offset, radius;
    u32 count, faces[4];
  } w;
  w.x = q->x;
  w.y = q->y;
  w.z = q->z;
  w.offset = 0;
  w.radius = 34;
  w.count = 0;
  if (((int (*)(void *))0x80380e8c)(&w) <= 0 || !(w.count & 0xffff))
    return 0;
  q->x = w.x;
  q->z = w.z;
  u32 f = w.faces[0];
  if (f < 0x80000000u || f >= 0x807fffc0u)
    return 0;
  float nx = F(f + 28), nz = F(f + 36), dot = q->dx * nx + q->dz * nz;
  if (dot >= 0)
    return 0;
  q->dx -= 2 * dot * nx;
  q->dz -= 2 * dot * nz;
  G.walls++;
  return 1;
}
// Resolve knockback from current velocity even after a ricochet.
static u16 direction(volatile Orb *q) {
  float best = -100;
  u16 yaw = 0;
  for (int k = 0; k < 65536; k += 4096) {
    float dot = sn(k) * q->dx + cs(k) * q->dz;
    if (dot > best) {
      best = dot;
      yaw = k;
    }
  }
  return yaw;
}
static int near(float x, float y, float z, float r) {
  return x * x + z * z < r * r && y < 103 && y > -103;
}
#define TENNIS 5
#define R (*(volatile Swing *)0x805e4800u)
typedef struct {
  u32 body, area, slot, timer, tick, yaw, returns, smashes, hit[8];
  float x, y, z;
} Swing;
_Static_assert(sizeof(World) <= 0x800, "swing state must not overlap shots");
extern int wall(float, float, float);
static int arc(float x, float y, float z) {
  float dx = x - R.x, dz = z - R.z, dy = y - R.y;
  float reach = dx * sn(R.yaw) + dz * cs(R.yaw);
  return dy > -120 && dy < 120 && reach >= -30 &&
         dx * dx + dz * dz < 235 * 235 &&
         !wall(R.x + dx * .5f, R.y, R.z + dz * .5f);
}
int racketPose(int i) {
  return R.body == BODY && R.slot == i && R.area == AREA && B(AV + i) == TENNIS
             ? R.timer
             : 0;
}
static void swing(int i, u32 ctrl, int ready) {
  if (R.body != BODY || R.slot != i || R.area != AREA || !ready ||
      W(0x8032d5d4u) - R.tick > 2)
    R.timer = 0;
  R.body = BODY;
  R.slot = i;
  R.area = AREA;
  R.tick = W(0x8032d5d4u);
  R.x = F(P + 60);
  R.y = F(P + 64) + 92;
  R.z = F(P + 68);
  R.yaw = H(P + 46);
  if (R.timer)
    R.timer--;
  if (ready && R.timer <= 3 && (H(ctrl + 18) & 0x4000)) {
    R.timer = 12;
    for (int k = 0; k < 8; k++)
      R.hit[k] = 0;
    sound(0x306e2080, BODY);
  }
  if (R.timer < 5 || R.timer > 11)
    return;
  for (u32 m = POOL; m < END; m += 0x260) {
    if (!target(m) || W(m + 0x134) ||
        !arc(F(m + 160), F(m + 164) + 60, F(m + 168)))
      continue;
    int j = 0;
    while (j < 8 && R.hit[j] && R.hit[j] != m)
      j++;
    if (j == 8 || R.hit[j])
      continue;
    R.hit[j] = m;
    // Keep native damage, death and coin handling. Give the victim an
    // extra shove now, before behaviors can replace the launch velocity.
    float vx = sn(R.yaw), vz = cs(R.yaw);
    for (int k = 0; k < 3; k++) {
      float x = F(m + 160) + vx * 32, z = F(m + 168) + vz * 32;
      if (wall(x, F(m + 164) + 55, z))
        break;
      F(m + 160) = x;
      F(m + 168) = z;
    }
    W(m + 0xc8) = R.yaw;
    F(m + 0xb8) = 62;
    F(m + 0xb0) = 25;
    F(m + 0xac) = vx * 62;
    F(m + 0xb4) = vz * 62;
    W(m + 0x134) = 0xc001;
    R.smashes++;
    sound(0x502c8080, BODY);
  }
}
// Reject outbound shots, including a return still inside the string bed.
int volley(float x, float y, float z, float dx, float dz) {
  if (R.timer < 5 || R.timer > 11 || W(0x8032d5d4u) - R.tick > 1 ||
      R.area != AREA || B(AV + R.slot) != TENNIS || !arc(x, y, z) ||
      dx * sn(R.yaw) + dz * cs(R.yaw) >= 0)
    return 0;
  sound(0x502c8080, R.body);
  R.returns++;
  return 1;
}

extern int melt(float,float,float);
void tickHoops(void) {
  extern void itemTick(void);itemTick();
  armyTick();
  int tint = 0;
  for (int i = 0; i < 4; i++) {
    volatile Player *p = &G.p[i];
    if (!p->ready || p->area != AREA || p->id != B(AV + i)) {
      p->carrying = p->body = p->held = 0;
      continue;
    }
    p->ready = 0;
    if (p->mounted && p->held >= 15 && !(p->held & 4) && p->id < BALL &&
        p->id != 3 && p->id != 6)
      tint = p->id + 1;
  }
  flash(tint);
  int alive = 0;
  for (int j = 0; j < 32; j++) {
    volatile Orb *q = ORB(j);
    u32 o = q->obj;
    if (!o)
      continue;
    if (!ours(o) || q->area != AREA || !--q->life || q->y < -10500) {
      drop(o);
      q->obj = 0;
      continue;
    }
    if (q->flare) {
      scale(o, 0.5f + q->life * .35f);
      H(o + 28) += 0x2000;
      continue;
    }
    if (q->owner != R.slot && volley(q->x, q->y, q->z, q->dx, q->dz)) {
      q->owner = R.slot;
      MARK(j) = 0;
      q->dx = -q->dx * 1.35f;
      q->dz = -q->dz * 1.35f;
      q->dy = 8;
      if (q->life < 36)
        q->life = 36;
    }
    q->x += q->dx;
    q->z += q->dz;
    float previous=q->y;
    q->y += q->dy;
    if (q->id==FLOWER || (q->id < 13 && (j < 12 || (j >= 18 && j < 24))))
      q->dy -= 2.7f;
    reflect(q);
    u32 floor = 0;
    float h = ((float (*)(float, float, float, u32 *))0x80381900)(
        q->x, (previous>q->y?previous:q->y) + 35, q->z, &floor);
    if (floor && q->dy < 0 && q->y < h + 32) {
      q->y = h + 32;
      q->dy = q->id==FLOWER?14:19;
      G.bounces++;
    }
    position(o, q->x, q->y, q->z);
    if (q->id < BALL && melt(q->x, q->y, q->z)) {
      drop(o);
      q->obj = 0;
      continue;
    }
    if (q->id == BALL)
      H(o + 26) += 0x1140;
    else
      H(o + 28) += 0x700;
    if (q->life < 7)
      scale(o, q->life * .15f);
    alive |= 1u << j;
    if (q->id == BALL || !q->id || j >= 12 || q->id >= 13)
      for (int i = 0; i < 4; i++) {
        volatile Player *p = &G.p[i];
        if ((MARK(j) & (1u << i)) || !p->body || p->mounted || i == q->owner ||
            p->lock || p->push || WATER(q->owner).carrier == i+1 || (G.p[q->owner].mounted == 1 && p->id == 3) ||
            (ON_TOP(q->owner) && i == SEATED(q->owner).carrier))
          continue;
        if (near(p->x - q->x, p->y + 72 - q->y, p->z - q->z, 90)) {
          MARK(j) |= 1u << i;
          p->push = direction(q) + 1u;
          G.pushes++;
        }
      }
  }
  if (!alive)
    return;
  // Scan the enemy pool once per frame, even during a slam.
  for (u32 m = POOL; m < END; m += 0x260) {
    if (!target(m) || W(m + 0x134))
      continue;
    for (int j = 0; j < 32; j++) {
      if (!(alive & (1u << j)))
        continue;
      volatile Orb *q = ORB(j);
      if (!near(F(m + 160) - q->x, F(m + 164) + 60 - q->y, F(m + 168) - q->z,
                102))
        continue;
      W(m + 0x134) = 0xc001;
      G.hits++;
      if (q->id != BALL && q->id != 0) {
        sound(0x50558080, q->obj);
        q->flare = 1;
        q->life = 7;
      } else {
        F(m + 0xb8) = 32;
        H(m + 0xca) = direction(q);
        sound(0x502c8080, q->obj);
        drop(q->obj);
        q->obj = 0;
      }
      alive &= ~(1u << j);
      break;
    }
  }
}
int hoopPose(int i) {
  volatile Player *p = &G.p[i];
  if (p->id != BALL || !p->body)
    return 0;
  if (ACT == LAND && p->last == GP)
    W(P + 8) = 1; // Dust only, before particles spawn.
  if (ACT == GP)
    return 16;
  return p->pose;
}
void playHoop(int i, u32 ctrl, int seat, int occupied) {
  volatile Player *p = &G.p[i];
  int id = B(AV + i);
  int wet = WATER(i).wet && WATER(i).body == BODY && (ACT & 0x2000);
  int tap = wet ? WATER(i).tap : H(ctrl+18)&0x4000;
  if (wet && WATER(i).carrier) seat = 3;
  if (p->body != BODY || p->area != AREA || p->id != id || p->mounted != seat) {
    G.punches[i] = 0;
    p->carrying = p->held = p->cool = p->pose = p->push = p->lock = p->last = 0;
  }
  p->mounted = seat;
  p->body = BODY;
  p->area = AREA;
  p->id = id;
  if(id==26)id=FLOWER;
  p->ready = 1;
  p->x = F(P + 60);
  p->y = F(P + 64);
  p->z = F(P + 68);
  int valid =
      ACT && (wet || (ACT & 0x1c0) < 0xc0 || ACT == 0x00800380 || ACT == 0x00800457) &&
      !W(P + 124) && !W(P + 132) && H(P + 174) >= 0x100;
  if (p->lock)
    p->lock--;
  extern int itemProtected(int);
  if(itemProtected(i))p->push=0;
  if (p->push) {
    u16 a = p->push - 1;
    p->push = 0;
    if (wet && !seat) {
      W(0x8064e034u+64*i)=W(0x8032d5d4u);
      W(0x8064e038u+64*i)=a;
      p->lock=16;
    } else if (valid && !seat && ACT != GP && ACT != LAND) {
      ((int (*)(u32, u32, u32))0x80252cf4)(P, 0x0100088c, 0);
      H(P + 46) = a;
      F(P + 84) = 30;
      F(P + 76) = 15;
      F(P + 72) = F(P + 88) = 30 * sn(a);
      F(P + 80) = F(P + 92) = 30 * cs(a);
      p->lock = 20;
    }
  }
  extern int jetTrigger(int);
  int jet=jetTrigger(i);
  extern int webDispatch(int,u32,int,int);
  if(id==15 && webDispatch(i,ctrl,seat,tap))return;
  if(jet>=0){
    p->held=p->cool=0;
    if(jet&&!seat&&!occupied&&launch(i,id,H(P+46),2))sound(0x04378081,BODY);
    return;
  }
  int driving=!seat && vehicle(i,BODY);
  int passenger=seat==2 && ON_TOP(i) && vehicle(SEATED(i).carrier,SEATED(i).obj);
  extern int itemInput(int,u32,int,int);
  if(itemInput(i,ctrl,driving&&id<6&&B(GEAR(i)+28)==BIKE,valid&&!occupied&&!wet))return;
  if(id>=16 && id<20 && !wet){
    if(valid&&!occupied&&ACT!=GP&&ACT!=LAND)armyInput(i,ctrl,id,driving?B(GEAR(i)+28):0,seat);
    return;
  }
  if(!wet && valid && (driving||passenger)){
    p->held=p->cool=0;
    if(tap && launch(i,id,H(P+46),2))sound(0x04378081,BODY);
    if(driving) {
      H(ctrl+18)&=~0x4000;
      // Keep held B intact. The next controller poll uses it for edge detection.
    }
    return;
  }
  if (wet && id >= 13) {
    if (p->cool) p->cool--;
    if (tap && !p->cool && launch(i,id,H(P+46),0)) {
      sound(0x04378081,BODY);
      p->cool=8;
    }
    return;
  }
  if (id == DISC || id == FLOWER) {
    if (p->cool)
      p->cool--;
    if (id == FLOWER && ACT == LAND && p->last == GP && !seat) {
      for (int j = 18; j < 24; j++) {
        drop(ORB(j)->obj);
        ORB(j)->obj = 0;
      }
      for (int k = 0; k < 6; k++)
        launch(i, id, H(P + 46) + k * 10923, 1);
      G.slams++;
      sound(0x502c8080, BODY);
    }
    int punch = ACT == 0x00800380 || ACT == 0x00800457;
    u32 stage = punch ? 1 + (W(P + 28) & 255) : 0;
    int pressed = tap;
    if (id == DISC) {
      if (valid && !occupied && (H(ctrl + 16) & 0x4000)) {
        if (p->held < 12)
          p->held++;
        if (p->held >= 12 && !p->cool && launch(i, id, H(P + 46), 0)) {
          p->cool = 20;
          sound(0x04378081, BODY);
        }
      } else
        p->held = 0;
    } else if (valid && !occupied && !p->cool &&
               ((pressed && (seat || !(ACT & 0x800))) ||
                (stage && stage != G.punches[i]))) {
      if (launch(i, id, H(P + 46), 0))
        p->cool = 5;
    }
    G.punches[i] = stage;
    p->last = ACT;
    return;
  }
  if (id == TENNIS)
    swing(i, ctrl,
          valid && !occupied && ACT != GP && ACT != LAND &&
              (seat || !(ACT & 0x800) || (ACT & 0x1ff) <= 0x8c));
  if ((seat != 2 && (id == 3 || id == 6)) || (!seat && id != BALL))
    return;
  if (p->cool)
    p->cool--;
  if (p->pose)
    p->pose--;
  if (id == BALL && !seat && ACT == LAND && p->last == GP) {
    for (int k = 3; k < 9; k++) {
      drop(G.shots[k].obj);
      G.shots[k].obj = 0;
    }
    for (int k = 0; k < 6; k++)
      launch(i, id, H(P + 46) + k * 10923, 1);
    G.slams++;
    sound(0x502c8080, BODY);
    p->cool = 16;
    p->pose = 8;
  }
  p->last = ACT;
  if (!valid || occupied || ACT == GP || ACT == LAND) {
    p->held = 0;
  } else if (H(ctrl + 16) & 0x4000) {
    if (p->held || tap)
      p->held = (p->held == 63 ? 32 : p->held + 1);
  } else {
    if (p->held >= (id == BALL ? 1 : 15) && !p->cool &&
        launch(i, id, H(P + 46), 0)) {
      if (seat == 2) {
        SEATED(i).side = 1;
        SEATED(i).punch = 12;
        for (int k = 0; k < 8; k++)
          SEATED(i).hit[k] = ~0u; // Follow through without a second melee hit.
      }
      p->cool = id == BALL ? 18 : 12;
      if (id == BALL)
        p->pose = 10;
      sound(id == BALL ? 0x306e2080 : 0x50558080, BODY);
    }
    p->held = 0;
  }
  if (id != BALL)
    return;
  p->carrying = !occupied && !p->cool && !W(P + 124) && !W(P + 132) &&
                !(seat == 1 && !p->held && W(0x80594148));
  if (p->carrying && (ACT == GP || p->held > 10))
    p->pose = 14;
}

// The roster allows one basketball player. Sample the model root inside
// its quarter-scale node, then draw the ball inside the right wrist branch.
u32 palmRoot(int context, u32 node, float m[4][4]) {
  if (context == 1) {
    for (int i = 0; i < 4; i++)
      for (int j = 0; j < 3; j++)
        G.root[i][j] = m[i][j];
  }
  return 0;
}

u32 palmBall(int context, u32 node, float m[4][4]) {
  if (context != 1)
    return 0;
  for (int i = 0; i < 4; i++) {
    volatile Player *p = &G.p[i];
    if (p->id != BALL || !p->carrying || B(AV + i) != BALL || !p->body)
      continue;
    // Project the camera-space displacement onto the player's local axes.
    // The camera cancels out, so the shot can start at the last drawn grip.
    float local[3];
    for (int k = 0; k < 3; k++) {
      local[k] = 0;
      for (int j = 0; j < 3; j++)
        local[k] += (m[3][j] - G.root[3][j]) * G.root[k][j] * 4;
    }
    u32 o = p->body;
    u16 yaw = H(o + 28);
    G.release[0] = F(o + 32) + local[0] * cs(yaw) + local[2] * sn(yaw);
    G.release[1] = F(o + 36) + local[1];
    G.release[2] = F(o + 40) + local[2] * cs(yaw) - local[0] * sn(yaw);
    G.owner = o;
    G.sampled = W(0x8032d5d4);
    H(node + 2) = (H(node + 2) & 255) | 0x100;
    return W(ART + 32 * BALL + 20);
  }
  return 0;
}

// G.p contains the most recent world positions for all four controllers.
int nearbyRider(int slot) {
  float best = 185 * 185;
  int found = -1;
  for (int j = 0; j < 4; j++) {
    volatile Player *p = &G.p[j];
    if (j == slot || ON_TOP(j) || CARRYING(j) || WATER(j).wet || p->id >= 27 || !p->body || p->area != AREA || p->mounted ||
        p->id != B(AV + j) || (j && !B(0x80580000 + j)) ||
        (W(0x80594100) && W(0x80594108) && W(0x80594104) == j))
      continue;
    float dx = p->x - F(P + 60), dz = p->z - F(P + 68), dy = p->y - F(P + 64);
    float d = dx * dx + dz * dz;
    if (d < best && dy > -85 && dy < 105 &&
        !wall(F(P + 60) + dx * .5f, F(P + 64) + 65, F(P + 68) + dz * .5f)) {
      best = d;
      found = j;
    }
  }
  return found;
}
