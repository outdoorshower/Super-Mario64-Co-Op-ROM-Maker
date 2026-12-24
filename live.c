// Physical ports 1 through 4 are bits 3 through 0. Slots are ordered by port.
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
#define W(x) (*(volatile u32 *)(x))
#define H(x) (*(volatile u16 *)(x))
#define B(x) (*(volatile u8 *)(x))
#include "shoulders.h"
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
static u32 rawKeys(u8 bit) {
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
#define SLOTS 0x80580000u
#define YG 0x80570000u
#define YS 0x80540000u
#define YOK W(0x80570ffcu)
#define VALID 0x594f5348u
#define F(a) (*(volatile float *)(a))
static void copy(u32 dst, u32 src, int count) {
  for (int i = 0; i < count; i += 4)
    W(dst + i) = W(src + i);
}
static u32 state(int i) {
  return i == 0 ? P : i == 1 ? Q : i == 2 ? 0x80500000 : 0x80520000;
}
#include "rally.inc"
static u32 keys(u8 bit) {
  u32 input=rawKeys(bit);
  if((input&CHORD)==CHORD)return input&~CHORD;
  return (LOOK_HELD&bit)&&YOK==VALID&&B(0x805a45ff)?input&~0x04000000u:input;
}
// Cache the castle actor on first arrival. Relocate graphics and animation
// references so the next area's segment 5 can be loaded independently.
static void getYoshi(void) {
  if (YOK == VALID)
    return;
  u32 src = W(0x80344428 + 20), seg = W(0x8033b414);
  if (seg >= 0x300000)
    return;
  if (src < 0x80080000 || src >= 0x80300000 || (src & 3) ||
      W(src + 0x68) != 0x050226f0) {
    src = 0;
    for (u32 obj = 0x8033d488; obj <= 0x8034bae8; obj += 0x260) {
      u32 node = W(obj + 20);
      if (node >= 0x80080000 && node < 0x80300000 && !(node & 3) &&
          W(node + 0x68) == 0x050226f0) {
        src = node;
        break;
      }
    }
    if (!src)
      return;
  }
  seg |= 0x80000000;
  if (W(seg + 0x241e8) != 0x0502348c)
    return;
  for (int i = 0x18000; i < 0x24200; i += 4) {
    u32 w = W(seg + i);
    if (w >= 0x05018000 && w < 0x05024200)
      w = (w & 0xffffff) + 0x540000;
    W(YS + i) = w;
  }
  for (int i = 0; i < 0x600; i += 4) {
    u32 w = W(src + i);
    if (w >= src && w < src + 0x600)
      w = YG + (w - src);
    if (w >= 0x05018000 && w < 0x05024200)
      w = (w & 0xffffff) + 0x540000;
    W(YG + i) = w;
  }
  YOK = VALID;
}
// Snapshot every outgoing player before moving survivors to lower HUD slots.
extern void resetPickup(void);
static void __attribute__((section(".selector"),noinline,minsize)) layout(u8 mask) {
  GUIDE=0; W(SLOTS+0x810)=0;
  for(int k=0;k<4;k++) W(0x80763f00u+64*k)=0;
  resetPickup(); // Ignore an in-flight tongue when ports change.
  W(0x80594100) = 0; // Drop the passenger before controller slots move.
  W(0x8071f42c)=0; // Free the rooftop saddle when ports move.
  W(0x8071f500)=0; // Release the tail before slot migration.
  u8 bits[4], ids[4], looks[4]={0}, rest = mask;
  u32 used=0;
  for (u32 p=0x8064e600;p<0x8064e700;p+=4) W(p)=0;
  for (int i = 0; i < 4; i++) {
    bits[i] = first(rest);
    rest ^= bits[i];
    ids[i] = 255;
    if (i == 0 && !B(SLOTS))
      B(SLOTS + 4) = B(AV);
    if (W(P + 0x88))
      copy(SLOTS + 0x100 + i * 256, state(i), 0x88);
  }
  for (int i = 0; i < 4; i++) {
    if (!bits[i] && i)
      continue;
    for (int j = 0; j < 4; j++)
      if ((bits[i] && B(SLOTS + j) == bits[i]) ||
          (!i && (!mask || !B(SLOTS)) && !j)) {
        ids[i] = B(SLOTS + 4 + j);
        looks[i]=B(SLOTS+0x814+j);
        used |= 1 << ids[i];
        if (i != j && W(P + 0x88) && W(state(i) + 0x88)) {
          follow(state(i), SLOTS + 0x100 + j * 256);
          sync_body(state(i));
        }
        break;
      }
  }
  if(!(used&(1u<<12)))B(0x8071f48c)=0;
  if(!(used&(1u<<26)))B(0x8071f49a)=0;
  for (int i = 0; i < 4; i++) {
    if (ids[i] == 255) {
      int id = 0;
      while (used & (1 << id))
        id++;
      used |= 1 << id;
      ids[i] = id;
      if (bits[i] && W(P + 0x88) && W(state(i) + 0x88)) {
        if (i)
          follow(state(i), P);
        F(state(i) + 0x3c) += i == 0   ? -165
                              : i == 1 ? 165
                              : i == 2 ? -165
                                       : 330;
        sync_body(state(i));
      }
    }
    B(SLOTS+0x814+i)=looks[i];
    B(SLOTS + i) = bits[i];
    B(SLOTS + i + 4) = ids[i];
  }
  B(AV) = ids[0];
  B(AV + 1) = ids[1];
  OWNER = bits[0];
  PARTNER = bits[1];
  DUAL = bits[1] != 0;
}
static int __attribute__((section(".net"),noinline)) roster(int i){
  int id=B(SLOTS+4+i),k=B(SLOTS+0x814+i);
  return id==12&&k>=2&&k<=5?(k==5?27:k+26):id;
}
static void __attribute__((section(".selector"),noinline,minsize)) choose(int i, u32 buttons) {
  if (W(0x8064e614u+64*i) || ON_TOP(i) || (W(0x80594100) && W(0x80594108) == i + 1))
    return; // A dismounts before a passenger can change character.

  // The four shared rigs use Lia physics, with a separate identity per port.
  static const u8 order[]={0,2,3,6,7,9,13,10,11,12,26,27,28,29,30,15,16,20};
  static const u8 bros[]={2,1,4,5};
  int old=B(SLOTS+4+i),full=YOK==VALID && B(0x805a45ff);
  int down=full&&((buttons&0x400)||(LOOK_TAP&B(SLOTS+i)));
  B(SLOTS+0x80c+i)=down&&old==6;
  if(down && old==6)B(0x8071f486u)^=1;
  if((down&&old==6)||(!down&&!(buttons&0x300)))return;
  int root=full?roster(i):old;
  if(full){
    if(root==1||root==4||root==5)root=2;
    if(root==14)root=13;
    if(root==8)root=15;
    if(root>=21&&root<=25)root=10;
    if(root>=16&&root<20)root=16;
  }
  int n=full?sizeof(order):YOK==VALID?6:3;
  int k=0;
  while(k<n && (full?order[k]:k)!=root)k++;
  if(k==n)return;
  unsigned used=0;
  for(int j=0;j<4;j++)if(j!=i&&(!j||B(SLOTS+j)))used|=1u<<roster(j);
  for(int step=0;step<n;step++){
    if(!down)k=(k+(buttons&0x100?1:n-1))%n;
    int a=full?order[k]:k;
    int size=!full?1:a==2||a==16?4:a==10?6:a==13||a==15?2:1;
    if(down&&size==1){
      if(a<27){extern void changeLook(int);changeLook(old);}
      return;
    }
    int start=down?(a==2?(old==2?1:old==1?2:old==4?3:0):a==10?(old==10?1:old-19):a==15?old==15:old-a+1):0;
    for(int j=0;j<size;j++){
      int off=(start+j)%size;
      int id=full&&a==2?bros[off]:a==10&&off?20+off:a==15&&off?8:a+off;
      if(used&(1u<<id))continue;
      B(SLOTS+0x814+i)=id>=27?(id==27?5:id-26):0;
      if(id>=27)id=12;
      if(down&&W(0x80763f10u+i*64)==old)W(0x80763f10u+i*64)=id;
      if(old!=id && old<27)B(0x8071f480u+old)=0;
      if(old!=id && id>=16 && id<=19){
        static const unsigned char greeting[]={46,47,62,48};
        u32 obj=W(state(i)+136);
        if(obj)((void(*)(u32,u32))0x8025b4cc)(0x24008081u|(greeting[id-16]<<16),obj+84);
      }
      B(SLOTS+4+i)=id;
      if(i<2)B(AV+i)=id;
      return;
    }
    if(down)return;
  }
}
extern void unpose(u32 obj, int i);
extern void extras(u32 obj, int i);
static void before(u32 obj, int i) {
  unpose(obj, i);
  u32 info = SLOTS + 0x600 + 64 * i;
  if (W(info) == obj && W(obj + 20) == YG) {
    W(obj + 20) = W(info + 4);
    copy(obj + 0x38, info + 8, 24);
    copy(obj + 44, info + 40, 12);
  }
  W(info) = 0;
}
extern void yoshiPose(u32 obj, u32 info);
static void pose(u32 obj, int i, u32 ctrl) {
  if (i >= 2 && B(SLOTS + i + 4) == 0) {
    if (!(W(P + 12) & 0x800))
      B(SLOTS + 0x800 + i) = 0;
    if ((W(P + 12) & 0x800) && (H(ctrl + 16) & 0x8000) && F(P + 0x4c) < -2 &&
        B(SLOTS + 0x800 + i) < 48) {
      B(SLOTS + 0x800 + i)++;
      F(P + 0x4c) = -2;
    }
  }
  if (B(SLOTS + i + 4) != 3 || YOK != VALID)
    return;
  u32 info = SLOTS + 0x600 + 64 * i;
  W(info) = obj;
  W(info + 4) = W(obj + 20);
  copy(info + 8, obj + 0x38, 24);
  copy(info + 40, obj + 44, 12);
  W(obj + 20) = YG;
  u32 act = W(P + 12);
  int air = (act & 0x800) && !ON_TOP(i);
  // A noisy stick must not make a stationary character march in place.
  int moving = (act == 0x04000440 || act == 0x04008448) &&
               (F(P + 84) > 1 || F(P + 84) < -1);
  if (!air)
    B(info + 32) = 0;
  int stomp = W(P + 12) == 0x008008a9;
  int impact = W(P + 12) == 0x0080023c;
  if (!stomp && air && F(P + 0x4c) < 0 && H(ctrl + 16) & 0x8000 && B(info + 32) < 14) {
    B(info + 32)++;
    F(P + 0x4c) = B(info + 32) < 4 ? -2 : 8;
  }
  // The six-frame takeoff clip should never loop like the walk cycle.
  // Keep fluttering through the short upward intervals between boosts.
  int flutter = air && (H(ctrl + 16) & 0x8000) && B(info + 32) &&
                (B(info + 32) < 14 || F(P + 76) > 0);
  int mode = stomp || impact ? 4 : flutter ? 3 : air ? 2 : moving ? 1 : 0;
  int a = mode == 3 ? 1 : mode < 3 ? mode : 0;
  u32 anim = 0x80000000u | W(YS + 0x241e8 + a * 4);
  W(obj + 0x38) = 0;
  W(obj + 0x3c) = anim;
  u16 t = mode == 2 && B(info + 37) == 3 ? 5 : 0;
  if (mode == B(info + 37)) {
    t = H(info + 34);
    if (mode == 2) {
      if (F(P + 76) > 0 && t < 5)
        t++;
      if (F(P + 76) <= 0 && t > 1)
        t--;
    } else if (a == 1) {
      t += flutter ? 2 : 1;
    }
  }
  B(info + 37) = mode;
  if (!impact)
    B(info + 36) = 0;
  yoshiPose(obj, info);
  if (stomp || impact) {
    t = 0;
    H(obj + 0x1a) = 0;
    H(obj + 0x1e) = 0;
    if (stomp && !H(P + 0x18))
      H(obj + 0x1c) += H(P + 0x1a) * 4096;
    if (impact && B(info + 36) < 5) {
      float squash = (5 - B(info + 36)++) * 0.045f;
      F(obj + 48) *= 1 - squash;
      F(obj + 44) *= 1 + squash * 0.5f;
      F(obj + 52) *= 1 + squash * 0.5f;
    }
  }
  if (t >= H(anim + 8))
    t -= H(anim + 8);
  H(info + 34) = t;
  H(obj + 0x40) = t;
  W(obj + 0x44) = t << 16;
  W(obj + 0x48) = 0;
}

extern void shoulderPose(u32,int);
extern void alignSeat(int slot);
extern void prepare(int,u32);
extern void winterPose(int,u32);
extern void finishPose(int,u32);
static void after(u32 obj, int i, u32 ctrl) {
  pose(obj, i, ctrl);
  extras(obj, i);
  shoulderPose(obj,i);
  alignSeat(i);
  finishPose(i,obj);
  winterPose(i,obj);
  extern void itemPose(int,u32);itemPose(i,obj);
}

extern void starRing(void);
extern void tickShots(void);
extern void yoshiInput(u32 ctrl, u32 body, int slot);
void poll(void) {
  // Expansion memory is not guaranteed to be cleared on a soft reset.
  if (!B(0x802ac597u)) {
    for (u32 a = SLOTS; a < SLOTS + 0x818; a += 4)
      W(a) = 0;
    W(state(2) + 0x88) = W(state(3) + 0x88) = 0;
    W(0x8050f000) = W(0x8052f000) = 0;
    YOK = 0;
    SEAT(0).passenger = SEAT(1).passenger = 0;
    for (u32 a = 0x80594000; a < 0x80594200; a += 4)
      W(a) = 0;
    ((void (*)(u32,u32,u32))0x80278504)(0x80540000,0xd28000,0xd40000);
    ((void (*)(u32, u32, u32))0x80278504)(0x80590000, 0xa00000, 0xa04000);
    ((void (*)(u32, u32, u32))0x80278504)(0x805a0000, 0xa10000, 0xa50000);
    ((void (*)(u32,u32,u32))0x80278504)(0x80602000,0xce0000,0xcee000);
    ((void (*)(u32, u32, u32))0x80278504)(0x805e0000, 0xa80000, 0xaa0000);
    ((void (*)(u32, u32, u32))0x80278504)(0x80571000, 0xaa0000, 0xaaf000);
    ((void (*)(u32, u32, u32))0x80278504)(0x80610000, 0xab0000, 0xae0000);
    ((void (*)(u32,u32,u32))0x80278504)(0x80640000,0xb60000,0xb80000);
    ((void (*)(u32,u32,u32))0x80278504)(0x80760000,0xbb0000,0xc10000);
    ((void (*)(u32,u32,u32))0x80278504)(0x807c2000,0xc20000,0xc2e000);
    ((void (*)(u32,u32,u32))0x80278504)(0x806e0000,0xc30000,0xcb0000);
    ((void (*)(u32,u32,u32))0x80278504)(0x80581000,0xcb0000,0xcbf000);
    B(0x802ac597u) = 1;
  }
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
      layout(mask);
    }
    doors();
    gather();
    extern u32 partyKeys(u32,u32);
    route(0, partyKeys(keys(OWNER),mask));
    route(1, keys(PARTNER));
  } else if(!COUNT){layout(8);COUNT=4;}
  ((void (*)(void))0x80248498)();
}
// Multiplayer action hooks can overwrite registers preserved by the C ABI.
__asm__(".set noreorder\n"
        ".globl safeAction\n"
        "safeAction:\n"
        "addiu $sp,$sp,-56\n"
        "sw $ra,52($sp)\n"
        "sw $16,16($sp)\nsw $17,20($sp)\nsw $18,24($sp)\nsw $19,28($sp)\n"
        "sw $20,32($sp)\nsw $21,36($sp)\nsw $22,40($sp)\nsw $23,44($sp)\nsw "
        "$30,48($sp)\n"
        "lui $25,0x8025\nori $25,$25,0x4830\njalr $25\nnop\n"
        "lw $16,16($sp)\nlw $17,20($sp)\nlw $18,24($sp)\nlw $19,28($sp)\n"
        "lw $20,32($sp)\nlw $21,36($sp)\nlw $22,40($sp)\nlw $23,44($sp)\nlw "
        "$30,48($sp)\n"
        "lw $ra,52($sp)\njr $ra\naddiu $sp,$sp,56\n.set reorder\n");
extern int rideAction(u32 ctrl, u32 body, int slot);
#define X bank
#define ACTIVE B(X + 0xf000)
#define BODY (X + 0x200)
#define CTRL (X + 0x500)
#define GRAPH (X + 0x600)
#define TEMP (X + 0x800)
extern int select3(int run, u32 graph);
static void init3(u32 obj, u32 bank, u32 anchor) {
  copy(X, P, 0xc0);
  H(X + 0xa8) = 0;
  copy(BODY, obj, 0x260);
  W(BODY + 0x3c) = 0;
  W(BODY + 0x38) = 0xffff00bd;
  W(BODY + 0x50) = 0;
  W(BODY + 0x68) = BODY;
  W(BODY + 0x9c) = 0;
  W(BODY + 0x70) = W(BODY + 0x134) = 0;
  H(BODY + 0x76) = 0;
  H(BODY + 0x74) = 0;
  W(BODY + 0x78) = 0;
  W(X + 0x88) = BODY;
  W(X + 0x9c) = CTRL;
  W(X + 0x98) = X + 0x540;
  W(X + 0x90) = W(P + 0x90);
  W(X + 0x94) = X + 0x580;
  copy(X + 0x580, W(P + 0x94), 64);
  copy(X + 0x540, W(P + 0x98), 32);
  for (int i = 0; i < 28; i += 4)
    W(CTRL + i) = 0;
  u32 geo = W(obj + 20);
  if (geo == YG)
    geo = W(SLOTS + 0x604);
  copy(GRAPH, geo, 0x74);
  for (int i = 0; i < 0x74; i += 4) {
    u32 w = W(GRAPH + i);
    if (w >= geo && w < geo + 0x74)
      W(GRAPH + i) = GRAPH + (w - geo);
  }
  W(GRAPH + 0x54 + 20) = (u32)select3;
  W(BODY + 20) = GRAPH;
  B(X + 0x700) = 2;
  W(X + 0x704) = 0;
  W(X + 0x708) = obj;
  follow(X, P);
  F(X + 0x3c) += bank == 0x80500000u ? -165 : 330;
  sync_body(X);
  u32 next = W(anchor + 8);
  W(BODY + 4) = anchor;
  W(BODY + 8) = next;
  W(next + 4) = BODY;
  W(anchor + 8) = BODY;
  ACTIVE = 1;
}
static void __attribute__((noinline)) simulate(u32 obj, u32 bank, u32 anchor,
                                               int fourth) {
  int yvalid = YOK == VALID;
  u8 third = B(SLOTS + 2) | B(SLOTS + 3);
  if (fourth)
    third ^= first(third);
  if ((fourth && !yvalid) || !third || !DUAL || W(BOX + 4) >> 16 != 0xa504) {
    if (ACTIVE && W(anchor + 8) == BODY) {
      W(anchor + 8) = W(BODY + 8);
      W(W(BODY + 8) + 4) = anchor;
    }
    ACTIVE = 0;
    return;
  }
  if (!ACTIVE || W(anchor + 8) != BODY) {
    W(SLOTS + 0x600 + (fourth ? 192 : 128)) = 0;
    init3(obj, bank, anchor);
  }
  int slot = fourth ? 3 : 2;
  before(BODY, slot);
  u32 input = keys(first(third));
  H(CTRL) = ((input >> 8) & 255) << 8;
  H(CTRL + 2) = (input & 255) << 8;
  H(CTRL + 18) = (input >> 16) & ~H(CTRL + 16);
  H(CTRL + 16) = input >> 16;
  ((void (*)(u32))0x80248304)(CTRL);
  choose(slot, H(CTRL + 18));
  B(X + 0x700) = B(SLOTS + 4 + slot);
  copy(TEMP, P, 0xc0);
  copy(P, X, 0xc0);
  H(P + 0xa8) = H(TEMP + 0xa8); // Coins belong to the level.
  u32 anim = W(0x8033b088), id = W(0x8033b084), player = W(0x80361158);
  u8 main = B(AV);
  B(AV) = B(X + 0x700);
  W(0x8033b084) = W(X + 0x704);
  W(0x8033b088) = X + 0x10000;
  W(0x80361160) = W(0x80361158) = BODY;
  H(P + 0xae) = 0x880;
  prepare(slot,CTRL);
  yoshiInput(CTRL, BODY, slot);
  rideAction(CTRL, BODY, slot);
  sync_body(P);
  after(BODY, slot, CTRL);
  W(X + 0x704) = W(0x8033b084);
  W(0x8033b084) = id;
  W(0x8033b088) = anim;
  W(0x80361158) = player;
  W(0x80361160) = obj;
  B(AV) = main;
  copy(X, P, 0xc0);
  H(X + 0xa8) = 0;
  H(TEMP + 0xa8) = H(P + 0xa8);
  copy(P, TEMP, 0xc0);
  if (fourth) {
    for (int i = 0; i < 12; i += 4)
      F(0x8033c524u + i) = (3 * F(0x8033c524u + i) + F(X + 0x3c + i)) * 0.25f;
  } else
    for (int i = 0; i < 12; i += 4)
      F(0x8033c524u + i) =
          (F(P + 0x3c + i) + F(Q + 0x3c + i) + F(X + 0x3c + i)) / 3.0f;
  float reach = F(0x8032df4c);
  for (int i = 0; i < 12; i += 4) {
    float delta = F(X + 0x3c + i) - F(0x8033c524u + i);
    if (delta < 0)
      delta = -delta;
    if (delta * 2 + 800 > reach)
      reach = delta * 2 + 800;
  }
  F(0x8032df4c) = reach;
}
static void extra(u32 obj) {
  if (!(LAST & ~(OWNER | PARTNER)) && B(0x8052f000)) {
    simulate(obj, 0x80520000, 0x80500200, 1);
  }
  simulate(obj, 0x80500000, obj, 0);
  if (B(0x8050f000))
    simulate(obj, 0x80520000, 0x80500200, 1);
}
#undef X
#define X 0x80500000u
extern u32 icon(u8 id);
void faces(int x, int y) {
  void (*draw)(int, int, u32) = (void *)0x802e2cf0;
  draw(x, y, icon(B(AV)));
  if (ACTIVE)
    draw(22, 210, icon(B(X + 0x700)));
  if (B(0x8052f000))
    draw(242, 210, icon(B(SLOTS + 7)));
}
extern void showCount(void);
// Both native life calls select the column from the currently swapped
// controller bank. Always select its row from that same column.
void lifeDigits(int x, int y, u32 str, int value) {
  int right=DUAL && x>160;
  ((void (*)(int,int,u32,int))0x802d62d8)(right?274:54,right?209:191,str,value);
}
void health(int x, int y, u32 str, int value) {
  void (*num)(int, int, u32, int) = (void *)0x802d62d8;
  lifeDigits(x, y, str, value);
  showCount();
  if (ACTIVE) {
    ((void (*)(int, int, u32))0x802d6554)(38, 14, 0x80338384);
    num(54, 14, str, 8);
    if (B(0x8052f000)) {
      ((void (*)(int, int, u32))0x802d6554)(258, 14, 0x80338384);
      num(274, 14, str, 8);
    }
  }
}
void right(int x, int y) {
  ((void (*)(int, int, u32))0x802e2cf0)(242, y, icon(B(AV + 1)));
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
  // A level change can clear the active animation buffer while leaving
  // its ROM address cached. A cache hit would then give the renderer a
  // zero-length index table (observed on the death exit, action 0x1928).
  // Invalidate just that entry before the engine selects the next pose.
  u32 buffer = W(0x8033b088);
  if (buffer >= 0x80000000u && buffer <= 0x807fffecu && !(buffer & 3) &&
      (!W(buffer + 12) || !W(buffer + 16)))
    W(0x8033b084) = 0;
  getYoshi();
  before(obj, second);
  choose(second, H(W(P + 0x9c) + 18));
  prepare(second,W(P+0x9c));
  yoshiInput(W(P + 0x9c), obj, second);
  int r = rideAction(W(P + 0x9c), obj, second);
  after(obj, second, W(P + 0x9c));
  if (!second) {
    // Add framing margin before the normal camera applies its base distance.
    if (DUAL)
      F(0x8032df4c) *= 1.30f;
    extern void cannonView(void);cannonView();
    extra(obj);
    tickShots();
    starRing();
  }
  return r;
}
