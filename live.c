// Port 1 is mask bit 1. Port 2 is bit 0. Keep the lead until it leaves.
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
#define W(x) (*(volatile u32 *)(x))
#define H(x) (*(volatile u16 *)(x))
#define B(x) (*(volatile u8 *)(x))
#define P 0x8033b170u
#define Q 0x807ff100u
#define PAD 0x8033af90u
#define AV 0x8025b5dcu
#define BOX 0x8025b570u
#define DUAL B(0x802ac590u)
#define OWNER B(0x802ac591u)
#define LAST B(0x802ac592u)
#define COUNT B(0x802ac593u)
#define CHANGE B(0x802ac594u)
static void route(int slot, u32 input) {
  u32 dst = W(PAD + 28 * slot + 24);
  if (dst) {
    H(dst) = input >> 16;
    H(dst + 2) = input;
    B(dst + 4) = 0;
  }
}
// Transfer spatial state without copying object ownership, inventory or camera
// pointers.
static void follow(u32 dst, u32 src) {
  for (int i = 0x2c; i < 0x58; i += 4)
    W(dst + i) = W(src + i);
  W(dst + 0x68) = W(src + 0x68);
  W(dst + 0x70) = W(src + 0x70);
  W(dst + 0x74) = W(src + 0x74);
  W(dst + 0xc) = 0x0100088c; // freefall resolves onto the current floor
  W(dst + 0x14) = W(dst + 0x18) = W(dst + 0x1c) = 0;
  W(dst + 0x78) = W(dst + 0x7c) = W(dst + 0x80) = 0;
}
void poll(void) {
  u32 report = W(BOX + 4);
  if (report >> 16 == 0xa501) {
    u8 mask = report & 3;
    if (mask != LAST) {
      LAST = mask;
      COUNT = 0;
    }
    if (COUNT < 3)
      COUNT++;
    if (COUNT == 3) {
      COUNT = 4;
      if (mask && !(mask & OWNER)) {
        if (DUAL && OWNER)
          CHANGE = 2;
        OWNER = mask & 2 ? 2 : 1;
      }
      if (mask == 3 && !DUAL && !CHANGE)
        CHANGE = 1;
      if (!mask && DUAL)
        CHANGE = 0;
      DUAL = mask == 3;
    }
    if (W(P + 0x9c) == PAD && W(Q + 0x88) && W(P + 0x88)) {
      if (CHANGE) {
        if (CHANGE == 2) {
          u8 old = B(AV);
          B(AV) = B(AV + 1);
          B(AV + 1) = old;
          follow(P, Q);
        } else {
          follow(Q, P);
          *(volatile float *)(Q + 0x3c) += 165.0f;
        }
        u32 who = CHANGE == 2 ? P : Q;
        u32 body = W(who + 0x88);
        for (int i = 0; i < 12; i += 4)
          W(body + 0x20 + i) = W(body + 0xa0 + i) = W(who + 0x3c + i);
        CHANGE = 0;
      }
    }
    u32 a = W(BOX + 8), b = W(BOX + 12);
    route(0, OWNER == 1 ? b : a);
    route(1, DUAL ? (OWNER == 1 ? a : b) : 0);
  }
  ((void (*)(void))0x80248498)();
}
int step(void) {
  u32 obj = W(0x80361160);
  int second = W(P + 0x9c) == PAD + 28;
  // Allow animation initialization on the first update before parking the
  // partner.
  if (second && !DUAL && W(obj + 0x40)) {
    H(obj + 2) |= 0x10;
    W(obj + 0x9c) = 0xffffffff;
    W(obj + 0x134) = 0;
    for (int i = 0; i < 12; i += 4)
      W(P + 0x3c + i) = W(Q + 0x3c + i);
    *(volatile float *)(P + 0x3c) += 120.0f;
    for (int i = 0; i < 12; i += 4)
      W(obj + 0xa0 + i) = W(P + 0x3c + i);
    return 0;
  }
  if (second && W(obj + 0x9c) == 0xffffffff) {
    W(obj + 0x9c) = 3;
    H(obj + 2) &= ~0x10;
  }
  return ((int (*)(void))0x80254830)();
}
