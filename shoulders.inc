#include "vehicle.h"
// Capture from the carrier's own bank. Never read a player state that could
// have been temporarily swapped into another controller slot.
extern int nearbyRider(int slot);
extern int rearValid(int),familySeat(int);
extern void rearSync(int,int);
#define LIFT SEAT(n)
static RIDING void liftUpdate(int slot, u32 ctrl, u32 body, int n) {
  if (LIFT.passenger && (LIFT.obj != body || LIFT.carrier != slot))
    LIFT.passenger = 0;
  int scene=LIFT.passenger && carryScene(slot,W(P+12)) && H(P+174)>=0x100;
  if (!scene && !eligible() && !((W(P + 12) == 0x00800380 || W(P + 12) == 0x00800457) &&
                       !W(P + 124) && !W(P + 132) && H(P + 174) >= 0x100)) {
    LIFT.passenger = 0;
    return;
  }
  if ((!scene && F(P + 108) - F(P + 64) < 310 && !(LIFT.passenger && B(0x80763f1d+64*slot))) || (S.valid && S.passenger == slot + 1)) {
    LIFT.passenger = 0;
    return;
  }
  if (!scene && (H(ctrl + 18) & 0x4000) && (!vehicle(slot,body) || (H(ctrl+16)&0x2000))) {
    if (LIFT.passenger)
      LIFT.drop = 1;
    else {
      int other = nearbyRider(slot);
      if (other < 0)
        return;
      W(0x80763f00u+64*other)=0;
      LIFT.rear=0;
      LIFT.passenger = other + 1;
      LIFT.avatar = B(AVATARS + other);
      LIFT.obj = body;
      LIFT.carrier = slot;
      LIFT.area = W(P + 144);
      LIFT.seated = LIFT.drop = LIFT.side = LIFT.punch = 0;
    }
    H(ctrl+18) &= ~0x4000;
  }
  if (!LIFT.passenger)
    return;
  LIFT.tick = W(0x8032d5d4);
  LIFT.yaw = H(P + 46);
  LIFT.floor = W(P + 104);
  LIFT.ground = F(P + 112);
  LIFT.x = F(P + 60);
  LIFT.z = F(P + 68);
  // Subtract each model's pelvis offset from shoulder height.
  static const short height[] = {128, 126, 126, 91, 125, 124, 126,
                                 89,  93,  137, 90, 110, 134, 116, 113,128,122,122,122,122,270,120,120,120,98,94,134};
  LIFT.height = height[LIFT.avatar];
  LIFT.y = F(P + 64) + LIFT.height;
}

static RIDING int shoulderTurn(int slot, u32 ctrl, u32 body) {
  for(int n=0;n<2;n++)
  if (LIFT.passenger &&
      ((LIFT.rear?!rearValid(n):B(AVATARS + LIFT.carrier) != 10+n) || LIFT.area != W(P + 144) ||
       W(0x8032d5d4) - LIFT.tick > 2))
    LIFT.passenger = 0;
  int id=B(AVATARS+slot);
  if (FAMILY(id) && !ON_TOP(slot) && familySeat(id-10))
    liftUpdate(slot, ctrl, body,id-10);
  if (!ON_TOP(slot))
    return 0;
  int n=SEAT(1).passenger==slot+1;
  int seated = LIFT.seated;
  if (!eligible() || LIFT.avatar != B(AVATARS + slot) ||
      (seated && (LIFT.body != body || W(P + 12) != FREEFALL)) ||
      (S.valid &&
       (S.passenger == slot + 1 || (S.mount == slot && S.passenger)))) {
    LIFT.passenger = 0;
    return 0;
  }
  if (B(AVATARS + slot) == 3)
    S.valid = 0;
  if (seated && !SEAT_GRACE(LIFT.carrier) && (LIFT.drop || (H(ctrl + 18) & 0x8000))) {
    LIFT.passenger = 0;
    H(P + 46) = LIFT.yaw + (LIFT.drop ? 32768 : 0);
    W(P + 12) = LIFT.drop ? FREEFALL : JUMP;
    F(P + 76) = LIFT.drop ? 8 : 48;
    F(P + 84) = 21;
    return 2;
  }
  LIFT.body = body;
  LIFT.seated = 1;
  W(P + 12) = FREEFALL;
  W(P + 24) = W(P + 28) = 0;
  H(P + 44) = H(P + 48) = 0;
  H(P + 46) = LIFT.yaw;
  F(P + 60) = LIFT.x;
  F(P + 64) = LIFT.y;
  F(P + 68) = LIFT.z;
  W(P + 104) = LIFT.floor;
  F(P + 112) = LIFT.ground;
  for (int j = 72; j < 96; j += 4)
    W(P + j) = 0;
  W(body + 0x134) = 0;
  W(body + 0x9c) = 2;
  position(body, LIFT.x, LIFT.y, LIFT.z);
  H(body + 26) = H(body + 30) = 0;
  H(body + 28) = W(body + 0xd4) = W(body + 0xc8) = LIFT.yaw;
  u32 cam = W(P + 148);
  if (cam) {
    W(cam) = FREEFALL;
    for (int j = 0; j < 12; j += 4)
      W(cam + 4 + j) = W(P + 60 + j);
    H(cam + 18) = LIFT.yaw;
  }
  playHoop(slot, ctrl, 2, 0);
  if (LIFT.punch)
    LIFT.punch--;
  if ((H(ctrl + 18) & 0x4000) && !LIFT.punch) {
    LIFT.side = !LIFT.side;
    LIFT.punch = 12;
    for (int j = 0; j < 8; j++)
      LIFT.hit[j] = 0;
    sound(0x306e2080, body);
  }
  if (LIFT.punch >= 7 && LIFT.punch <= 10)
    strike(1+n);
  ((int (*)(u32, int))0x802509b8)(P, 0x8e);
  return 1;
}

// Draw the two bodies together even if the passenger simulated first.
static RIDING void shoulderSync(int slot) {
  int n=SEAT(1).passenger && (SEAT(1).carrier==slot || SEAT(1).passenger==slot+1);
  if (!LIFT.passenger || !LIFT.seated ||
      (slot != LIFT.carrier && !ON_TOP(slot)))
    return;
  if(LIFT.rear){rearSync(n,slot);return;}
  u32 r = LIFT.body, o = LIFT.obj;

  if (slot == LIFT.carrier) {
    LIFT.y = F(P + 64) + LIFT.height;
    LIFT.x = F(P + 60);
    LIFT.z = F(P + 68);
    LIFT.yaw = H(P + 46);
  }
  // Keep the rider's pelvis behind the neck and knees beside the face.
  static const short setback[] = {44, 34, 34, 36, 39, 35, 34,
                                  32, 31, 16, 0,  36, 38, 36, 34,34,34,34,34,34,34,34,34,34,34,34,38};
  float back = setback[LIFT.avatar]*.38f;
  u32 angle = (LIFT.yaw >> 4) * 4;
  u32 gear=0x80763f00u+64*LIFT.carrier;
  int mode=W(gear)==o ? B(gear+28) : 0;
  float height=LIFT.height+(mode==BIKE||mode==PLANE?39:mode==BOARD?14:0);
  int surface=mode==2?B(gear+29):0;
  if(surface==1){back=height; height=-12;}
  if(surface==2)height=-height;
  H(r+26)=surface?H(o+26):0;
  H(r+30)=surface?H(o+30):0;
  F(r + 32) = F(o + 32) - back * F(0x80386000u + angle);
  F(r + 36) = F(o + 36) + height;
  F(r + 40) = F(o + 40) - back * F(0x80387000u + angle);
  H(r + 28) = LIFT.yaw;
}
#undef LIFT
