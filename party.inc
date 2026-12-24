// Each controller can pause. During menus the last active pad supplies the
// analog stick without changing the order of the actual player banks.
u32 partyKeys(u32 owner,u32 mask){
 int menu=H(0x803314f8u)==1;
 u32 buttons=0;
 for(int k=0;k<4;k++)if(mask&(8>>k)){
   u32 input=W(0x807e5008u+k*4);
   buttons|=input&(menu?0x90000000:0x10000000);
   if(menu&&((signed char)input>16||(signed char)input< -16||
        (signed char)(input>>8)>16||(signed char)(input>>8)< -16))
      owner=(owner&0xffff0000)|(input&65535);
 }
 return owner|buttons;
}
void pauseTitle(void){
 int course=(short)H(0x8033bac6u);
 if(course>0&&course<=25)((void(*)(void))0x802db760)();
 else ((void(*)(void))0x802dc478)();
}
#define SOLO_CAM B(0x8071f400u)
void cannonView(void){
 u32 area=AREA,view=W(P+148);
 if(!area||!view)return;
 u32 cam=W(area+36);
 if(cam<0x80000000u||cam>0x807fff00u)return;
 if(ACT==0x1371&&H(P+24)==2&&!B(0x802ac590)){
   if(!SOLO_CAM||B(cam)!=10){
     W(view+32)=W(P+128);H(view+30)=0;
     ((void(*)(u32))0x80298d44)(cam);
     F(0x8033c780u)=0;B(0x8033c6d4u)=10;SOLO_CAM=1;
   }
 }else if(SOLO_CAM){
   if(B(cam)==10){B(0x8033c6d4u)=B(cam)=B(cam+1);B(cam+48)=0;}
   H(0x8033c84au)&=~2;F(0x8033c780u)=0;
   SOLO_CAM=0;
 }
}
// Turn a passenger's launch velocity in the carrier's coordinate frame.
void aimShot(int i,u32 ctrl,volatile float *v){
 // The saddle stores its one-based passenger separately from shoulder seats.
 if(!ctrl || (i<4 && !ON_TOP(i) && !(W(0x80594100u) && W(0x80594108u)==i+1u && W(0x8059412cu)==W(P+136))))return;
 int x=(short)H(ctrl),y=(short)H(ctrl+2);
 if(x<12&&x> -12)x=0;
 if(y<12&&y> -12)y=0;
 if(!x&&!y)return;
 int h=clip(x*225,16384),p=clip(y*163,12000);
 float fx=v[0],fz=v[2],speed;
 __asm__("sqrt.s %0,%1":"=f"(speed):"f"(fx*fx+fz*fz));
 v[0]=(fx*cs(h)-fz*sn(h))*cs(p);
 v[2]=(fz*cs(h)+fx*sn(h))*cs(p);
 v[1]=speed*sn(p);
}
