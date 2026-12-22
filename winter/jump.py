s=open('run.py').read().split('for t in range(3001)')[0]
exec(s)
tag=sys.argv[2]
for t in range(4101):
 key=3 if t<600 and t%110<7 else 0 if 600<t<1230 and t%110<8 or 1910<t<2600 and t%110<8 else 7 if any(x<t<x+9 for x in [1250,1360,1470,1580][:int(tag)]) else 6 if 3140<t<3180 else 7 if 3210<t<3260 else 0 if 3290<t<3330 else 1 if 3330<t<3390 else 99
 m.retro_run()
 if t in (1900,3160,3240,3325,3345,3360,3380,3400,3450,3500,3600,3900):
  if t>3000:
   a=np.frombuffer(string_at(m.retro_get_memory_data(2),0x800000),dtype='u4').byteswap().tobytes()
   Path('j'+tag+str(t)+'.ram').write_bytes(a)
  Image.frombytes('RGB',dims,frame,'raw','BGRX',stride).resize((160,120)).save('j'+tag+str(t)+'.jpg')
os._exit(0)
