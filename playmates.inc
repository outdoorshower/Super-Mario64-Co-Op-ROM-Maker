// The base character owns movement. Only the four shared models are exclusive.
#define TOT(id) B(0x8071f480u+(id))
#define TOTCODE __attribute__((section(".ice"),noinline))
TOTCODE void nextTot(int id) {
  int k=TOT(id), other=TOT(38-id);
  do {
    if(++k>(id==12?4:7))k=0;
  } while(k && k<=4 && k==other);
  TOT(id)=k;
}
static TOTCODE void childModel(u32 graph,int id){
  if(W(graph)!=0x010c0001)return;
  u32 root=W(graph+16);
  for(int j=0;j<id && root;j++)root=W(root+8);
  if(!root || W(root)!=0x001c0001)return;
  int k=TOT(id);
  F(root+24)=k==1?.165f:.25f;
  u32 node=0x80540000u+1024*(k-1);
  if(k>=1 && k<=4 && W(node)==0x190101){
    W(node+12)=root;
    W(root+16)=node;
  }else W(root+16)=root+28;
}
