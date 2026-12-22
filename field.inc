// The simulation temporarily puts each player's state at P. Apply pushes
// only on the recipient's own turn, including the slot before the caster.
typedef struct {
  u32 owner, slot, area, tick;
  float x, y, z;
  u32 hits, shoves;
} Field;
#define FIELD (*(volatile Field *)0x8064e200u)
extern int wall(float, float, float), target(u32);
static int inside(float x, float y, float z) {
  float dx = x - FIELD.x, dz = z - FIELD.z, dy = y - FIELD.y;
  return dy > -120 && dy < 176 && dx * dx + dz * dz < 178 * 178 &&
         !wall(FIELD.x + dx * .5f, FIELD.y + 55, FIELD.z + dz * .5f);
}
static void field(int i, u32 ctrl, volatile View *v) {
  u32 body = W(P + 136);
  u16 held = H(ctrl + 16), tap = H(ctrl + 18);
  unsigned a = ACT & 511;
  int wet = swim();
  int crouch = (a == 0x20 || a == 0x21 || a == 0x22 || a == 0x48 || a == 1 ||
                a == 0x40 || a == 0x42);
  int allowed =
      v->id == SWIMMER && !W(P + 124) && !W(P + 132) && H(P + 174) >= 0x100;
  int ground = allowed && crouch && (held & 0x2010) && (held & 0x4000);
  int burst = wet && v->id == SWIMMER && WATER(i).tap;
  int cast = ground || (allowed && wet && ((held & 0x10) || burst));
  if (v->shield)
    v->shield--;
  if (!allowed || (!wet && !crouch))
    v->shield = 0;
  if (cast) {
    if (!v->shield)
      ((void (*)(u32, u32))0x8031eb00)(0x04568081, body + 84);
    if (ground || wet) H(ctrl + 18) &= ~0x4000;
    if (burst) ((void (*)(u32,u32,u32))0x8031eb08)(0x241d8081, body+84, 0x80332f44u);
    if (ground || burst) v->shield=12;
    else if (v->shield < 2) v->shield=2;
  }
  if (v->shield) {
    FIELD.owner = body;
    FIELD.slot = i;
    FIELD.area = W(P + 144);
    FIELD.tick = FRAME;
    FIELD.x = F(P + 60);
    FIELD.y = F(P + 64);
    FIELD.z = F(P + 68);
    if (!(FRAME & 1) || (cast && (tap & 0x4010)))
      for (u32 o = 0x8033d488u; o < 0x80360e88u; o += 0x260)
        if (target(o) && !W(o + 0x134) &&
            inside(F(o + 160), F(o + 164), F(o + 168))) {
          W(o + 0x134) = 0xc004;
          FIELD.hits++;
        }
    return;
  }
  if (FIELD.owner == body)
    FIELD.owner = 0;
  if (!FIELD.owner || FRAME - FIELD.tick > 1 || FIELD.slot >= 4 ||
      B(AV + FIELD.slot) != SWIMMER || FIELD.area != W(P + 144) || W(P + 124) ||
      W(P + 132) || H(P + 174) < 0x100 || (!wet && (ACT & 0x1c0) >= 0xc0) ||
      (v->pushed && FRAME - v->pushed < 18) ||
      !inside(F(P + 60), F(P + 64), F(P + 68)))
    return;
  u16 angle = ((u16 (*)(float, float))0x8037a9a8)(F(P + 68) - FIELD.z,
                                                  F(P + 60) - FIELD.x);
  v->pushed = FRAME;
  FIELD.shoves++;
  if (wet) {
    v->wave = angle;
    return;
  }
  ((int (*)(u32, u32, u32))0x80252cf4)(P, 0x0100088c, 0);
  H(P + 46) = H(P + 56) = angle;
  F(P + 84) = 30;
  F(P + 76) = 21;
  F(P + 72) = F(P + 88) = 30 * sn(angle);
  F(P + 80) = F(P + 92) = 30 * cs(angle);
}
