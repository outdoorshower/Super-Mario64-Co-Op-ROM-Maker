// The base character owns movement. Only the four shared models are exclusive.
#define TOT(id) B(0x8071f480u+(id))
#define TOTCODE __attribute__((section(".ice"),noinline))
TOTCODE void nextTot(int id) {
  int k=TOT(id), other=TOT(38-id);
  do {
    k=k==0?5:k==5?2:k==4?(id==12?1:0):k==1?0:k+1;
  } while(k && k==other);
  TOT(id)=k;
}
static TOTCODE void childModel(u32 graph,int id){
  if(W(graph)!=0x010c0001)return;
  u32 root=W(graph+16);
  for(int j=0;j<id && root;j++)root=W(root+8);
  if(!root || W(root)!=0x001c0001)return;
  int k=TOT(id);
  if(id==26&&k==1)k=0;
  F(root+24)=k==1?.165f:k==5?.17f:.25f;
  u32 node=k==5?0x80557a00u:0x80540000u+1024*(k-1);
  if(k>=1 && k<=5 && W(node)==0x190101){
    W(node+12)=root;
    W(root+16)=node;
  }else W(root+16)=root+28;
}
TOTCODE u32 planePaint(int pilot){
  u32 look=TOT(pilot);
  if((pilot==12||pilot==26)&&look){
    pilot=look==5?26:12;
    look=look==5?1:look-1;
  }
  return 0x8077c000u+256*pilot+64*(look&3);
}
