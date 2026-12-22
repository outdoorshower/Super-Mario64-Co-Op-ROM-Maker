// One black-shirt player and one shoulder seat, independent of Yoshi.
// The court reset clears this page when controllers move to different slots.
typedef struct {
  u32 passenger, carrier, obj, body, area, yaw, floor, tick;
  float x, y, z, ground, height;
  u32 punch, side, hit[8], seated, drop, avatar;
} Shoulders;
#define LIFT (*(volatile Shoulders *)0x805e4900u)
#define ON_TOP(i) (LIFT.passenger == (u32)(i) + 1)
