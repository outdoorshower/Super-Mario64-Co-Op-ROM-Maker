// One SuperGuy per party. Each recipient handles knockback on its own turn
// because the engine swaps other player banks while it runs an action.
#define FLY __attribute__((section(".flight"), noinline))
#define FALL 0x0100088c
#define AIRBORNE B(a + 46)
#define LUNGE B(a + 47)
#define KNEEL B(a + 48)
#define HELD B(a + 49)
#define NOW W(0x8032d5d4u)
typedef struct {
  u32 owner, area, tick, beam, shock, yaw;
  float x, y, z, dx, dz, range;
} Pulse;
#define QP (*(volatile Pulse *)0x805ac080u)
#define RAY 0x805a6800u
_Static_assert(sizeof(Pulse) <= 128, "pulse storage");

#include "ice.inc"
static FLY int rayAlive(u32 o) {
  return o >= POOL && o < END && H(o + 0x74) & 1 && W(o + 20) == RAY &&
         W(o + 0x110) == RAY;
}
static FLY void flightTick(void) {
  iceTick();
  extern void silkTick(void); silkTick();
  // Use only the camera's follow target. Native player sync refreshes
  // this field each frame, so the tremor cannot move a body or its hitbox.
  u32 age = NOW - QP.tick, camera = W(P + 0x94);
  if (QP.shock && age < 8 && QP.area == W(P + 144) && camera >= 0x80000000u &&
      camera < 0x807ffff0u)
    F(camera + 8) = F(P + 64) + (8 - (int)age) * (age & 1 ? -2 : 2);
  if (QP.beam && NOW - QP.tick > 1) {
    if (rayAlive(QP.beam))
      H(QP.beam + 0x74) = 0;
    QP.beam = 0;
  }
}
static FLY int inPulse(float x, float y, float z) {
  x -= QP.x;
  z -= QP.z;
  if (absolute(y - QP.y) > 160)
    return 0;
  if (QP.shock)
    return x * x + z * z < 415 * 415 &&
           !wall(QP.x + x * .5f, QP.y + 55, QP.z + z * .5f);
  float d = x * QP.dx + z * QP.dz;
  return d > 0 && d < QP.range && absolute(x * QP.dz - z * QP.dx) < 70;
}
static FLY void pulse(int shock) {
  QP.tick = NOW;
  QP.owner = W(P + 136);
  QP.area = W(P + 144);
  QP.shock = shock;
  QP.yaw = YAW;
  QP.x = F(P + 60);
  QP.y = F(P + 64);
  QP.z = F(P + 68);
  QP.dx = F(0x80386000u + (YAW >> 4) * 4);
  QP.dz = F(0x80387000u + (YAW >> 4) * 4);
  if (!shock) {
    int d = 32;
    while (d < 800 && !wall(QP.x + d * QP.dx, QP.y + 134, QP.z + d * QP.dz))
      d += 32;
    QP.range = d - 16;
    u32 o = QP.beam;
    if (!rayAlive(o)) {
      o = ((u32 (*)(u32, u32, u32))0x8029edcc)(QP.owner, 0, 0x13002a48);
      QP.beam = o;
      if (o) {
        W(o + 20) = W(o + 0x110) = RAY;
        W(o + 0x9c) = ~0u;
        W(o + 0x130) = W(o + 0x134) = 0;
      }
    }
    if (o) {
      // Twin tubes span local Z 8..800. Keep their near ends at the visor
      // even when a wall clips the far ends. Never reverse a short beam.
      float scale = QP.range > 19 ? (QP.range - 19) / 792 : 0;
      float offset = 19 - 8 * scale;
      F(o + 32) = F(o + 160) = QP.x + offset * QP.dx;
      F(o + 36) = F(o + 164) = QP.y + 134;
      F(o + 40) = F(o + 168) = QP.z + offset * QP.dz;
      H(o + 28) = W(o + 0xd4) = W(o + 0xc8) = YAW;
      F(o + 44) = F(o + 48) = scale > 0 ? 1 : 0;
      F(o + 52) = scale;
    }
  }
  for (u32 o = POOL; o < END; o += 0x260)
    if (target(o) && !W(o + 0x134) &&
        inPulse(F(o + 160), F(o + 164), F(o + 168)))
      W(o + 0x134) = shock ? 0xc004 : 0xc005;
}
static FLY void flightInput(u32 a, u32 ctrl, int id) {
  shove();
  if (QP.owner && NOW - QP.tick <= 1 && QP.owner != W(P + 136) &&
      W(P + 144) == QP.area && NOW - W(a + 52) > 13 && (ACT & 0x1c0) < 0xc0 &&
      !W(P + 124) && !W(P + 132) && inPulse(F(P + 60), F(P + 64), F(P + 68))) {
    W(a + 52) = NOW;
    action(FALL);
    if (QP.shock)
      YAW = ((u16 (*)(float, float))0x8037a9a8)(F(P + 68) - QP.z,
                                                F(P + 60) - QP.x);
    else
      YAW = QP.yaw;
    drive(QP.shock ? 32 : 14);
    VY = QP.shock ? 32 : 13;
    return;
  }
  if ((id != 8 && id != 9) || W(P + 124) || W(P + 132) ||
      ACT & (0x1000 | 0x2000 | 0x4000 | 0x20000)) {
    AIRBORNE = HELD = KNEEL = 0;
    return;
  }
  u16 held = H(ctrl + 16), press = H(ctrl + 18);
  if (ACT != FALL)
    AIRBORNE = 0;
  if ((!AIRBORNE && jump(ACT) && (press & 0x4000)) || ACT == DIVE) {
    action(FALL);
    AIRBORNE = 1;
    DIR = YAW;
    LUNGE = 9;
    if (id != 9) effect(0x04568081);
  }
  if (AIRBORNE) {
    HELD = 0;
    H(ctrl + 18) &= ~0x4000;
    if (press & 0x2000) {
      AIRBORNE = 0;
      action(GP);
      return;
    }
    int climb = (held & 0x4000) && !LUNGE;
    int stick = (short)H(ctrl + 2);
    float speed = F(P + 32);
    if (LUNGE) {
      LUNGE--;
      speed = 44;
    } else if (climb) {
      DIR -= (short)H(ctrl) * 24;
      speed = 36;
    } else if (speed > 4) {
      DIR = H(P + 36);
    } else
      speed = 0;
    YAW = DIR;
    drive(id == 9 ? speed * .65f : speed);
    VY = climb ? (stick > 12    ? (id == 9 ? 15 : 24)
                  : stick < -12 ? (id == 9 ? -11 : -16)
                                : 0)
               : 0;
    // The native freefall step still owns floor, wall and ceiling tests.
    F(P + 32) = 0;
    H(P + 2) &= ~0x2002;
    return;
  }
  // A jab is an upper-body overlay. Keep the native run and steering.
  if (id == 9 && ACT == WALK && !(held & 0x2000)) {
    if (press & 0x4000) {
      B(a+56) = 12;
      B(a+58) ^= 1;
      H(ctrl+18) &= ~0x4000;
      H(P+2) &= ~0x2000;
    }
    if (B(a+56) >= 6) {
      FLAGS |= 0x100000;
      impactEnemies(0);
    }
  } else if (id != 9 && ACT == WALK && SPEED > 12 && (press & 0x4000)) {
    action(BASH);
    H(P + 24) = 1;
    H(ctrl + 18) &= ~0x4000;
    H(P + 2) &= ~0x2000;
  }
  int ground = ACT == WALK || ACT == IDLE || ACT == PUNCH || ACT == BASH ||
               ACT == 0x04000442 || ACT == 0x0c000203;
  if (!ground || !(held & 0x4000) || (press & 0x8000))
    HELD = 0;
  else if (HELD < 255)
    HELD++;
  if (HELD >= 12) {
    if (id != 9 && (HELD - 12) % 12 == 0)
      effect(0x50558081);
    if (HELD == 252)
      HELD = 24;
    if (HELD == 12)
      DIR = YAW;
    if (id == 9 && ACT == WALK) {
      pulse(0);
      return;
    }
    if (ACT != IDLE)
      action(IDLE);
    steer(a, 2200);
    drive(0);
    H(P + 2) &= ~0x2002;
    F(P + 32) = 0;
    if (id == 9)
      pulse(0);
    else
      breath();
  }
}
static FLY void flightPose(u32 a, u32 obj) {
  if (ACT != FALL)
    AIRBORNE = 0;
  if (CHAR == 9) {
    robotPose(a, obj);
    return;
  }
  if (ACT == IDLE) {
    stand(obj, a);
    return;
  }
  if (ACT == LAND && LAST == GP) {
    KNEEL = 10;
    FX |= 0x50013;
    pulse(1);
    burst();
    effect(0x502c8081);
  }
  if (ACT != LAND)
    KNEEL = 0;
  if (!AIRBORNE && !KNEEL)
    return;
  u32 v = frame(obj, a);
  if (!v)
    return;
  if (KNEEL) {
    KNEEL--;
    ROT(2, 2) -= 4800;
    ROT(9, 2) -= 8800;
    ROT(10, 2) += 2600;
    ROT(13, 2) += 6500;
    ROT(14, 2) -= 6900;
  } else if (LUNGE || SPEED > 10) {
    H(obj + 26) = 10500;
    ROT(5, 2) -= 12400;
    ROT(6, 2) = 0;
    ROT(9, 2) += 3300;
  } else {
    F(obj + 36) += 5 * F(0x80386000u + (PHASE % 64) * 256);
    ROT(13, 2) += 6800;
    ROT(14, 2) -= 9700;
    ROT(6, 2) += 4400;
    ROT(10, 2) += 4400;
  }
}
