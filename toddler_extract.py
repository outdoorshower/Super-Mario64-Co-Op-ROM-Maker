import bpy,glob,os,numpy as np
for f in glob.glob('*/*.gl*'):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.gltf(filepath=os.path.abspath(f))
 vs=[];ts=[];cs=[];bs=[]
 for o in bpy.context.scene.objects:
  if o.type!='MESH' or not len(o.vertex_groups):continue
  d=o.data;d.calc_loop_triangles()
  off=len(vs)
  vs.extend([list(o.matrix_world@x.co) for x in d.vertices])
  bs.extend([o.vertex_groups[max(x.groups,key=lambda a:a.weight).group].name.split('_0')[0] for x in d.vertices])
  colors=np.ones((len(d.vertices),3))
  for i,m in enumerate(d.materials):
   img=next((x.image for x in m.node_tree.nodes if x.type=='TEX_IMAGE' and x.image),None)
   if img:
    w,h=img.size
    pix=np.array(img.pixels[:]).reshape(h,w,4)[:,:,:3]
   for t in d.loop_triangles:
    if t.material_index!=i:continue
    ts.append([off+x for x in t.vertices])
    for k,j in zip(t.vertices,t.loops):
     if img:
      u,v=d.uv_layers.active.data[j].uv;colors[k]=pix[int(v*h)%h,int(u*w)%w]
     if 'Brown' in m.name:colors[k]=[.12,.06,.04]
  cs.extend(colors*255)
 v=np.array(vs);v[:,0]-=(v[:,0].max()+v[:,0].min())/2;v[:,1]-=np.median(v[:,1]);v[:,2]-=v[:,2].min();v*=350/v[:,2].max()
 name='cody' if 'Cody' in f else 'jj'
 np.savez(name+'.npz',v=v,t=ts,b=bs,c=cs)
 for b in sorted(set(bs)):
  p=v[np.array(bs)==b]
  if len(p)>35:print(name,b,len(p),p.min(0).round().astype(int),p.max(0).round().astype(int),np.mean(np.array(cs)[np.array(bs)==b],0).astype(int))
