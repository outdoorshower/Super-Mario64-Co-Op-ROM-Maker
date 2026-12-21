typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
#define W(x) (*(volatile u32 *)(x))
#define H(x) (*(volatile u16 *)(x))
#define B(x) (*(volatile u8 *)(x))
#define F(x) (*(volatile float *)(x))
#define P 0x8033b170u
#define AV 0x80580004u
#define META(i) (0x805a8000u + 0x1000 * (i))
#define ACT W(P + 12)
#define VY F(P + 76)
#define SPEED F(P + 84)
#define YAW H(P + 46)

u32 icon(u8 id) {
  static const u32 icons[] = {0x02007000, 0x02007200, 0x02018a10,
                              0x807e7200, 0x805a4000, 0x805a4200};
  return icons[id < 6 ? id : 0];
}
static int model(u32 graph, int i) {
  u8 id = B(AV + i);
  H(graph + 30) = id >= 3 ? id - 1 : id;
  return 0;
}
int select1(int run, u32 graph) { return model(graph, 0); }
int select2(int run, u32 graph) { return model(graph, 1); }
int select3(int run, u32 graph) {
  return model(graph, graph >= 0x80520000 ? 3 : 2);
}

void unpose(u32 obj, int i) {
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
void moves(int i, u32 ctrl) {
  u32 a = META(i);
  int id = B(AV + i);
  if (CHAR != id || W(a) != W(P + 136)) {
    DASH = PHASE = LAST = 0;
    CHAR = id;
  }
  if (!(ACT & 0x800))
    USED = 0;
  if (id == 5 && !USED && jump(ACT) && (H(ctrl + 18) & 0x8000)) {
    USED = 1;
    action(0x03000881);
    VY = 44;
    H(ctrl + 18) &= ~0x8000;
    FX |= 0x10000;
  }
  if (id != 4)
    return;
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
  if (jump(act)) {
    int rising = VY > 0;
    if (id == 4) {
      if (rising && act != LAST && (act & 511) != 0x8c)
        VY += (VY + 4) * 0.148f;
      else if (VY > -90)
        VY -= rising ? 1.4f : 3.0f;
    } else if (id == 5) {
      if (act == BACK && act != LAST && rising)
        VY += 6;
      if (VY < 70)
        VY += 0.28f;
    }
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
static u32 frame(u32 obj, u32 a) {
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
  if (id == 3 && ACT == 0x0c400201) {
    u32 v = frame(obj, a);
    if (!v)
      return;
    float look = F(0x80386000u + ((PHASE % 128) * 128));
    ROT(3, 0) += (int)(look * 3150);
    ROT(3, 2) += (int)(wave * 630);
    ROT(15, 1) += (int)(wave * 2600);
    ROT(6, 0) += (int)(wave * 900);
    ROT(10, 0) -= (int)(wave * 900);
    H(v + 2) += (int)(wave * 8);
    W(obj + 0xf0) = (PHASE % 110) < 4;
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
void extras(u32 obj, int i) {
  u32 a = META(i);
  W(a) = obj;
  int id = B(AV + i);
  PHASE++;
  if (id >= 4) {
    jumpPhysics(id, a);
  }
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
    if (absolute(F(o + 164) - F(P + 64)) > 140)
      continue;
    if (pound ? (x * x + z * z > 340 * 340)
              : (x * sx + z * sz < -20 || x * sx + z * sz > 195 ||
                 absolute(x * sz - z * sx) > 105))
      continue;
    if (!wall(F(P + 60) + x * 0.5f, F(P + 64) + 65, F(P + 68) + z * 0.5f))
      W(o + 0x134) = pound ? 0xc004 : 0xc005;
  }
}

// A short-lived, noninteractive star ring also works in the extra slots,
// whose native particle returns are not forwarded by the two-player base.
#define RING 0x805ac000u
#define STAMP 0x57415249u
void starRing(void) {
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
