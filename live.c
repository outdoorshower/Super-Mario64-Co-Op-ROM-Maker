// Physical ports 1 through 4 are bits 3 through 0. Slots are ordered by port.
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
#define BOX 0x807e5000u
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
#define PARTNER B(0x802ac595u)
#define SEEDED B(0x802ac596u)
static u8 first(u8 bits) {
  return bits & 8 ? 8 : bits & 4 ? 4 : bits & 2 ? 2 : bits & 1;
}
static u32 keys(u8 bit) {
  return bit ? W(BOX + (bit == 8 ? 8 : bit == 4 ? 12 : bit == 2 ? 16 : 20)) : 0;
}
// Install an unlock profile into the live working copy of File A on each boot.
// Leave the backup and other files intact. Preserve coin records.
static void unlock(void) {
  u32 file = 0x80207700u;
  if (SEEDED || H(file + 52) != 0x4441)
    return;
  W(file + 8) = 0x1f10ffcf;
  for (int i = 0; i < 15; i++)
    B(file + 12 + i) = i ? 255 : 127;
  for (int i = 15; i < 24; i++)
    B(file + 12 + i) = i == 18 ? 3 : i == 15 ? 129 : 1;
  int sum = 0;
  for (int i = 0; i < 54; i++)
    sum += B(file + i);
  H(file + 54) = sum;
  SEEDED = 1;
}
static void sync_body(u32 who) {
  u32 body = W(who + 0x88);
  for (int i = 0; i < 12; i += 4)
    W(body + 0x20 + i) = W(body + 0xa0 + i) = W(who + 0x3c + i);
}
void poll(void) {
  unlock();
  u32 report = W(BOX + 4);
  if (report >> 16 == 0xa504) {
    u8 mask = report & 15;
    if (mask != LAST) {
      LAST = mask;
      COUNT = 0;
    }
    if (COUNT < 3)
      COUNT++;
    if (COUNT == 3) {
      COUNT = 4;
      u8 lead = first(mask), other = first(mask ^ lead);
      if (lead != OWNER || other != PARTNER) {
        int promote = lead && PARTNER && lead == PARTNER;
        int demote = other && other == OWNER;
        if (promote || demote) {
          u8 temp = B(AV);
          B(AV) = B(AV + 1);
          B(AV + 1) = temp;
        }
        CHANGE = promote ? (other ? 4 : 2) : demote ? 3 : other ? 1 : 0;
        OWNER = lead;
        PARTNER = other;
        DUAL = other != 0;
      }
    }
    if (CHANGE && W(P + 0x9c) == PAD && W(Q + 0x88) && W(P + 0x88)) {
      if (CHANGE == 2 || CHANGE == 4) {
        follow(P, Q);
        sync_body(P);
      }
      if (CHANGE == 3) {
        follow(Q, P);
        *(volatile float *)(P + 0x3c) -= 165.0f;
        sync_body(P);
        sync_body(Q);
      } else if (CHANGE != 2) {
        follow(Q, P);
        *(volatile float *)(Q + 0x3c) += 165.0f;
        sync_body(Q);
      }
      CHANGE = 0;
    }
    route(0, keys(OWNER));
    route(1, keys(PARTNER));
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
