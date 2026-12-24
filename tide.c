// Per-player cap rendering and held-object fallback. No asset mutation.
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
#define W(x) (*(volatile u32 *)(x))
#define H(x) (*(volatile u16 *)(x))
#define B(x) (*(volatile u8 *)(x))
#define F(x) (*(volatile float *)(x))
#define P 0x8033b170u
#define AV 0x80580004u
#define FRAME W(0x8032d5d4u)
#define OBJECT W(0x8032df00u)
#define ACT W(P + 12)
#define SWIMMER 13
#define ART 0x80650000u
#define ARENA 0x80660000u
#define MAX 0x10000u
extern int winterInput(int,u32,int),jetStep(int,u32);
extern void winterPose(int,u32),winterDraw(int,u32);
typedef struct {
  u32 body, flags, held, tick, id, dive, last, timer, draw, grip, bytes, missed;
  u32 shield, pushed, wave, sink;
} View;
_Static_assert(sizeof(View) == 64, "player view stride");
#define V(i) (*(volatile View *)(0x8064e000u + 64 * (i)))
#define SLOT W(0x8064e110u)
#define CURRENT W(0x8064e114u)
#define CURSOR W(0x8064e118u)
#define END W(0x8064e11cu)
#define MAGIC W(0x8064e120u)
#define READY 0x52454546
static float sn(u16 a) { return F(0x80386000u + (a >> 4) * 4); }
static float cs(u16 a) { return sn(a + 0x4000); }
static int swim(void) {
  unsigned n = ACT & 511;
  return (ACT & 0x2000) &&
         (n == 0xc0 || n == 0xc2 || n == 0xd0 || n == 0xd1 || n == 0xd2) &&
         !(W(P + 4) & 4) && !W(P + 124) && !W(P + 132);
}
#include "water.h"
#include "shoulders.h"
#include "field.inc"
#include "tremor.inc"
#include "fin.inc"
#include "water.inc"
#include "breach.inc"
void prepare(int i, u32 ctrl) {
  if(B(0x805a45ff)&&W(0x80570ffc)==0x594f5348)H(ctrl+18)&=~0x400;
  if (MAGIC != READY) {
    for (u32 p = 0x8064e000; p < 0x8064e700; p += 4)
      W(p) = 0;
    MAGIC = READY;
  }
  SLOT = i;
  extern void webSlow(int,u32);webSlow(i,ctrl);
  volatile View *v = &V(i);
  int id = B(AV + i);
  if (v->body != W(P + 136) || v->id != id || FRAME - v->tick > 2) {
    ARC(i).age=ARC(i).blend=0;
    v->shield = v->sink = v->pushed = v->wave = 0;
    v->dive = v->timer = v->last = 0;
  }
  v->body = W(P + 136);
  v->id = id;
  v->tick = FRAME;
  unsigned act = ACT & 511;
  if ((id == 11 || id == SWIMMER) && (act == 0x20 || act == 0x21) && (H(ctrl + 16) & 0x2000) &&
      (H(ctrl + 18) & 0x8000) && !W(P + 124) && !W(P + 132)) {
    ((int (*)(u32, u32, u32))0x80252cf4)(P, 0x01000883, 0);
    H(ctrl + 18) &= ~0x8000;
  }
  if(winterInput(i,ctrl,swim())){releaseWater(i);WATER(i).wet=0;return;}
  if (id==SWIMMER && crossing(i,v,ctrl)) {
    v->shield = WATER(i).wet = 0;
    return;
  }
  waterInput(i,ctrl,v);
  field(i, ctrl, v);
  shockTurn(i);
  if (id == SWIMMER)
    attackReef(i, v);
  if (id != SWIMMER || !swim()) {
    ARC(i).blend=0;
    v->sink = v->dive = 0;
    return;
  }
  if (H(ctrl + 18) & 0x2000 && F(P + 64) >= (short)H(P + 118) - 110) {
    v->sink = 1;
    H(ctrl + 18) &= ~0x2000;
  }
  if (!(H(ctrl + 16) & 0x8000)) {
    ARC(i).blend=0;
    v->dive = 0;
    return;
  }
  v->sink = 0;
  if (v->dive < 64)
    v->dive++;
  launchArc(i,ctrl,v);
}
// Intercept only the displacement copy. The native water step still checks
// the floor, current, ceiling, surface and walls.
void swimStep(u32 out, u32 velocity) {
  for (int j = 0; j < 12; j += 4)
    W(out + j) = W(velocity + j);
  if (MAGIC != READY || SLOT > 3 || velocity != P + 72)
    return;
  volatile View *v = &V(SLOT);
  if (v->body != W(P + 136) || !swim())
    return;
  if(jetStep(SLOT,out))return;
  if (tow(SLOT,out)) return;
  if (v->pushed && FRAME - v->pushed < 8) {
    float speed = (8 - (FRAME - v->pushed)) * 4;
    F(out) = speed * sn(v->wave);
    F(out + 8) = speed * cs(v->wave);
    return;
  }
  if (v->id == SWIMMER && v->sink) {
    F(out + 4) = -24;
    return;
  }
  if (v->id == AQUA && WATER(SLOT).boost) {
    int tilt=(short)H(W(P+156)+2);
    float up = tilt > 72 ? -42 : tilt < -72 ? 42 : -tilt*.58f;
    float speed = 59 - up*up*.012f;
    F(out)=speed*sn(H(P+46));
    F(out+4)=up;
    F(out+8)=speed*cs(H(P+46));
    return;
  }
  if (v->id != SWIMMER || !v->dive)
    return;
  u16 yaw = H(P + 46);
  float speed = v->dive < 10 ? 18 + v->dive * 3 : 54;
  float ascent = climb(W(P+156));
  float planar = speed * (1 - 0.55f * ascent * ascent);
  float vertical=speed*ascent;
  volatile Arc *a=&ARC(SLOT);
  if (a->blend) {
    float weight=a->blend/9.f;
    planar+=(a->planar-planar)*weight;
    vertical+=(a->vertical-vertical)*weight;
  }
  F(out) = planar * sn(yaw);
  F(out + 4) = vertical;
  F(out + 8) = planar * cs(yaw);
}
// The native voice hook remaps character reactions. Explicit motor cues
// enter after that translation so their event numbers survive unchanged.
#include "vehicle.h"
static void servoSound(int i, u32 body, u32 last, int bot) {
  u32 a = 0x805a8000u + 0x1000 * i;
  u32 s = 0x8064e300u + 32 * i;
  u32 now = FRAME, act = ACT & 511, cue = 0;
  if (W(s) != body || now - W(s + 4) > 1) {
    W(s) = body;
    W(s + 8) = W(s + 12) = 0;
  } else if (now == W(s + 4))
    return;
  W(s + 4) = now;
  int fly = B(a + 46) && ACT == 0x0100088c;
  int laser = B(a + 49);
  u32 gear=GEAR(i);
  if (W(gear)==body && B(gear+28)==PLANE && now-W(gear+12)<=1) {
    // One boost at takeoff and on manoeuvres, then a quieter cruising sound.
    int boost=B(gear+35)==7 || B(gear+42)==71 || B(gear+43)==17;
    fly=2;
    if(W(s+12)!=2 || (boost && now-W(s+8)>6))cue=38;
    else if(now-W(s+8)>=24)cue=F(P+84)>35?61:63;
  } else if(!bot) {
    W(s+12)=0;
    return;
  } else if (fly) {
    int thrust = B(a + 47) || F(P + 76) > 3 || F(P + 76) < -3 ||
                 F(P + 84) > 6;
    if (!W(s + 12) || now - W(s + 8) >= (thrust ? 12u : 24u))
      cue = thrust ? 61 : 63;
  } else if (laser >= 12) {
    if ((laser - 12) % 12 == 0)
      cue = 36;
  } else if (ACT != last && (act == 0x83 || act == 0x87 || act == 0x82 ||
                              act == 0xa9 || act == 0xa6 || act == 0xad)) {
    cue = 30;
  } else if ((ACT == 0x04000440 && B(a+56)==11) || (ACT == 0x00800380 && ACT != last)) {
    cue = 30;
  } else if (ACT != last && (ACT == 0x00800457 ||
                             ACT == 0x0080023c || act == 0x21 || act == 0x22)) {
    cue = 30;
  } else if (act == 0x40 && F(P + 84) > 10 && now - W(s + 8) >= 20)
    cue = 30;
  W(s + 12) = fly;
  if (cue) {
    W(s + 8) = now;
    ((void (*)(u32, u32, u32))0x8031eb08)(0x24008081u | (cue << 16),
                                          body + 84, 0x80332f44u);
  }
}

static u32 ram(u32 p);
#include "contact.inc"
#include "posture.inc"
void finishPose(int i, u32 body) {
  volatile View *v = &V(i);
  v->held = W(P + 124);
  shockFrame(i,body,v);
  v->flags = W(P + 4) & 14;
  unsigned act = ACT & 511;
  servoSound(i, body, v->last, v->id==9);
  if (v->last != ACT)
    v->timer = 0;
  if (v->timer < 255)
    v->timer++;
  v->last = ACT;
  posture(i,body,v);
  groundState(i,body,v);
  if(v->id==10&&ACT==0x20467&&W(P+104)){
    CONTACT(i).active=0;
    int t=(short)H(body+64);
    float up=t<50?1:t>66?0:(66-t)/16.f;
    F(body+36)=F(P+64)-24*up;
  }
  if (v->id == SWIMMER) {
    arcPose(i,body);
    int slash = ACT == REEF_KICK && FIN(i).kick;
    int t = slash ? FIN(i).kick - 1 : swim() ? v->dive : 0;
    int n = slash ? 10 : 12;
    if (t > 0 && t < n) {
      u16 angle = t * 65536 / n;
      H(body + 26) += angle;
      F(body + 36) += 65 * (1 - cs(angle));
      F(body + 32) -= 65 * sn(angle) * sn(H(body + 28));
      F(body + 40) -= 65 * sn(angle) * cs(H(body + 28));
    }
  }
  if (v->id == 3 && (act == 0x43 || act == 0x44 || act == 0x45)) {
    // Lean into a skid before the roll. Native side flips are posed in
    // yoshiPose.
    H(body + 30) = v->timer < 9 ? 3600 : 0;
    H(body + 26) = v->timer < 9 ? 2300 : 0;
  }
  if (v->id == 9 &&
      (act == 0x43 || act == 0x44 || act == 0x45 || act == 0x87)) {
    H(body + 28) = H(P + 46);
    if (act != 0x87)
      H(body + 30) = v->timer < 8 ? 4500 : 0;
  }
}
static u32 ram(u32 p) {
  if (p >> 24 == 0x80)
    return p;
  if ((p >> 24) > 31)
    return 0;
  return 0x80000000u | (W(0x8033b400 + 4 * (p >> 24)) + (p & 0xffffff));
}
typedef struct {
  u32 lo, hi, budget, tri, flags;
} List;
static void cmd(List *l, u32 a, u32 b) {
  W(l->lo) = a;
  W(l->lo + 4) = b;
  l->lo += 8;
}
// Flatten geometry only. Copy the animated vertices to a double-buffered
// scratch area and shade them without replacing the source model.
static int geometry(List *l, u32 src, int depth) {
  if (depth > 8)
    return 0;
  u32 p = ram(src);
  for (; l->budget && p >= 0x80000400u && p <= 0x807ffff8u && !(p & 3);
       p += 8) {
    l->budget--;
    u32 a = W(p), b = W(p + 4), op = a >> 24;
    if (l->lo + 64 >= l->hi)
      return 0;
    if (op == 0xb8)
      return 1;
    if (op == 6) {
      if (!geometry(l, b, depth + 1))
        return 0;
      if (a & 0x10000)
        return 1;
    } else if (op == 4) {
      u32 s = ram(b), n = (((a >> 20) & 15) + 1) * 16;
      if (s < 0x80000400u || s > 0x80800000u - n || (s & 3) ||
          l->lo + 64 + n >= l->hi)
        return 0;
      // Stop at the first board box when the captured rider is on a jet ski.
      if((l->flags&0x20000)&&n==128&&H(s)==22&&H(s+2)==1&&H(s+4)==66)return 1;
      l->hi -= n;
      for (u32 j = 0; j < n; j += 16) {
        u32 d = l->hi + j, q = s + j;
        W(d) = W(q);
        W(d + 4) = W(q + 4);
        W(d + 8) = 0;
        int y = (short)H(q + 2), x = (short)H(q);
        // Scale around the joint, leaving animation and hitboxes intact.
        if(l->flags&0x40000){
          int head=l->flags&0x80000;
          int width=head?30:19;
          H(d)=x*(head?28:16)/16;
          H(d+2)=y*width/16;
          H(d+4)=(short)H(q+4)*width/16;
          if(!(l->flags&6)){W(d+12)=W(q+12);continue;}
        }
        if(l->flags&0x20000){
          H(d+2)=y+89;
          if(!(l->flags&6)){W(d+12)=W(q+12);continue;}
        }
        // Fold the linkage forward around its knee. The root translation
        // lowers the torso, so countertranslate the axle to stay planted.
        unsigned depth = (l->flags >> 8) & 255;
        if (depth) {
          int wheel = l->flags & 0x10000;
          int t = y < 128 ? 0 : y > 344 ? 216 : y-128;
          H(d+2) = y + (wheel ? depth : depth*(216-t)/216);
          if (!wheel)
            H(d+4) = (short)H(q+4) + depth*(t<108?t:216-t)/162;
          if (!(l->flags&6)) {
            W(d+12)=W(q+12);
            continue;
          }
        }
        int band = (y + x / 3 + (FRAME & 63) * 2) & 127;
        int k = band < 64 ? band : 127 - band;
        int c = 77 + k * 2 + (k > 49 ? 42 : 0);
        W(d + 12) = ((c - 18) << 24) | (c << 16) | ((c + 10) << 8) |
                    ((l->flags & 2) ? 78 : 255);
      }
      cmd(l, a, l->hi);
    } else if (op == 0xbf) {
      cmd(l, a, b);
      l->tri++;
    }
  }
  return 0;
}
static void append(u32 dl, int layer) {
  ((void (*)(u32, int))0x8027b904)(dl, layer);
}
void material(u32 dl, int layer) {
  // Shared basketball display list, whether gripped or in flight.
  if (dl && (dl | 0x80000000u) == W(0x805e5000u + 32 * 7 + 20)) {
    append(dl, layer);
    return;
  }
  if (MAGIC == READY && CURRENT && CURRENT <= 4 && layer > 0) {
    volatile View *v = &V(CURRENT - 1);
    if(v->id==6 && B(0x8071f486u) && dl==W(0x805a6410))dl=W(0x80602190);
    if (v->id==4 && B(0x80763f00u+64*(CURRENT-1)+31)) {
      if(dl==W(0x805a509c)) dl=W(0x80764020);
      else if(dl==W(0x805a50ac)) dl=W(0x80764024);
    }
    if (v->id == SWIMMER && FIN(CURRENT - 1).age && dl == W(ART + 0x440) && dl)
      dl = W(ART + 0x444);
    if(v->id>=16&&v->id<=19&&v->body==OBJECT){
      // The wrist matrix is active only during this joint's display list.
      extern u32 squadWeapon(int,u32,u32);
      u32 held=squadWeapon(CURRENT-1,OBJECT,dl);
      if(held)append(held,1);
    }
    volatile Contact *c=&CONTACT(CURRENT-1);
    if(c->active && v->body==OBJECT) sampleJoint(c,dl);
    u32 flags=v->flags;
    if (v->id==9 && (dl==W(0x80571124u) || dl==W(0x80571144u))) {
      flags |= B(0x805a803du+4096*(CURRENT-1)) << 8;
      if (dl==W(0x80571124u)) flags |= 0x10000;
    }
    if((v->id==24||v->id==25)&&W(0x8071f010u+(CURRENT-1)*128)&&
       dl==W(0x80581000u+4*(v->id-24)))flags|=0x20000;
    if(v->id==12 && B(0x8071f48c)==1 && dl>=0x80610000 && dl<0x8062d000)
      flags|=dl==W(0x80610c44)?0xc0000:0x40000;
    extern u32 outfit(int,u32);
    if(!(flags&0x6ff06)&&v->body==OBJECT)dl=outfit(v->id,dl);
    if ((flags & 0x6ff06) && v->body == OBJECT) {
      List l = {CURSOR, END, 2048, 0, flags};
      if (l.lo + 80 < l.hi) {
        cmd(&l, 0xe7000000, 0);
        cmd(&l, 0xb6000000, 0x23000);
        cmd(&l, 0xfcffffff, 0xfffe793c);
        if (geometry(&l, dl, 0) && l.tri) {
          cmd(&l, 0xb7000000, 0x22000);
          cmd(&l, 0xb8000000, 0);
          dl = CURSOR;
          CURSOR = l.lo;
          END = l.hi;
          if (v->flags & 2)
            layer = 5;
          v->draw += l.tri;
          v->bytes = MAX - (END - CURSOR);
        } else
          v->missed++;
      }
    }
  }
  append(dl, layer);
  if(CURRENT && CURRENT<=4 && V(CURRENT-1).id==14 && dl==W(0x8062d0c8) && W(0x80763f00+64*(CURRENT-1))==OBJECT && B(0x80763f1c+64*(CURRENT-1))==5)append(W(0x8079000c),1);
}
void nativeGrip(u32 node) {
  u32 saved = CURRENT;
  CURRENT = 0;
  ((void (*)(u32))0x8027da84)(node);
  CURRENT = saved;
  if (saved && saved <= 4 && W(node + 28) && W(node + 28) == V(saved - 1).held)
    V(saved - 1).grip = 1;
}
// The character callback has returned to the unscaled body transform.
// Rotate the spinning blade into that local frame, using the cap arena.
static void blade(int i, u32 body) {
  volatile Fin *f = &FIN(i);
  if (!f->age || CURSOR + 512 >= END)
    return;
  u16 yaw = H(body + 28);
  float x = f->x - F(body + 32), z = f->z - F(body + 40);
  float u = cs(yaw) * x - sn(yaw) * z, w = sn(yaw) * x + cs(yaw) * z;
  float y = f->y - F(body + 36);
  // Undo the roll of the parent during the dolphin jump and diving slash.
  u16 pitch = H(body + 26);
  float h = cs(pitch) * y + sn(pitch) * w;
  w = cs(pitch) * w - sn(pitch) * y;
  static const signed char points[][3] = {
      {-49,0,-12}, {-20,5,15}, {1,8,21}, {27,4,8}, {44,0,-18},
      {15,-2,-4}, {-3,-3,1}, {-23,-2,-1}, {0,0,9}};
  List l = {CURSOR, END, 0, 0, 0};
  u16 spin = FRAME * 8500 - yaw;
  for (int j = 0; j < 9; j++) {
    float a = points[j][0], b = points[j][2];
    u32 q = CURSOR + j * 16;
    H(q) = (int)(u + a * cs(spin) + b * sn(spin));
    H(q + 2) = (int)(h + points[j][1] + a * .25f);
    H(q + 4) = (int)(w + b * cs(spin) - a * sn(spin));
    H(q + 6) = 0;
    W(q + 8) = 0;
    W(q + 12) = j == 8 ? 0x1465afff : j < 5 ? 0xcaffffff : 0x38ddffff;
  }
  u32 start = l.lo = CURSOR + 144;
  cmd(&l, 0xe7000000, 0);
  cmd(&l, 0xb6000000, 0x23000);
  cmd(&l, 0xfcffffff, 0xfffe793c);
  cmd(&l, 0x04800090, CURSOR);
  for (int j = 0; j < 8; j++)
    cmd(&l, 0xbf000000, (80 << 16) | (10 * j << 8) | (10 * ((j + 1) & 7)));
  cmd(&l, 0xb7000000, 0x22000);
  cmd(&l, 0xb8000000, 0);
  CURSOR = l.lo;
  append(start, 1);
}
extern void rideDraw(int,u32);
void character(u32 graph) {
  void (*children)(u32) = (void *)0x8027dea8;
  u32 body = OBJECT;
  int i;
  for (i = 0; i < 4; i++)
    if (V(i).body == body && FRAME - V(i).tick <= 1)
      break;
  if (!body || MAGIC != READY || i == 4) {
    children(graph);
    return;
  }
  volatile View *v = &V(i);
  v->grip = v->draw = v->bytes = v->missed = 0;
  volatile Contact *c=&CONTACT(i);
  c->count=0;
  c->budget=8192;
  c->gap=1000;
  CURRENT = i + 1;
  CURSOR = ARENA + ((FRAME & 1) * 4 + i) * MAX;
  END = CURSOR + MAX;
  extern void dressFrame(int,u32,u32);dressFrame(v->id,CURSOR,v->flags);
  children(graph);
  CURRENT = 0;
  settle(c);
  rideDraw(i,body);
  winterDraw(i,body);
  extern void itemDraw(int);itemDraw(i);
  static const u8 height[] = {140, 150, 132, 142, 130, 165, 128,
                              165, 145, 116, 142, 134, 91,  135, 156,130,132,132,132,132,245,140,140,140,114,98,91};
  if (v->id >= sizeof(height))
    return;
  if (v->id == SWIMMER)
    blade(i, body);
  if (v->shield && v->id == SWIMMER)
    append(W(0x80648000 + 4 * ((FRAME >> 1) & 3)), 5);
  if (v->flags & 8)
    append(W(ART + 0x400 + (v->id == AQUA || v->id>=16 ? 5 : v->id) * 4), 1);
  u32 held = v->held;
  if (!v->grip && held >= 0x8033d488u && held < 0x80360e88u && !(held & 3) &&
      H(held + 0x74) & 1 && W(held + 20) && W(body + 80)) {
    // Reuse the game's held-object renderer at the player's local grip.
    u32 node[10];
    for (int k = 0; k < 10; k++)
      node[k] = 0;
    node[7] = held;
    // Most grabbables have a bottom origin. Keep the center near
    // chest level instead of covering the face.
    int y = height[v->id] * 7 / 20;
    node[8] = y * 4;
    node[9] = (v->id == 12 || v->id == 26 ? 54 : 78) << 18;
    ((void (*)(u32))0x8027da84)((u32)node);
    v->grip = 2;
  }
}
