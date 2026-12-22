typedef struct {
  u32 body, area, tick, id, rider, carrier, punch, tap, yaw, wet, boost;
  float x, y, z;
} Water;
#define WATER(i) (*(volatile Water *)(0x8064e600u + 64 * (i)))
#define AQUA 14
_Static_assert(sizeof(Water) <= 64, "water state stride");
