from ctypes import *
import sys,os
from pathlib import Path
m=CDLL('./mupen64plus_next_libretro.so')
P=c_void_p
I=c_uint
Z=c_size_t
key=99
frame=None
folder=os.getcwd().encode()
opts={b'rdp-plugin':b'angrylion',b'rsp-plugin':b'cxd4',b'cpucore':b'cached_interpreter',b'angrylion-vioverlay':b'Filtered',b'disable_expmem':b'disabled'}
log=CFUNCTYPE(None,c_int,c_char_p)(lambda level,msg:print(msg[:85]) if level>=2 else None)
def env(cmd,p):
 if cmd==27:cast(p,POINTER(P))[0]=cast(log,P);return True
 if cmd in (9,30,31):cast(p,POINTER(c_char_p))[0]=folder;return True
 if cmd==15:
  a=cast(p,POINTER(c_char_p));k=a[0].replace(b'mupen64plus-',b'')
  if k in opts:a[1]=opts[k];return True
 if cmd==10:return True
 if cmd==3:cast(p,POINTER(c_bool))[0]=False;return True
 return False
def video(p,w,h,s):
 global frame
 if p and p<2**60:frame=string_at(p,h*s);globals()['stride']=s;globals()['dims']=(w,h)
refs=[]
def cb(n,f,*a):
 v=CFUNCTYPE(*a)(f);refs.append(v);getattr(m,'retro_set_'+n)(v)
cb('environment',env,c_bool,I,P)
cb('input_poll',lambda:None,None)
cb('input_state',lambda p,d,i,b:int((p==0 or t>1810) and b==key),c_int16,I,I,I,I)
cb('audio_sample',lambda l,r:None,None,c_int16,c_int16)
cb('audio_sample_batch',lambda p,n:n,Z,P,Z)
cb('video_refresh',video,None,P,I,I,Z)
m.retro_init()
class Info(Structure):_fields_=[('path',c_char_p),('data',c_char_p),('size',Z),('meta',c_char_p)]
g=sys.argv[1];name=g+'.z64';rom=Path(name).read_bytes()
assert m.retro_load_game(byref(Info(name.encode(),rom,len(rom),None)))
m.retro_get_memory_data.restype=P
m.retro_set_controller_port_device(0,1)
import numpy as np
from PIL import Image
for t in range(3001):
 key=3 if t<600 and t%110<7 else 0 if t>600 and t%110<8 else 99
 m.retro_run()
 if t%150==0 and frame:
  a=np.frombuffer(string_at(m.retro_get_memory_data(2),0x400000),dtype='u4').byteswap().tobytes()
  Path(g+str(t)+'.ram').write_bytes(a)
  Image.frombytes('RGB',dims,frame,'raw','BGRX',stride).resize((160,120)).save(g+str(t)+'.jpg')
os._exit(0)
