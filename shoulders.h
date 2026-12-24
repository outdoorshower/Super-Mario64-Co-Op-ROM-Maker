// Two shared passenger records for shoulder and motorcycle rides. No nested carries.
// The court reset clears this page when controllers move to different slots.
typedef struct {
  u32 passenger, carrier, obj, body, area, yaw, floor, tick;
  float x, y, z, ground, height;
  u32 punch, side, hit[8], seated, drop, avatar, rear, boarded;
} Shoulders;
#define SEAT(n) (*(volatile Shoulders *)(0x805e4900u + (n)*128))
_Static_assert(sizeof(Shoulders)<=128,"seat stride");
#define ON_TOP(i) (SEAT(0).passenger==(i)+1u || SEAT(1).passenger==(i)+1u)
#define SEATED(i) SEAT((SEAT(1).passenger==(i)+1u))
#define FAMILY(id) ((unsigned)((id)-10)<2)
#define CARRYING(i) ((SEAT(0).passenger && SEAT(0).carrier==(i)) || (SEAT(1).passenger && SEAT(1).carrier==(i)))

// Short carry grace across the last frame of a door or cap animation.
#define SEAT_GRACE(i) B(0x80580810u+(i))
extern int carryScene(int slot,u32 action);
