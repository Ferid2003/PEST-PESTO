"""Offline video from the animated glTF and the original Blender glow curves.
Requires ModernGL with EGL, Numpy, Pillow, and FFmpeg.
"""
from pathlib import Path
import numpy as np
from PIL import Image
import moderngl as gl
import json, struct, os, sys, io, subprocess, math
from math import sin,cos,pi,radians,tau
folder=Path(__file__).resolve().parent
data=(folder/'Vesper_Actions.glb').read_bytes()
length=struct.unpack_from('<I',data,12)[0]
doc=json.loads(data[20:20+length])
def view(i):
    item=doc['bufferViews'][i]
    a=28+length+item.get('byteOffset',0)
    return data[a:a+item['byteLength']]
def read(i):
    acc=doc['accessors'][i]
    if 'sparse' in acc:
        s=acc['sparse'];idx=s['indices']
        ids=np.frombuffer(view(idx['bufferView']),dtype={5121:'u1',5123:'<u2',5125:'<u4'}[idx['componentType']])
        a=np.zeros((acc['count'],3),dtype='f4')
        a[ids]=np.frombuffer(view(s['values']['bufferView']),dtype='f4').reshape(-1,3)
        return a
    return np.frombuffer(view(acc['bufferView']),dtype={5126:'<f4',5123:'<u2',5125:'<u4'}[acc['componentType']]).reshape(acc['count'],-1)
samples=json.loads((folder/'motion.json').read_text())
clips={}
for clip in doc['animations']:
    curves={}
    for chan in clip['channels']:
        sampler=clip['samplers'][chan['sampler']]
        key=(chan['target']['node'],chan['target']['path'])
        times=read(sampler['input']).ravel()
        assert np.allclose(times,np.arange(len(samples[clip['name']]))/30)
        curves[key]=read(sampler['output']).reshape(len(times),-1)
    clips[clip['name']]=curves
nodes=doc['nodes']
parents={kid:p for p,node in enumerate(nodes) for kid in node.get('children',[])}
mesh_node={node['mesh']:i for i,node in enumerate(nodes) if 'mesh' in node}
ctx=gl.create_standalone_context(backend='egl')
W,H=(768,432) if len(sys.argv)>1 and not os.getenv("FULL") else (1280,720)
scale=int(os.getenv('SS','2'))
prog=ctx.program(vertex_shader="""#version 330
uniform mat3 R; uniform vec3 move,eye,right,up,forward;
uniform float lens;
uniform vec2 morph;
in vec3 pos,nrm,offsetA,offsetB,dnA,dnB;
in vec2 uv;
out vec2 st;
out vec3 N,P,local;
void main(){
 local=pos+offsetA*morph.x+offsetB*morph.y;
 P=R*local+move; vec3 v=P-eye;
 N=R*(nrm+dnA*morph.x+dnB*morph.y);st=uv;
 float z=dot(v,forward);
 gl_Position=vec4(lens*dot(v,right),lens*1.7777778*dot(v,up),1.001*z-.032,z);
}""",fragment_shader="""#version 330
uniform sampler2D basic,orm,normalTex;
uniform vec3 eye,emit;
uniform float intensity; uniform vec3 lightPos; uniform float spill;
in vec3 N,P,local;
in vec2 st;
out vec4 frag;
vec3 unit(vec3 v){return v*inversesqrt(max(dot(v,v),.00000000001));}
float sat(float v){return clamp(v,0.,1.);}
void main(){
 vec3 n=normalize(N);
 vec3 a=pow(texture(basic,st).rgb,vec3(2.2));
 vec2 rm=texture(orm,st).gb;
 vec3 dp1=dFdx(P),dp2=dFdy(P);
 vec2 du1=dFdx(st),du2=dFdy(st);
 vec3 T=unit(cross(dp2,n)*du1.x+cross(n,dp1)*du2.x);
 vec3 B=unit(cross(dp2,n)*du1.y+cross(n,dp1)*du2.y);
 vec3 ts=texture(normalTex,st).xyz*2.-1.;
 n=normalize(n+T*ts.x*.75+B*ts.y*.75);
 vec3 V=normalize(eye-P),r=reflect(-V,n);
 vec3 L=normalize(vec3(.39,1.,.62)), fill=normalize(vec3(.85,.38,-.1));
 float edge=pow(1.-sat(dot(n,V)),4.);
 float key=sat(dot(n,L));
 float rim=sat(dot(n,normalize(vec3(-.95,.45,-.08))));
 float gloss=1.-rm.x;
 float spec=pow(sat(dot(normalize(V+L),n)),5.+92.*gloss*gloss);
 vec3 env=vec3(.12,.17,.27)*(.45+.55*n.y)+vec3(1.,.93,.89)*key*1.15+vec3(.4,.42,.49)*sat(dot(n,fill));
 vec3 tint=mix(vec3(.05),a,rm.y);
 vec3 c=a*(.8*env+rim*vec3(.34,.66,1.))+(spec*3.+.16)*tint*gloss;
 c+=vec3(.42,.74,1.)*pow(sat(r.y*.87-r.x*.49),12.)*gloss*(tint+.3);
 c+=vec3(1.,.32,.11)*pow(sat(-r.y*.91+r.z*.42),12.)*gloss*(tint+.12);
 c+=edge*vec3(.27,.44,.68)*(.09+.45*rim);
 c+=vec3(1.,.46,.21)*pow(sat(dot(n,normalize(vec3(-.84,.22,.46)))),4.)*gloss*.43;
 float falloff=exp(-19.*length((local.xy-vec2(-.01,.01))*vec2(.94,1.)));
 c+=vec3(1.,.075,.008)*falloff*.059*intensity;
 vec3 diff=lightPos-P;
 c+=vec3(1.,.23,.035)*spill*exp(-19.*length(diff))*(.16+.84*sat(dot(n,unit(diff))));
 if(length(emit)>.001)c=emit+vec3(.0,.018,.058)*max(0.,emit.r-emit.b);
 frag=vec4(c,1.);
}""")
for i,name in enumerate(['normalTex','basic','orm']):
    img=Image.open(io.BytesIO(view(doc['images'][i]['bufferView']))).convert('RGB')
    tex=ctx.texture(img.size,3,img.tobytes());tex.build_mipmaps();tex.use(i)
    prog[name].value=i
parts=[]
for index,mesh in enumerate(doc['meshes']):
    for prim in mesh['primitives']:
        attrs=prim['attributes']
        pos=read(attrs['POSITION'])
        src=[pos,read(attrs['NORMAL']),read(attrs['TEXCOORD_0'])]
        targets=prim.get('targets',[])
        for i in [0,1]:
            for key in ['POSITION','NORMAL']:
                src.append(read(targets[i][key]) if i<len(targets) else np.zeros_like(pos))
        vbuf=ctx.buffer(np.concatenate(src,axis=1).astype('f4').tobytes())
        idx=ctx.buffer(read(prim['indices']).astype('u4').tobytes())
        vao=ctx.vertex_array(prog,[(vbuf,'3f 3f 2f 3f 3f 3f 3f','pos','nrm','uv','offsetA','dnA','offsetB','dnB')],index_buffer=idx)
        parts.append((vao,prim['material'],mesh_node[index]))
hw=(W*scale,H*scale)
surface=ctx.texture(hw,4,dtype='f2')
depth=ctx.depth_renderbuffer(hw)
frame=ctx.framebuffer([surface],depth)
finish=ctx.simple_framebuffer((W,H),components=3)
grade=ctx.program(vertex_shader="""#version 330
out vec2 tc;
void main(){tc=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(tc*2.-1.,0.,1.);}
""",fragment_shader="""#version 330
uniform sampler2D studio;uniform float outputWidth;
in vec2 tc;out vec4 pix;
vec3 tonemap(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
void main(){
 float factor=log2(float(textureSize(studio,0).x)/outputWidth);
 vec4 raw=textureLod(studio,tc,factor);
 vec2 q=(tc-vec2(.478,.598))*vec2(1.,.5625);
 float pool=1.-smoothstep(0.,.572,length(q));
 vec3 bg=mix(vec3(.001,.002,.004),vec3(.039,.054,.072),pool);
 vec3 c=raw.rgb+bg*(1.-raw.a);
 vec3 halo=.076*textureLod(studio,tc,3.8+factor).rgb+.12*textureLod(studio,tc,5.45+factor).rgb;
 c+=max(halo-vec3(.055,.027,.014),vec3(0));
 pix=vec4(pow(tonemap(c),vec3(.4545)),1.);
}""")
grade['outputWidth'].value=float(W)
quad=ctx.vertex_array(grade,[])
surface.use(3);grade['studio'].value=3
def rotation(q):
    x,y,z,w=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                     [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                     [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def render(clip,i):
    curves=clips[clip]
    k=int(i)
    t=i-k
    def at(j,path,default):
        if (j,path) not in curves:return nodes[j].get(path,default)
        keys=curves[j,path]
        if not t:return keys[k]
        # Render the glTF midpoint, including the shortest quaternion arc.
        a,b=keys[k],keys[k+1]
        if path=='rotation':
            v=a+b if np.dot(a,b)>=0 else a-b
            return v/np.linalg.norm(v)
        return a*(1-t)+b*t
    def world(j):
        m=np.eye(4)
        m[:3,:3]=rotation(at(j,'rotation',[0,0,0,1]))*at(j,'scale',[1,1,1])
        m[:3,3]=at(j,'translation',[0,0,0])
        return world(parents[j])@m if j in parents else m
    worldmat=[world(j) for j in range(len(nodes))]
    cam=worldmat[next(i for i,node in enumerate(nodes) if 'camera' in node)]
    for name,val in zip(['right','up','forward','eye'],[cam[:3,0],cam[:3,1],-cam[:3,2],cam[:3,3]]):
        prog[name].value=tuple(val)
    prog['lens'].value=1/(math.tan(doc['cameras'][0]['perspective']['yfov']*.5)*W/H)
    frame.use();ctx.enable(gl.DEPTH_TEST);frame.clear(0,0,0,0)
    pulse=samples[clip][k]['pulse']
    if t:pulse+=(samples[clip][k+1]['pulse']-pulse)*t
    source='Radiance'
    light=worldmat[next(j for j,node in enumerate(nodes) if node['name']==source)]
    prog['lightPos'].value=tuple(light[:3,3]);prog['spill'].value=float(np.linalg.norm(light[:3,0]))*2.7
    for vao,idx,j in parts:
        node=nodes[j]
        obj=node['name']
        transform=worldmat[j]
        if np.linalg.norm(transform[:3,0])<.001:continue
        prog['R'].write(transform[:3,:3].T.astype('f4').tobytes())
        prog['move'].value=tuple(transform[:3,3])
        prog['intensity'].value=pulse if j in parents and 'Gauntlet' not in obj else 0
        mat=doc['materials'][idx]
        glow=np.array(mat.get('emissiveFactor',[0.,0.,0.]))*mat.get('extensions',{}).get('KHR_materials_emissive_strength',{}).get('emissiveStrength',1.)
        if obj in ['Cinder wave','Scattered light','Radiance']:
            mult=max(.02,(1-(i-5)/({'Cinder wave':7,'Radiance':6,'Scattered light':11}[obj]))**2*1.7)
        elif obj.startswith('Bracer'):mult=.4
        elif obj.endswith("Power cell") and clip=="Reload" and 25<=i<40:mult=1.55
        else:mult=pulse
        prog['emit'].value=tuple(glow*(mult*.72))
        prog['morph'].value=tuple((list(at(j,'weights',[]))+[0.,0.])[:2])
        vao.render()
    finish.use();ctx.disable(gl.DEPTH_TEST)
    surface.build_mipmaps(max_level=7)
    quad.render(vertices=3)
    return finish.read(components=3)
if len(sys.argv)>1:
    for arg in sys.argv[1:]:
        name,k=arg.split('-')
        img=Image.frombytes('RGB',(W,H),render(name,int(k)),'raw','RGB',0,-1)
        img.save('/tmp/'+arg+'.png')
else:
    for name in clips:
        if os.getenv('ONLY') and name!=os.getenv('ONLY'):continue
        movie=str(folder/('Vesper_'+name+'.mp4'))
        steps=2 if name in ("Reload","Hold") else 1
        pipe=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(30*steps),'-i','-','-vf','vflip','-pix_fmt','yuv420p','-vcodec','libx264','-preset','veryfast','-threads','2','-crf','15','-movflags','+faststart',movie],stdin=subprocess.PIPE)
        for i in range((len(samples[name])-1)*steps):
            pipe.stdin.write(render(name,i/steps))
            if i%24==0:print(name,i+1,flush=True)
        pipe.stdin.close();assert pipe.wait()==0
