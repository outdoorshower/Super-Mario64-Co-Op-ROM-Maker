// Four reversible looks per avatar. Keep the source display lists immutable.
#define LOOK(id) B(0x8071f480u+(id))
void changeLook(int id){
 if(id==12||id==26){extern void nextTot(int);nextTot(id);return;}
 if(id<27)LOOK(id)=(LOOK(id)+1)&3;
}
static u32 dye(int id,u32 color,int look){
 int r=color>>24,g=color>>16&255,b=color>>8&255;
 int red=r>2*g&&r>2*b,blue=b>r*2&&b>g,green=g>r*2&&g>b;
 // Only the crimson uniform is dyed. Preserve the ball even in nested lists.
 if(id==7 && g*4>=r) return color;
 int power=r>g?r:g; if(b>power)power=b;
 int cloth=id==0?r>g+14&&b>g-12:
           id==3?green:id==9?r>74&&b>74&&g>74&&r-b<32&&b-r<32:
           id==10?b>r&&b>g&&r>=12&&b<=48:
           id==11?blue:id==13?blue||g>r+15&&b>r+15:
           id==14?green||r>g&&g>b*2&&g>75:
           id==20?green:red;
 if(id==10&&look==2&&blue&&b>68) return (color&255)|0x30274400;
 if(!cloth)return color;
 if(id==10)power=power*5;
 if(power<36)power=36;
 static const u32 palette[]={0x24d4bc,0xf6ac24,0x985aff,0xf84284,0x389aff,0x51d84c};
 int index=(look-1+(id==11?1:id==12?4:id==3?3:id==13?5:0))%6;
 u32 rgb=palette[index];
 return ((power*(rgb>>16)>>8)<<24)|((power*(rgb>>8&255)>>8)<<16)|
    ((power*(rgb&255)>>8)<<8)|(color&255);
}
static u32 resolve(u32 p){
 if(p>>24==0x80)return p;
 if(p>>24>31)return 0;
 return 0x80000000u+W(0x8033b400+4*(p>>24))+(p&0xffffff);
}
typedef struct {u32 lo,hi,budget,id,look;} Paint;
static int paintList(Paint *l,u32 dl,int depth,int lit){
 if(depth>7)return 0;
 u32 p=resolve(dl);
 if(p&7)return 0;
 while(p>=0x80000400&&p<=0x807ffff8&&l->budget&&l->lo+24<l->hi){
   l->budget--;
   u32 a=W(p),b=W(p+4),op=a>>24;
   p+=8;
   if(op==6){
     if(!paintList(l,b,depth+1,lit))return 0;
     if(a&0x10000)return 1;
     continue;
   }
   if(op==0xb8)return 1;
   if(op==0xb6&&(b&0x20000))lit=0;
   if(op==0xb7&&(b&0x20000))lit=1;
   if(a==0xfd100000&&(l->id==13||l->id==15||l->id==0||l->id==20)){
     u32 src=resolve(b);
     int size=l->id==0&&b==0x04008090?2048:
         ((l->id==13||l->id==15)&&p<0x807fffd0&&B(p+24)==0xf0)?32:
         (l->id==20&&p<0x807fffd0&&B(p+8)==0xf3)?2*(1+((W(p+12)>>12)&4095)):0;
     if(size>0&&size<=4096&&src>=0x80000400&&src<=0x80800000-size&&l->lo+size+32<l->hi){
       int changed=0;
       for(int k=0;k<size;k+=2){
         int c=H(src+k);
         u32 rgb=((c&0xf800)<<16)|((c&0x7c0)<<13)|((c&62)<<10);
         u32 out=dye(l->id,rgb,l->look);
         if(out!=rgb){
           if(!changed){
             l->hi-=(size+7)&~7;
             for(int j=0;j<size;j+=2)H(l->hi+j)=H(src+j);
             changed=1;
           }
           H(l->hi+k)=((out>>16)&0xf800)|((out>>13)&0x7c0)|((out>>10)&62)|(c&1);
         }
       }
       if(changed)b=l->hi;
     }
   }
   if((op==4&&!lit)||(op==3&&((a>>16)&255)>=0x86)){
     int light=op==3;
     u32 s=resolve(b),size=light?16:(((a>>20)&15)+1)*16;
     if(s<0x80000400||s>0x80800000-size||(s&3)||l->lo+size+24>=l->hi)return 0;
     int changed=0;
     for(int k=0;k<size;k+=16){
       u32 color=W(s+k+(light?0:12));
       u32 out=dye(l->id,color,l->look);
       // Only the tagged accessory vertices in the baby bank are dyeable.
       if(l->id==26){
         if(light || H(s+k+6)!=1)continue;
         static const u32 shades[]={0xff468d,0x9362ff,0x339aff};
         u32 rgb=shades[l->look-1];
         int level=color>>24;
         if((color>>16&255)>level)level=color>>16&255;
         if((color>>8&255)>level)level=color>>8&255;
         out=((level*(rgb>>16)>>8)<<24)|((level*(rgb>>8&255)>>8)<<16)|
             ((level*(rgb&255)>>8)<<8)|(color&255);
       }
       if(color!=out){
         if(!changed){
           l->hi-=size;
           for(int j=0;j<size;j+=4)W(l->hi+j)=W(s+j);
           changed=1;
         }
         if(light)W(l->hi)=W(l->hi+4)=out;
         else W(l->hi+k+12)=out;
       }
     }
     if(changed)b=l->hi;
   }
   W(l->lo)=a;W(l->lo+4)=b;l->lo+=8;
 }
 return 0;
}
// Cache only within this player and frame parity. Metal or vanish
// effects reuse the arena and invalidate the ordinary clothing lists.
typedef struct {u32 key,lo,hi,count,src[60],dst[60];} Cache;
void dressFrame(int id,u32 start,u32 flags){
 volatile Cache *c=(volatile Cache*)start;
 u32 key=id<27&&LOOK(id)&&!(flags&6)&&id!=9?0xdc000000u|(id<<8)|LOOK(id):0;
 if(!key){c->key=0;return;}
 if(c->key!=key){
   c->key=key;c->lo=start+512;c->hi=start+65536;c->count=0;
 }
 W(0x8064e118)=c->lo;W(0x8064e11c)=c->hi;
}
u32 outfit(int id,u32 dl){
 // Keep skin and hair on the head mesh independent of the suit palette.
 if(id==14 && (dl|0x80000000u)==W(0x8062d044u))return dl;
 if(id==12||(id==26&&LOOK(id)<=4)||id==6||id>=27||!LOOK(id))return dl;
 u32 lo=W(0x8064e118),hi=W(0x8064e11c);
 volatile Cache *c=(volatile Cache*)(lo&~65535u);
 int cache=id!=9&&c->key==(0xdc000000u|(id<<8)|LOOK(id))&&c->count<=60;
 if(cache)for(int j=0;j<c->count;j++)if(c->src[j]==dl)return c->dst[j];
 Paint l={lo,hi,2200,id,LOOK(id)&3};
 u32 result=dl;
 if(paintList(&l,dl,0,1)&&l.hi!=hi){
   W(l.lo)=0xb8000000;W(l.lo+4)=0;
   W(0x8064e118)=l.lo+8;W(0x8064e11c)=l.hi;
   result=lo;
 }
 if(cache&&c->count<60){
   int j=c->count++;c->src[j]=dl;c->dst[j]=result;
   c->lo=W(0x8064e118);c->hi=W(0x8064e11c);
 }
 return result;
}
