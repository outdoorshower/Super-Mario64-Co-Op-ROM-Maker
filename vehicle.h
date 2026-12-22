#pragma once
// Shared with the controller and projectile hooks before rideInput runs.
#define GEAR(k) (0x80763f00u+64*(k))
enum {FOOT,BIKE,BOARD,SKATES,PLANE,WAVE};
static inline int vehicle(unsigned k,u32 body) {
  u32 r=GEAR(k);
  int mode=B(r+28);
  return k<4 && body && W(r)==body && W(r+4)==W(0x8033b200u)
      && W(r+16)==B(0x80580004u+k) && W(0x8032d5d4u)-W(r+12)<=1
      && (mode==BIKE || mode==BOARD || mode==PLANE || mode==WAVE);
}
