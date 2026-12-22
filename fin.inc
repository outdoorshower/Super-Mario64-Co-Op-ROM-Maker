// One return path per controller. Discard paths on area and roster changes.
typedef struct {
  u32 area, age, kick, wind, hits;
  float x, y, z, dx, dz;
} Fin;
#define FIN(i) (*(volatile Fin *)(0x8064e400u + 64 * (i)))
#define REEF_KICK 0x018008acu
static void strike(volatile Fin *f, float x, float y, float z, float radius) {
  for (u32 o = 0x8033d488u; o < 0x80360e88u; o += 0x260) {
    if (!target(o) || W(o + 0x134))
      continue;
    float dx = F(o + 160) - x, dy = F(o + 164) - y, dz = F(o + 168) - z;
    if (dy > -112 && dy < 64 && dx * dx + dz * dz < radius * radius &&
        !wall(x + dx * .5f, y, z + dz * .5f)) {
      W(o + 0x134) = 0xc004;
      f->hits++;
    }
  }
}

static void attackReef(int i, volatile View *v) {
  volatile Fin *f = &FIN(i);
  if (!v->last || f->area != W(P + 144) || H(P + 174) < 0x100 ||
      W(P + 124) || W(P + 132) || (ACT & 0x2000)) {
    f->area = W(P + 144);
    f->age = f->kick = f->wind = 0;
    if (H(P + 174) < 0x100 || W(P + 124) || W(P + 132) || (ACT & 0x2000))
      return;
  }
  float x = F(P + 60), y = F(P + 64) + 77, z = F(P + 68);
  u16 yaw = H(P + 46);
  float dx = sn(yaw), dz = cs(yaw);
  if (ACT == 0x01000883 && F(P + 76) <= 0 && !f->kick) {
    ((int (*)(u32, u32, u32))0x80252cf4)(P, REEF_KICK, 0);
    f->kick = 1;
    ((void (*)(u32,u32,u32))0x8031eb08)(0x24188081, v->body+84, 0x80332f44u);
    F(P + 84) = 47;
    F(P + 76) = -12;
    F(P + 72) = F(P + 88) = dx * 47;
    F(P + 80) = F(P + 92) = dz * 47;
  }
  if (ACT != REEF_KICK)
    f->kick = 0;
  if (f->kick && f->kick <= 12) {
    if (!wall(x + dx * 40, y, z + dz * 40))
      strike(f, x + dx * 46, y - 25, z + dz * 46, 90);
    f->kick++;
  }
  int punch = ACT == 0x00800380 || ACT == 0x00800457;
  if (punch && (ACT != v->last || v->timer == 1) && !f->wind && !f->age && !v->shield)
    f->wind = 4;
  if (!punch || v->shield)
    f->wind = 0;
  if (f->wind && !--f->wind) {
    f->x = x + dz * 32;
    f->y = y;
    f->z = z - dx * 32;
    f->dx = dx;
    f->dz = dz;
    f->age = 1;
    ((void (*)(u32, u32, u32))0x8031eb08)(0x241b8081, v->body + 84, 0x80332f44u);
  }
  if (!f->age)
    return;
  unsigned t = f->age;
  if (t <= 13) {
    float speed = 49 - t * 2, curve = 2 + t * .6f;
    float nx = f->x + f->dx * speed + f->dz * curve;
    float nz = f->z + f->dz * speed - f->dx * curve;
    if (wall(nx, f->y, nz))
      f->age = 14;
    else {
      f->x = nx;
      f->z = nz;
      f->age++;
    }
  } else {
    if (t >= 27) {
      f->age = 0;
      return;
    }
    float step = 1.f / (28 - t);
    f->x += (x + dz * 32 - f->x) * step + f->dz * (20.f - t);
    f->z += (z - dx * 32 - f->z) * step - f->dx * (20.f - t);
    f->y += (y - f->y) * step;
    f->age++;
  }
  if (!wall(f->x, f->y, f->z))
    strike(f, f->x, f->y, f->z, 74);
}
