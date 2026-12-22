// Hoverboard surface control. Keep the contact normal separate from travel.
#define TRACK __attribute__((section(".track"),noinline))
#define XPOS F(P+60)
#define YPOS F(P+64)
#define ZPOS F(P+68)
static TRACK int boardWall(u16 yaw, float reach, float height, u16 *heading) {
  // Probe through the next stride. Use the actual face normal even if
  // the board approaches diagonally. Never use a wall behind the rider.
  volatile struct {
    float x,y,z,offset,radius;
    u32 count,faces[4];
  } q;
  q.x=XPOS+reach*sn(yaw);q.y=YPOS+height;q.z=ZPOS+reach*cs(yaw);
  q.offset=0;q.radius=38;q.count=0;
  if(((int(*)(volatile void*))0x80380e8c)(&q)<=0)return 0;
  float best=.35f;
  for(unsigned k=0;k<(q.count&65535)&&k<4;k++){
    u32 f=q.faces[k];
    if(f<0x80000000u||f>=0x807fffc0u)continue;
    float x=-F(f+28),z=-F(f+36);
    float dot=sn(yaw)*x+cs(yaw)*z;
    if(dot<=best)continue;
    best=dot;
    *heading=((u16(*)(float,float))0x8037a9a8)(z,x);
  }
  return best>.35f;
}
static TRACK int boardStep(int i,u32 ctrl) {
  float mag=F(ctrl+12);
  int tap=H(ctrl+18),sx=(short)H(ctrl),sy=(short)H(ctrl+2);
  int entering=!R.surface;
  if(entering){
    if(R.cool||mag<=8||(!(ACT&0x800)&&ACT!=WALK&&ACT!=0x0c400209&&ACT!=IDLE))return 0;
    u16 face;
    if(!boardWall(YAW,32,72,&face)){
      if(SPEED<15||!boardWall(YAW,60,72,&face))return 0;
      XPOS+=28*sn(YAW);ZPOS+=28*cs(YAW);
    }
    R.heading=face;R.surface=VERTICAL;R.pitch=0;R.bank=0;
  }
  if(ACT!=FALL)set(FALL);
  H(ctrl+18)&=~0xe000;
  H(ctrl+16)&=~0x2000;
  if(mag<=8||(tap&0x8000)){
    if(R.surface==CEILING)R.heading=R.bank;
    release(i,tap&0x8000);return 1;
  }
  // Map the stick into the wall plane. Rotate the axes with the rider
  // around corners so holding a direction continues across the seam.
  int stick=(sx||sy)?((u16(*)(float,float))0x8037a9a8)((float)sy,(float)sx):0;
  // Holding the approach direction should climb even if the camera
  // is side-on. Subsequent turns are relative to that first stick angle.
  if(entering)R.pitch=-stick;
  int turn=stick+R.pitch;
  float speed=mag*.86f;
  if(speed>48)speed=48;
  H(ctrl)=H(ctrl+2)=0;
  F(ctrl+4)=F(ctrl+8)=F(ctrl+12)=0;
  F(P+72)=F(P+80)=F(P+88)=F(P+92)=0;
  int yaw=R.heading;
  u16 face;
  int roof=W(P+100)&&F(P+108)-YPOS<=222;
  if(R.surface==CEILING){
    if(!roof){R.heading=R.bank;release(i,0);return 1;}
    int dir=yaw+32768+turn;
    if(boardWall(dir,32,94,&face)){
      // From the underside the next wall runs downwards.
      R.heading=yaw=face;R.surface=VERTICAL;
      R.pitch=32768-stick;turn=32768;
    }
  }else{
    if(!boardWall(yaw,32,72,&face)&&!boardWall(yaw,32,36,&face)){
      R.surface=GROUND;R.cool=5;
      YAW=yaw;VY=25;SPEED=32;return 1;
    }
    R.heading=yaw=face;
    if(roof&&cs(turn)>.1f&&F(P+108)-YPOS<=174+speed*cs(turn)){
      R.surface=CEILING;
    }
  }
  if(R.surface==CEILING){
    R.bank=YAW=yaw+32768+turn;
    YPOS=F(P+108)-174;
    SPEED=speed;VY=0;
  }else{
    float along=sn(turn),up=cs(turn);
    int side=yaw+(along>0?-16384:16384);
    if((along>.1f||along<-.1f)&&boardWall(side,32,72,&face)){
      R.heading=yaw=face;
      side=yaw+(along>0?-16384:16384);
    }
    R.bank=turn;
    YAW=side;
    SPEED=(along<0?-along:along)*speed;
    VY=up*speed;
    if(VY<0&&YPOS+VY<=F(P+112)+6){
      R.surface=GROUND;R.cool=6;YAW=yaw+32768;
      SPEED=R.speed=speed;VY=-8;
    }
  }
  return 1;
}
static TRACK void boardPose(int i,u32 body){
  if(R.surface==CEILING){
    H(body+26)=0;H(body+28)=R.bank;H(body+30)=32768;
    F(body+36)=F(P+108)-5;
  }else{
    // Local up points out of the wall for every steering angle.
    H(body+26)=R.bank-16384;H(body+28)=R.heading-16384;H(body+30)=16384;
    F(body+36)+=64;
    F(body+32)+=43*sn(R.heading);F(body+40)+=43*cs(R.heading);
  }
}
