"""Original fictional miniature-stage stills; CPU Blender, no photographs or external assets."""
import bpy,math,random,sys
from mathutils import Vector
from pathlib import Path
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True)
def mat(name,c,metal=0,rough=.65,emission=0):
 m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*c,1);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough
 if emission:b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=emission
 return m
def cube(n,loc,size,m,bevel=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=n;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m)
 if bevel>0:
  mod=o.modifiers.new('rounded paper edge','BEVEL');mod.width=bevel;mod.segments=3;o.modifiers.new('weighted normals','WEIGHTED_NORMAL')
 return o
def sphere(n,loc,scale,m):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,location=loc);o=bpy.context.object;o.name=n;o.scale=scale;o.data.materials.append(m)
 for f in o.data.polygons:f.use_smooth=True
 return o
def mesh(n,verts,faces,m):
 d=bpy.data.meshes.new(n);d.from_pydata(verts,[],faces);d.update();o=bpy.data.objects.new(n,d);bpy.context.collection.objects.link(o);o.data.materials.append(m);return o
def light(n,loc,power,color,size,target):
 bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.name=n;o.data.energy=power;o.data.color=color;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
def setup(mood):
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 for c in list(bpy.data.materials):
  if c.users==0:bpy.data.materials.remove(c)
 s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=32;s.cycles.use_denoising=False
 s.render.resolution_x=640;s.render.resolution_y=360;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.threads_mode='FIXED';s.render.threads=4
 s.world=bpy.data.worlds.new('Miniature air');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(*mood,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.32
 s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
 bpy.ops.object.camera_add(location=(0,-14,3.4));c=bpy.context.object;c.rotation_euler=(Vector((0,0,3.4))-c.location).to_track_quat('-Z','Y').to_euler();c.data.type='ORTHO';c.data.ortho_scale=11;s.camera=c
 return s
def lantern(x,y,z,lightmat,wood,metal):
 cube('lantern base',(x,y,z),(.62,.55,.10),wood,.03);cube('amber glass',(x,y,z+.52),(.39,.35,.92),lightmat,.02)
 for dx in (-.24,.24):
  for dy in (-.20,.20):cube('lantern post',(x+dx,y+dy,z+.53),(.055,.055,1),metal,.01)
 cube('lantern roof',(x,y,z+1.03),(.66,.60,.12),metal,.035)
 sphere('finial',(x,y,z+1.15),(.14,.14,.12),metal)
def boat(x,y,z,paper,accent):
 # simple folded paper hull, distinct triangular faces
 v=[(x-1,y,z+.22),(x+1,y,z+.22),(x,y-.40,z),(x,y+.40,z),(x,y,z+.72),(x-.46,y,z+.10),(x+.5,y,z+.1)]
 mesh('paper hull',v,[(0,2,6,1),(0,1,3),(0,4,2),(4,1,2),(0,3,4),(4,3,1)],paper)
 mesh('fold ridge',[v[0],v[4],v[1],(x,y-.03,z+.32)],[(0,1,3),(1,2,3)],accent)
def room(morning):
 s=setup((.16,.23,.32) if not morning else (.32,.31,.25))
 wall=mat('ink teal',(.045,.13,.16) if not morning else (.18,.27,.27));wood=mat('smoked cedar',(.17,.087,.04));trim=mat('warm cream',(.49,.34,.16));black=mat('brass black',(.035,.05,.05),.3);sky=mat('window night',(.018,.08,.15) if not morning else (.36,.27,.15),emission=.45);amber=mat('warm lamp',(.95,.43,.07),emission=3.2);paper=mat('paper',(.62,.52,.35));rust=mat('paper fold',(.27,.10,.045))
 cube('room wall',(0,1.0,3.4),(12,.30,7),wall)
 cube('table',(0,-.35,1.15),(12,2,.45),wood,.06)
 # a portrait window on left, another small still life on right
 cx=-2.7;cz=4.1
 cube('window glass',(cx,.81,cz),(3.8,.10,2.8),sky,.03)
 for dx in (-2.0,2.0):cube('vertical cedar frame',(cx+dx,.62,cz),(.18,.32,3.18),trim,.015)
 for dz in (-1.49,1.49):cube('horizontal cedar frame',(cx,.64,cz+dz),(4.16,.34,.20),trim,.018)
 cube('middle bar',(cx,.62,cz),(.11,.33,2.86),trim,.008);cube('cross bar',(cx,.62,cz),(3.85,.33,.10),trim,.008)
 cube('sill',(cx,.2,cz-1.6),(4.35,.90,.16),wood,.02)
 # a few soft points through window
 for i in range(10):
  r=random.Random(i+23);x=cx-1.7+r.random()*3.4;z=cz-1.2+r.random()*2.4;rad=.024+.035*r.random();sphere('far light',(x,.735,z),(rad,.021,rad),amber)
 lantern(2.75,-.3,1.39,amber,wood,black)
 boat(.8,-.7,1.4,paper,rust)
 for i in range(3):cube('closed book',(3.7,-.05,1.40+i*.18),(1.05,.63,.18),[rust,wall,paper][i],.025)
 light('window shine',(-3,-2,6.2),700 if morning else 340,(.55,.74,1) if not morning else (1,.65,.35),4,(-2,0,2.5))
 light('side glow',(3,-2.8,4),500 if morning else 440,(1,.48,.16),3,(1,0,2))
 light('soft fill',(0,-5,3.9),90,(.7,.8,1),5,(0,0,3))
 return s
def landscape():
 s=setup((.08,.15,.22));sky=mat('blue paper',(.025,.09,.18),emission=.3);water=mat('lake ink',(.04,.18,.23),.25,.34);moon=mat('moon',(.9,.62,.25),emission=2);paper=mat('ivory paper',(.65,.54,.35));rust=mat('ochre',(.28,.13,.05));colors=[(.055,.14,.20),(.07,.18,.20),(.10,.22,.24),(.16,.27,.26)]
 cube('sky',(0,3,3.4),(13,.1,7),sky);sphere('moon',(2.7,2.6,5.0),(.68,.08,.68),moon)
 for i,col in enumerate(colors):
  r=random.Random(900+i);xs=[-6+j*1.2 for j in range(11)];zs=[2.4+i*.18+r.random()*1.4 for x in xs]
  v=[(x,2.3-i*.38,z) for x,z in zip(xs,zs)]+[(6,2.3-i*.38,.9),(-6,2.3-i*.38,.9)]
  mesh('folded horizon',v,[tuple(range(len(v)))],mat('hills'+str(i),col))
 cube('water',(0,-.3,1.2),(12,4,.12),water,.02)
 boat(-.1,-1.0,1.3,paper,rust)
 for i in range(18):
  r=random.Random(i+90);x=r.uniform(-5.6,5.6);z=1.31+r.uniform(.01,.06);cube('reflection strip',(x,-r.uniform(.1,1.2),z),(r.uniform(.1,.95),.07,.012),moon if i%5==0 else paper,.005)
 light('moon pool',(2,-2,6),550,(.88,.65,.40),4,(0,0,1))
 light('blue fill',(-4,-2,4),440,(.45,.70,1),5,(0,0,2))
 return s
for name,fn in [('01-room',lambda:room(False)),('02-water',landscape),('03-return',lambda:room(True))]:
 s=fn();s.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
 print('STILL',name,flush=True)
