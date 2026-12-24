typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
#define W(x) (*(volatile u32 *)(x))
#define H(x) (*(volatile u16 *)(x))
#define B(x) (*(volatile u8 *)(x))
#define F(x) (*(volatile float *)(x))
#include "shoulders.h"
#include "water.h"
#define P 0x8033b170u
#define AV 0x80580004u
#define META(i) (0x805a8000u + 0x1000 * (i))
#define ACT W(P + 12)
#define VY F(P + 76)
#define SPEED F(P + 84)
#define YAW H(P + 46)

#define BABY 26
#define SHADOW B(0x8071f486u)
u32 icon(u8 id) {
  if(id==6 && SHADOW)return 0x80602200u;
  if(id==BABY)return 0x805b6a00u;
  static const u32 icons[] = {0x02007000, 0x02007200, 0x02018a10, 0x807e7200,
                              0x805a4000, 0x805a4200, 0x805a4600, 0x805a4800,
                              0x805a6a00, 0x80571200, 0x80610000, 0x80610200,
                              0x80610400,0x80650200,0x8062d200,0x807a0200,0x807c2800,0x807c2a00,0x807c2c00,0x807c2e00,0x80720400,0x80720600,0x80720800,0x80720a00,0x80581400,0x80581600};
  return icons[id < 26 ? id : 0];
}
static int model(u32 graph, int i) {
  u8 id = B(AV + i);
  // Keep the smaller skeleton local to Lia's branch. Always restore it
  // on the next normal draw, including after a roster switch.
  if(id==12 && W(graph)==0x010c0001) {
    u32 root=W(graph+16);
    for(int k=0;k<12 && root;k++)root=W(root+8);
    if(root && W(root)==0x001c0001)
      F(root+24)=B(0x8071f48c) ? .165f : .25f;
  }
  // Only one player can own slot 6. Reuse its scale node and restore the
  // level-local child on return. No additional level heap is consumed.
  if (id==6 && W(graph+16) && W(graph)==0x010c0001) {
    u32 root=W(graph+16);
    for(int k=0;k<5;k++)root=W(root+8);
    if(W(root)==0x001c0001){
      W(0x8060d00c)=root;
      W(root+24)=SHADOW ? 0x3e940000 : 0x3e800000;
      W(root+16)=SHADOW ? 0x8060d000 : root+28;
    }
  }
  H(graph + 30) = id >= 7   ? id
                  : id == 6 ? 5 + B(META(i) + 44)
                  : id >= 3 ? id - 1
                            : id;
  return 0;
}
int select1(int run, u32 graph) { return model(graph, 0); }
int select2(int run, u32 graph) { return model(graph, 1); }
int select3(int run, u32 graph) {
  return model(graph, graph >= 0x80520000 ? 3 : 2);
}

void unpose(u32 obj, int i) {
  extern void rearRestore(u32,int);
  rearRestore(obj,i);
  u32 a = META(i);
  if (W(a) != obj)
    return;
  if (W(obj + 60) == a + 256)
    W(obj + 60) = W(a + 4);
}
#define WALK 0x04000440
#define BASH 0x00800457
#define BACK 0x01000883
#define GP 0x008008a9
#define LAND 0x0080023c
#define DASH B(a + 24)
#define USED B(a + 25)
#define CHAR B(a + 26)
#define DIR H(a + 28)
#define LAST W(a + 32)
#define PHASE H(a + 36)
#define FX W(P + 8)
#define FLAGS W(P + 4)
extern void impactEnemies(int pound);

static void action(u32 kind) {
  ((int (*)(u32, u32, u32))0x80252cf4)(P, kind, 0);
}
static int jump(u32 act) {
  unsigned n = act & 511;
  return (n >= 0x80 && n <= 0x88) || n == 0x8c;
}
#define DIVE 0x0188088a
#define BALL_AIR 0x0100088c
#define BALL_LAND 0x04000471
#define FORWARD_ROLLOUT 0x010008a6
#define ROLL 0x0080045a
#define PUNCH 0x00800380
#define IDLE 0x0c400201
#define CHARGE B(a + 40)
#define SPIN H(a + 42)
#define BALL B(a + 44)
#define POWER B(a + 45)
static void effect(u32 sound) {
  ((void (*)(u32, u32))0x8031eb00)(sound, W(P + 136) + 84);
}
static void steer(u32 a, int limit) {
  int diff = (short)(H(P + 36) - DIR);
  if (F(P + 32) > 5)
    DIR += diff > limit ? limit : diff < -limit ? -limit : diff;
  YAW = DIR;
}
static void drive(float v) {
  SPEED = v;
  H(P + 56) = YAW;
  F(P + 72) = F(P + 88) = v * F(0x80386000u + (YAW >> 4) * 4);
  F(P + 80) = F(P + 92) = v * F(0x80387000u + (YAW >> 4) * 4);
}
static void rollStart(u32 a, int level) {
  DIR = YAW;
  POWER = level;
  DASH = 1;
  CHARGE = 0;
  action(ROLL);
  effect(0x04568081);
}
static __attribute__((section(".glide"),noinline)) void glider(u32 a, u32 ctrl) {
  int held = H(ctrl + 16), pressed = H(ctrl + 18);
  u32 act = ACT;
  int crouch = (act & 0x8000) || act == 0x04808459;
  int ground = act == WALK || act == IDLE || act == PUNCH || act == BASH ||
               act == 0x04000442 || (act & 0x400000) || act == 0x0c000203;
  BALL = 0;
  if (W(P + 124) || act & (0x1000 | 0x2000 | 0x4000 | 0x20000)) {
    CHARGE = DASH = 0;
    return;
  }
  // Keep the charged roll through a native freefall, including its landing tick.
  if(DASH==3 && act==BALL_LAND){
    action(ROLL);
    act=ROLL;
    DASH=2;
  }
  if(DASH && act==ROLL && (pressed&0x8000)){
    action(BALL_AIR);
    act=BALL_AIR;
    VY=49;
    DASH=3;
    H(ctrl+18)&=~0x8000;
  }
  if(DASH==3 && act==BALL_AIR && !(pressed&0x6000)){
    steer(a,1050);
    drive(52+POWER*.86f);
    FLAGS|=0x200000;
    impactEnemies(2);
    return;
  }
  if (act != ROLL)
    DASH = 0;
  if ((jump(act) || act==FORWARD_ROLLOUT) && (pressed & 0x4000)) {
    action(DIVE);
    H(ctrl + 18) &= ~0x4000;
  }
  if (ACT == DIVE) {
    if (LAST != DIVE) {
      DIR = YAW;
      effect(0x04568081);
    }
    CHARGE = 0;
    steer(a, 870);
    drive(42);
    VY = -3.5f;
    H(P + 44) = 0;
    return;
  }
  if (!DASH && (pressed & 0x4000) && (ground || crouch) && !(act & 0x800)) {
    if (crouch || (held & 0x2000)) {
      // Start wound up so a quick crouch tap still launches a roll.
      CHARGE = 10;
      ground = 1;
      DIR = YAW;
      effect(0x04378081);
      H(ctrl + 18) &= ~0x4000;
    } else {
      CHARGE = 1;
      if (act == WALK && SPEED > 12) {
        action(BASH);
        H(P + 24) = 1;
        H(ctrl + 18) &= ~0x4000;
      }
    }
  }
  if (CHARGE) {
    if ((!ground && !crouch) || (pressed & 0x8000))
      CHARGE = 0;
    else if (!(held & 0x4000)) {
      if (CHARGE >= 10)
        rollStart(a, CHARGE);
      CHARGE = 0;
    } else {
      if (CHARGE < 48)
        CHARGE++;
      if (CHARGE >= 10) {
        H(ctrl+16)&=~0x2000;H(ctrl+18)&=~0x6000;
        if (CHARGE == 10)
          DIR = YAW;
        if ((CHARGE == 10 || CHARGE == 22 || CHARGE == 34 || CHARGE == 47))
          effect(0x04378081);
        if (ACT != IDLE)
          action(IDLE);
        drive(0);
        steer(a, 1800);
        H(ctrl) = H(ctrl + 2) = 0;
        F(ctrl + 4) = F(ctrl + 8) = F(ctrl + 12) = 0;
      }
    }
  }
  if (DASH && ACT == ROLL) {
    H(ctrl+16)&=~0x2000;H(ctrl+18)&=~0x6000;
    // Sustain speed under input. Coast down on neutral without a time limit.
    steer(a, 1050);
    float v=52+POWER*.86f;
    if(DASH>1 && F(ctrl+12)<6)v=SPEED-3;
    if(v<9){DASH=0;drive(0);action(IDLE);return;}
    DASH=2;
    drive(v);
    FLAGS |= 0x200000;
    impactEnemies(2);
  }
}
static void glidePose(u32 a, u32 obj) {
  if (ACT == DIVE) {
    VY = -3.5f;
    H(obj + 26) = 0;
    H(P + 44) = 0;
  }
  if (ACT != ROLL && !(DASH==3 && (ACT==BALL_AIR || ACT==BALL_LAND)))
    DASH = 0;
  if (CHARGE >= 10 && ACT != IDLE && !(ACT&0x8000))
    CHARGE = 0;
  BALL = DASH || CHARGE >= 10;
  if (BALL) {
    SPIN += DASH ? 12500 : 2600 + CHARGE * 170;
    H(obj + 26) = SPIN;
    H(obj + 28) = DIR;
    F(obj + 36) = F(P + 64) + 51;
    FX |= 1;
  }

}

static void flightInput(u32 a, u32 ctrl, int id);
static void flightPose(u32 a, u32 obj);
static void flightTick(void);
extern int silkInput(int,u32);
extern int rideInput(int,u32);
extern int ridePose(int,u32,u32);
void moves(int i, u32 ctrl) {
  u32 a = META(i);
  int id = B(AV + i);
  if (CHAR != id || W(a) != W(P + 136)) {
    BALL = CHARGE = DASH = PHASE = LAST = 0;
    H(a + 46) = H(a + 48) = 0; // Flight, lunge, landing and beam charge
    W(a + 56) = 0;
    B(a + 60) = 0;
    CHAR = id;
  }
  if (!(ACT & 0x800))
    USED = 0;
  extern int jetTrigger(int);
  if(jetTrigger(i)>=0)return;
  // Handle fresh glide exits before a nearby wall can grab the player.
  if (id==6 && ACT==DIVE && (H(ctrl+18)&0xa000)) {
    int pound=H(ctrl+18)&0x2000;
    H(ctrl+18)&=~0xe000;
    CHARGE=DASH=BALL=0;
    H(P+44)=0;
    // Use the dive slide exit. Its native action handles lift and rotation.
    action(pound ? GP : FORWARD_ROLLOUT);
    if(pound){drive(0);VY=0;}
    LAST=DIVE;
    return;
  }
  if (id!=4 && rideInput(i,ctrl)) return;
  if(id==15 && silkInput(i,ctrl)) return;
  flightInput(a, ctrl, id);
  if (id == 11) {
    if (!(ACT & 0x800))
      B(a + 60) = 0;
    if (jump(ACT) && VY < -5 && (H(ctrl + 16) & 0x8000) && B(a + 60) < 48) {
      B(a + 60)++;
      VY = -5;
    }
  }
  if (id == 6)
    glider(a, ctrl);
  if ((id == 5 || id == 10) && !USED && jump(ACT) && (H(ctrl + 18) & 0x8000)) {
    USED = 1;
    action(0x03000881);
    VY = 44;
    H(ctrl + 18) &= ~0x8000;
    FX |= 0x10000;
  }
  if (id != 4)
    return;
  if (rideInput(i,ctrl)) { DASH=0; return; }
  if (ACT == WALK && SPEED >= 18 && !W(P + 124) && (H(ctrl + 18) & 0x4000)) {
    DIR = YAW;
    DASH = 14;
    action(BASH);
    H(P + 24) = 1;
  }
  if (DASH && ACT == BASH) {
    H(ctrl + 18) &= ~0x4000;
    YAW = DIR;
    SPEED = 49;
    W(P + 28) = DASH == 14 ? 0 : 1;
    FLAGS |= 0x100000;
    impactEnemies(0);
  } else
    DASH = 0;
}
static void burst(void);
static void jumpPhysics(int id, u32 a) {
  u32 act = ACT;
  // Add lift after the engine initializes the rollout velocity, once.
  if(id==6 && act==FORWARD_ROLLOUT && LAST==DIVE) VY+=13;
  if (jump(act)) {
    int rising = VY > 0;
    if (id == 4) {
      if (rising && act != LAST && (act & 511) != 0x8c)
        VY += (VY + 4) * 0.148f;
      else if (VY > -90)
        VY -= rising ? 1.4f : 3.0f;
    } else if (id == 10 || id == 11 || id == 12 || id == BABY) {
      if (rising && act != LAST && (act & 511) != 0x8c)
        VY += id == 10 ? 5 : id != 11 ? 7 : 3;
      if (!rising && VY > -74 && id != 10)
        VY -= id != 11 ? 2.4f : 1.2f;
    } else if (id == 5) {
      if (act == BACK && act != LAST && rising)
        VY += 6;
      if (VY < 70)
        VY += 0.28f;
    }
  }
  // Boost only a deliberate run. Preserve braking, turns and knockback.
  if ((id == 12 || id == BABY || id == 6) && act == WALK && SPEED > 10 && F(P + 32) > 16) {
    float goal = F(P + 32) * 1.85f;
    if (goal > 57)
      goal = 57;
    if (id == BABY) goal *= .75f;
    if (SPEED < goal)
      drive(SPEED + 4 < goal ? SPEED + 4 : goal);
  }
  if (id == 4 && act == LAND && LAST == GP) {
    FX |= 0x50013;
    impactEnemies(1);
    burst();
  }
  if (id == 4 && DASH && act == BASH) {
    FX |= 1;
    SPEED = 49;
    YAW = DIR;
    if (!--DASH) {
      SPEED = 18;
      action(WALK);
    }
  }
  LAST = ACT;
}

// Make a private pose from the current frame. The player's animation and
// index table remain intact and are restored before the next simulation step.
u32 frame(u32 obj, u32 a) {
  u32 src = W(obj + 60), tmp = a + 256, values = tmp + 512, idx = tmp + 64;
  if (src < 0x80000000u || src >= 0x807fffe0u)
    return 0;
  int count = 3 * (1 + H(src + 10));
  if (count < 60 || count > 105)
    return 0;
  u32 v = W(src + 12) | 0x80000000u, ix = W(src + 16) | 0x80000000u;
  if (v >= 0x807ffff0u || ix >= 0x807ffe00u)
    return 0;
  int t = (short)H(obj + 64);
  if (t < 0)
    t = 0;
  W(a + 4) = src;
  for (int j = 0; j < 24; j += 4)
    W(tmp + j) = W(src + j);
  W(tmp + 12) = values & 0xffffff;
  W(tmp + 16) = idx & 0xffffff;
  for (int j = 0; j < count; j++) {
    int n = H(ix + 4 * j), first = H(ix + 4 * j + 2);
    u32 addr = v + 2 * (first + (t < n ? t : n - 1));
    if (!n || addr >= 0x80800000u)
      return 0;
    H(values + 2 * j) = H(addr);
    W(idx + 4 * j) = 0x10000 + j;
  }
  W(obj + 60) = tmp;
  return values;
}
#define ROT(j, axis) H(v + 2 * (3 + 3 * (j) + (axis)))
static void style(u32 obj, u32 a, int id) {
  float wave = F(0x80386000u + (PHASE % 32) * 512);
  if (id == 3 && W(obj + 20) == 0x80570000) {
    u32 info = 0x80580600 + ((a - META(0)) >> 6);
    int mode = B(info + 37);
    W(obj + 0xf0) = mode == 0 && (PHASE & 127) < 4;
    if (mode != 0 && mode != 2)
      return;
    u32 v = frame(obj, a);
    if (!v)
      return;
    // Keep the skeleton at the physics origin. The rooftop launch has
    // vertical travel baked into its root, already supplied here by the jump.
    H(v + 2) = 288;
    if (mode == 2)
      return;
    // Animate above the hips only. Legs are nodes 14..17 and 20..23.
    int turn = (int)(F(0x80386000u + (PHASE & 255) * 64) * 8400);
    if (turn > 5300) turn = 5300;
    if (turn < -5300) turn = -5300;
    ROT(3, 0) = turn;
    ROT(3, 2) += (int)(wave * 430);
    ROT(2, 2) += (int)(wave * 200);
    ROT(19, 1) += (int)(wave * 1800);
    ROT(7, 2) += (int)(wave * 650);
    ROT(11, 2) += (int)(wave * 650);
  } else if (id == 5 && ACT == WALK) {
    u32 v = frame(obj, a);
    if (!v)
      return;
    ROT(5, 1) += 3900;
    ROT(9, 1) -= 3900;
    ROT(6, 2) -= 3900;
    ROT(10, 2) -= 3900;
    ROT(13, 1) += 2400;
    ROT(17, 1) -= 2400;
    ROT(14, 2) += 2100;
    ROT(18, 2) += 2100;
    ROT(2, 0) += (int)(wave * 1150);
  } else if (id == 4 && DASH && ACT == BASH) {
    u32 v = frame(obj, a);
    if (!v)
      return;
    ROT(2, 0) += 6100;
    ROT(9, 1) -= 4000;
    ROT(10, 2) -= 11900;
    H(obj + 26) = 4100;
  }
}
extern int racketPose(int i);
extern int hoopPose(int i);
extern int riderPose(u32 body);
static void robotRig(u32 a, u32 obj, int pose);
static int powerAt(int pose) {
  static const short hit[] = {0, 1, 2, 4, 6, 8, 10, 12, 12, 12, 11, 4, -3};
  return hit[(pose - 1) % 12 + 1];
}
// Phase 10..7 matches the actual contact window. Leave hips, legs and
// the seat transform alone. Turn the chest and counter-rotate the head.
static void mountedStrike(u32 v, int pose, int racket) {
  int hand = pose > 12 ? 5 : 9, other = 14 - hand, sign = hand == 9 ? 1 : -1;
  int p = powerAt(pose);
  if (racket) {
    sign = 1;
    other = 5;
  }
  // The seated pelvis leans back. Compensate above the waist while
  // drawing the free glove back and turning the chin toward the target.
  ROT(2, 0) += sign * p * 770;
  ROT(2, 1) -= sign * p * 430;
  ROT(2, 2) += p * 850;
  ROT(3, 0) -= sign * p * 950;
  ROT(3, 1) += sign * p * 150;
  ROT(3, 2) -= p * 740;
  static const short extend[9] = {22600, 9900, 8100, 0,    0,
                                  -4100, 5100, 3600, -7050};
  static const short retract[9] = {14800, -9900, -25200, 0,    0,
                                   -9900, 0,     -1800,  -4750};
  for (int j = 0; j < 3; j++)
    for (int k = 0; k < 3; k++) {
      int mirror = k == 2 ? 1 : sign;
      int back = mirror * retract[3 * j + k];
      ROT(other + j, k) += (short)(back - ROT(other + j, k)) * p / 12;
      if (racket)
        continue;
      int goal = mirror * extend[3 * j + k];
      ROT(hand + j, k) += (short)(goal - ROT(hand + j, k)) * p / 12;
    }
}
void extras(u32 obj, int i) {
  u32 a = META(i);
  W(a) = obj;
  int id = B(AV + i);
  PHASE++;
  if (ON_TOP(i)) {
    // Stop special movement left over from a glide, jet or spin dash.
    H(a + 46) = H(a + 48) = 0;
    DASH = CHARGE = BALL = 0;
  }
  int pose = riderPose(obj);
  if (!pose && !ON_TOP(i) && ridePose(i,obj,a)) { LAST=ACT; return; }
  if (WATER(i).wet && (ACT & 0x2000)) {
    if (WATER(i).punch) pose=WATER(i).punch;
    if (id != 9 && id != 3 && (pose || WATER(i).rider)) {
      u32 v=frame(obj,a);
      if (v && WATER(i).rider) {
        for (int j=5;j<=9;j+=4) {
          ROT(j,0)=0;
          ROT(j,1)=j==5?2400:-2400;
          ROT(j,2)=-16384;
          ROT(j+1,2)=800;
        }
      } else if (v) mountedStrike(v,pose,id==5);
      return;
    }
  }
  if (ON_TOP(i) && id == 3) {
    style(obj, a, id);
    return;
  }
  if (id == 9) {
    if (!pose)
      flightPose(a, obj);
    robotRig(a, obj, pose);
    LAST = ACT;
    return;
  }
  // Leave native two-hand grabs intact, including the racket arm.
  if ((ACT&511)>=0x14b && (ACT&511)<=0x14f && id!=3) return;
  int swing = id == 5 ? racketPose(i) : 0;
  if (id == 5 && pose != 25 && (swing || !W(P + 124))) {
    u32 v = frame(obj, a);
    if (!v)
      return;
    static const short sweep[] = {0,      4500,   8600, 12000, 13500,
                                  10800,  6800,   2500, -2400, -7600,
                                  -11100, -12700, -7100};
    ROT(9, 0) = 0;
    ROT(9, 1) = swing ? sweep[swing] : 5700;
    // The grip follows the forearm local X axis. Bend forward at rest.
    ROT(9, 2) = swing ? -5500 : -18000;
    ROT(10, 0) = swing ? 10000 : 7500;
    ROT(10, 1) = 0;
    ROT(10, 2) = swing ? 3100 : -6800;
    ROT(2, 0) += sweep[swing] / 4;
    if (pose)
      mountedStrike(v, pose, 1);
    if (!pose && !swing && ACT == WALK) {
      ROT(5, 1) += 3900;
      ROT(6, 2) -= 3900;
      ROT(13, 1) += 2400;
      ROT(17, 1) -= 2400;
      ROT(14, 2) += 2100;
      ROT(18, 2) += 2100;
    }
    return;
  }
  if (pose && pose != 25) {
    u32 v = frame(obj, a);
    if (v)
      mountedStrike(v, pose, 0);
    return;
  }
  int lift = hoopPose(i);
  if (lift) {
    u32 v = frame(obj, a);
    if (!v)
      return;
    for (int j = 5; j <= 9; j += 4) {
      ROT(j, 2) -= lift * 1100;
      ROT(j + 1, 2) += lift * 300;
    }
    return;
  }
  if (pose) {
    u32 v = frame(obj, a);
    if (!v)
      return;
    // Keep an enemy held in one hand until the throw starts.
    ROT(9, 2) -= 13800;
    ROT(10, 2) += 4920;
    ROT(9, 1) -= 2640;
    return;
  }
  if (id == 8)
    flightPose(a, obj);
  if (id >= 4) {
    jumpPhysics(id, a);
  }
  // Render the native crawl without slowing the player to crouching speed.
  if (id==BABY && ACT==WALK && !ON_TOP(i) && !W(P+124) && !W(P+132)) {
    u32 v=W(obj+60)==a+256 ? a+768 : frame(obj,a);
    u32 cycle=0x805c3400u+126*((PHASE/(SPEED<16?2:1))%23);
    if(v){
      for(int k=0;k<126;k+=2) H(v+k)=H(cycle+k);
      H(v+2)+=14;
    }
    return;
  }
  if (id == 6) glidePose(a, obj);
  style(obj, a, id);
}

extern int wall(float, float, float);
extern int target(u32);
#define POOL 0x8033d488u
#define END (POOL + 240 * 0x260)
static float absolute(float f) { return f < 0 ? -f : f; }
// Share the tongue's whitelist so a bash cannot target players or friendly
// NPCs.
void impactEnemies(int pound) {
  float sx = F(0x80386000u + (H(P + 46) >> 4) * 4);
  float sz = F(0x80387000u + (H(P + 46) >> 4) * 4);
  for (u32 o = POOL; o < END; o += 0x260) {
    if (!target(o) || W(o + 0x134))
      continue;
    float x = F(o + 160) - F(P + 60), z = F(o + 168) - F(P + 68);
    if (absolute(F(o + 164) - F(P + 64)) > (pound ? 180 : 140))
      continue;
    if (pound==2 ? x*x+z*z>155*155 : pound ? (x * x + z * z > 640 * 640)
              : (x * sx + z * sz < -20 || x * sx + z * sz > 195 ||
                 absolute(x * sz - z * sx) > 105))
      continue;
    if (!wall(F(P + 60) + x * 0.5f, F(P + 64) + 65, F(P + 68) + z * 0.5f))
      W(o + 0x134) = pound==1 ? 0xc004 : 0xc005;
  }
}

// A short-lived, noninteractive star ring also works in the extra slots,
// whose native particle returns are not forwarded by the two-player base.
#define RING 0x805ac000u
#define STAMP 0x57415249u
void starRing(void) {
  flightTick();
  int t = W(RING);
  if (!t)
    return;
  W(RING) = t - 1;
  for (int j = 0; j < 8; j++) {
    u32 o = W(RING + 16 + j * 4);
    if (o < POOL || o >= END || !(H(o + 0x74) & 1) || W(o + 0x110) != STAMP ||
        W(o + 0x20c) != (W(0x8033b44c) | 0x80000000u) + 0x2a48)
      continue;
    if (t == 1) {
      H(o + 0x74) = 0;
      continue;
    }
    float r = 370 - 22 * t;
    int a = j * 2048;
    F(o + 32) = F(o + 160) = F(RING + 4) + r * F(0x80386000u + a);
    F(o + 36) = F(o + 164) = F(RING + 8) + 18 + t * (14 - t) * 2;
    F(o + 40) = F(o + 168) = F(RING + 12) + r * F(0x80387000u + a);
    H(o + 28) = t * 5500 + j * 8192;
    F(o + 44) = F(o + 48) = F(o + 52) = t * 0.030f;
  }
}
static void burst(void) {
  if (W(RING)) {
    W(RING) = 1;
    starRing();
  }
  W(RING) = 14;
  for (int j = 0; j < 3; j++)
    W(RING + 4 + j * 4) = W(P + 60 + j * 4);
  for (int j = 0; j < 8; j++) {
    u32 o = ((u32 (*)(u32, u32, u32))0x8029edcc)(W(P + 136), 0x7a, 0x13002a48);
    W(RING + 16 + j * 4) = o;
    if (o) {
      W(o + 0x110) = STAMP;
      W(o + 0x9c) = ~0u;
      W(o + 0x130) = W(o + 0x134) = 0;
    }
  }
}

// A single, short-lived line below the shared coin count.
#define NOTICE 0x805ac040u
static void notice(int n, int red) {
  W(NOTICE) = W(0x8032d5d4);
  W(NOTICE + 4) = n;
  W(NOTICE + 8) = red;
  W(NOTICE + 12) = H(0x8033b4ba);
}
void redCount(int n) { notice(n, 1); }
void puzzleCount(int n) { notice(n, 0); }
void showCount(void) {
  if (W(NOTICE + 4) && W(0x8032d5d4) - W(NOTICE) < 60 &&
      H(0x8033b4ba) == W(NOTICE + 12))
    ((void (*)(int, int, const char *, int))0x802d62d8)(
        22, 155, W(NOTICE + 8) ? "RED %d" : "%d", W(NOTICE + 4));
}

// During collision detection only, append extra bodies to OBJ_LIST_PLAYER.
// The co-op overlap routines overwrite s0/s1. Reload the list pointers after
// the call so the engine never ticks or reclaims an extra body.
void collidePlayers(void) {
  u32 head = W(0x803610e8), tail = W(head + 0x64), last = tail;
  for (u32 bank = 0x80500000; bank <= 0x80520000; bank += 0x20000) {
    u32 body = bank + 0x200, anchor = W(bank + 0x708);
    if (!B(bank + 0xf000) || !B(0x80580000 + (bank == 0x80500000 ? 2 : 3)) ||
        W(bank + 0x90) != W(P + 0x90) ||
        (anchor != W(head + 0x64) && anchor != W(head + 0x60)) ||
        W(bank + 0x88) != body)
      continue;
    H(body + 0x76) = 0;
    W(body + 0x70) = 0;
    if ((int)W(body + 0x9c) > 0)
      W(body + 0x9c)--;
    W(last + 0x60) = body;
    W(body + 0x64) = last;
    W(body + 0x60) = head;
    last = body;
  }
  ((void (*)(void))0x802c94ac)();
  __asm__ volatile("" ::: "$16", "$17", "$18", "$19", "$20", "$21", "$22", "$23", "memory");
  head = W(0x803610e8);
  W(W(head + 0x64) + 0x60) = head;
}

// The original player interaction reads the victim at s0 - 0xf00.
// During an extra player's turn the lead is parked in bank + 0x800.
// Keep the contact object in a2 and the attacker in a0 for determine_interaction.
__asm__(".set noreorder\n"
        ".globl hitTarget\nhitTarget:\n"
        "lui $16,0x8080\n"
        "lw $8,-3704($16)\n"
        "beq $8,$6,2f\n"
        "lui $9,0x8050\n"
        "lw $8,136($9)\n"
        "beq $8,$6,1f\n"
        "lui $10,0x8052\n"
        "lw $8,136($10)\n"
        "beq $8,$6,1f\n"
        "move $9,$10\n"
        // A non-player object can share the co-op interaction bit.
        // Only use the saved lead block for an actual extra attacker.
        "lw $8,136($4)\n"
        "lui $9,0x8050\n"
        "addiu $9,$9,0x200\n"
        "beq $8,$9,3f\n"
        "addiu $10,$10,0x200\n"
        "bne $8,$10,4f\n"
        "nop\n"
        "3: addiu $9,$8,0x600\n"
        "lw $8,136($9)\n"
        "bne $8,$6,4f\n"
        "nop\n"
        "1: addiu $16,$9,0xf00\n"
        "2: jr $ra\n"
        "lui $20,0x8080\n"
        "4: lui $8,0x8025\n"
        "ori $8,$8,0xb288\n"
        "jr $8\n"
        "move $2,$zero\n.set reorder\n");
#include "flight.inc"

// Layer the seated legs last so swings and held projectiles keep their
// existing upper-body channels. Do not copy an already private pose.
void shoulderPose(u32 obj, int i) {
  int n=SEAT(1).passenger && (SEAT(1).carrier==i || SEAT(1).passenger==i+1);
#define LIFT SEAT(n)
  int wetRide=WATER(i).carrier && FAMILY(WATER(WATER(i).carrier-1).id);
  int wetLift=WATER(i).rider && FAMILY(WATER(i).id);
  if (!wetRide && !wetLift && (!LIFT.passenger || !LIFT.seated))
    return;
  if (wetLift || (LIFT.carrier == i && LIFT.obj == obj && LIFT.passenger)) {
    if (!wetLift && W(0x80763f00u+64*i) && B(0x80763f1cu+64*i)) return;
    // Brace the upper body while the legs and arms run their normal cycles.
    // Avoid letting a somersault or a hard turn pass through the rider.
    u32 a = META(i);
    u32 v = W(obj + 60) == a + 256 ? a + 768 : frame(obj, a);
    if (!v)
      return;
    H(v) = H(v + 4) = 0;
    H(v + 2) = 164;
    ROT(0, 0) = ROT(0, 2) = ROT(1, 0) = ROT(1, 1) = 0;
    ROT(0, 1) = 16383;
    ROT(1, 2) = 16600;
    ROT(2, 0) = ROT(2, 1) = 0;
    ROT(2, 2) = 2100;
    ROT(3, 0) = (short)ROT(3, 0) / 3;
    ROT(3, 1) = (short)ROT(3, 1) / 3;
    ROT(3, 2) = -1600;
    H(obj + 26) = H(obj + 30) = 0;
    H(obj + 28) = YAW;
    return;
  }
  if (!wetRide && (!ON_TOP(i) || LIFT.body != obj))
    return;
  int id = B(AV + i);
  if(wetRide) {
    // At the surface, swim physics clamps both bodies to the waterline.
    // Avoid repeatedly pushing the carrier forward with the rider's hitbox.
    W(obj+0x9c)=2;
    u32 o=WATER(WATER(i).carrier-1).body;
    H(obj+26)=H(obj+30)=0;
    H(obj+28)=H(o+28);
    F(obj+32)=F(o+32)-13*F(0x80386000+(H(o+28)>>4)*4);
    F(obj+36)=F(o+36)+(id==9?137:115);
    F(obj+40)=F(o+40)-13*F(0x80387000+(H(o+28)>>4)*4);
  }
  if (id == 9)
    return; // wheeled base
  u32 a = META(i);
  u32 v = W(obj + 60) == a + 256 ? a + 768 : frame(obj, a);
  if (!v)
    return;
  if (id == 3) {
    F(obj + 48) *= .75f;
    if (!wetRide && LIFT.punch)
      H(obj + 26) = powerAt(LIFT.punch) * 470;
    return;
  }
  for (int j = 13; j <= 17; j += 4) {
    int sign = j == 13 ? 1 : -1;
    ROT(j, 1) = -sign * 6500;
    ROT(j, 2) = -24300;
    ROT(j + 1, 2) = 14400;
    ROT(j + 2, 2) = -8000;
  }
}
