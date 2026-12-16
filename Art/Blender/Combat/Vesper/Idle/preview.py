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
data=(folder/'Vesper_Idle.glb').read_bytes()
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
clip,=doc['animations']
curves={}
for chan in clip['channels']:
    sampler=clip['samplers'][chan['sampler']]
    key=(chan['target']['node'],chan['target']['path'])
    times=read(sampler['input']).ravel()
    assert np.allclose(times,np.arange(145)/24)
    curve=curves[key]=read(sampler['output']).reshape(145,-1)
    assert np.array_equal(curve[0],curve[-1])
    if key[1]=='weights':
        names=doc['meshes'][doc['nodes'][key[0]]['mesh']]['extras']['targetNames']
        for j,k in enumerate(names):
            assert np.allclose(curve[:,j],[s[k.lower()] for s in samples],atol=.00001),k
print('Clip timing and eye movements match Blender',flush=True)
ctx=gl.create_standalone_context(backend='egl')
W,H=1280,720
scale=int(os.getenv('SS','1'))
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
 gl_Position=vec4(lens*dot(v,right),lens*1.7777778*dot(v,up),1.01*z-.20,z);
}""",fragment_shader="""#version 330
uniform sampler2D basic,orm,normalTex;
uniform vec3 eye,emit;
uniform float intensity;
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
 vec3 L=normalize(vec3(-.44,1.,.52)), fill=normalize(vec3(.8,.3,.6));
 float edge=pow(1.-sat(dot(n,V)),4.);
 float key=sat(dot(n,L));
 float rim=sat(dot(n,normalize(vec3(.08,.75,-.9))));
 float gloss=1.-rm.x;
 float spec=pow(sat(dot(normalize(V+L),n)),5.+92.*gloss*gloss);
 vec3 env=vec3(.12,.17,.27)*(.45+.55*n.y)+vec3(1.,.93,.89)*key*1.15+vec3(.49,.53,.6)*sat(dot(n,fill));
 vec3 tint=mix(vec3(.05),a,rm.y);
 vec3 c=a*(.8*env+rim*vec3(.34,.66,1.))+(spec*3.+.16)*tint*gloss;
 c+=vec3(.42,.74,1.)*pow(sat(r.y*.87-r.z*.49),12.)*gloss*(tint+.3);
 c+=vec3(1.,.32,.11)*pow(sat(-r.y*.91+r.z*.42),12.)*gloss*(tint+.12);
 c+=edge*vec3(.27,.44,.68)*(.15+.65*rim);
 float falloff=exp(-19.*length((local.xy-vec2(-.01,.01))*vec2(.94,1.)));
 c+=vec3(1.,.075,.008)*falloff*.059*intensity;
 if(length(emit)>.001)c=emit;
 frag=vec4(c,1.);
}""")
for i,name in enumerate(['normalTex','basic','orm']):
    img=Image.open(io.BytesIO(view(doc['images'][i]['bufferView']))).convert('RGB')
    tex=ctx.texture(img.size,3,img.tobytes());tex.build_mipmaps();tex.use(i)
    prog[name].value=i
parts=[]
for mesh in doc['meshes']:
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
        parts.append((vao,prim['material'],mesh.get('extras',{}).get('targetNames',[])))
hw=(W*scale,H*scale)
surface=ctx.texture(hw,4,dtype='f2')
depth=ctx.depth_renderbuffer(hw)
frame=ctx.framebuffer([surface],depth)
finish=ctx.simple_framebuffer((W,H),components=3)
grade=ctx.program(vertex_shader="""#version 330
out vec2 tc;
void main(){tc=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(tc*2.-1.,0.,1.);}
""",fragment_shader="""#version 330
uniform sampler2D studio;
in vec2 tc;out vec4 pix;
vec3 tonemap(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
void main(){
 float factor=log2(float(textureSize(studio,0).x)/1280.);
 vec4 raw=textureLod(studio,tc,factor);
 vec2 q=(tc-.5)*vec2(1.48,1.8);
 vec3 bg=vec3(.003,.004,.008)+vec3(.049,.071,.104)*exp(-4.4*dot(q,q));
 vec3 c=raw.rgb+.61*bg*(1.-raw.a);
 vec3 halo=.076*textureLod(studio,tc,3.8+factor).rgb+.12*textureLod(studio,tc,5.45+factor).rgb;
 c+=max(halo-vec3(.055,.027,.014),vec3(0));
 pix=vec4(pow(tonemap(c),vec3(.4545)),1.);
}""")
quad=ctx.vertex_array(grade,[])
surface.use(3);grade['studio'].value=3
def norm(a):return a/np.linalg.norm(a)
def render(i):
    s=samples[i]
    phase=tau*i/144
    # Controlled, looping studio move for a clear view of the blink.
    press=(.5-.5*cos(phase))**1.5
    yaw=radians(-25+17*press)
    el=radians(13-8*press)
    look=np.array([-.052+.039*press,-.032+.043*press,0])
    eye=look+np.array([sin(yaw)*cos(el),sin(el),cos(yaw)*cos(el)])*(1.79-.81*press)
    fw=norm(look-eye);side=norm(np.cross(fw,[0,1,0]));up=np.cross(side,fw)
    roll=radians(-3+4*press)
    for k,v in [('eye',eye),('forward',fw),('right',side*cos(roll)+up*sin(roll)),('up',up*cos(roll)-side*sin(roll))]:
        prog[k].value=tuple(v)
    prog['lens'].value=3.16+.68*press
    x,y,z,w=curves[10,'rotation'][i]
    R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
    prog['R'].write(R.T.astype('f4').tobytes())
    prog['move'].value=tuple(curves[10,'translation'][i])
    frame.use();ctx.enable(gl.DEPTH_TEST);frame.clear(0,0,0,0)
    prog['intensity'].value=s['glow']['Cinder']
    for vao,idx,keys in parts:
        mat=doc['materials'][idx]
        name=mat['name'].split('_')[-1]
        glow=np.array(mat.get('emissiveFactor',[0,0,0]))*mat.get('extensions',{}).get('KHR_materials_emissive_strength',{}).get('emissiveStrength',1)
        if idx:glow*=s['glow'][name]/samples[0]['glow'][name]
        prog['emit'].value=tuple(glow*.81)
        prog['morph'].value=tuple(([s[k.lower()] for k in keys]+[0.,0.])[:2])
        vao.render()
    finish.use();ctx.disable(gl.DEPTH_TEST)
    surface.build_mipmaps(max_level=7)
    quad.render(vertices=3)
    return finish.read(components=3)
if len(sys.argv)>1:
    for arg in sys.argv[1:]:
        img=Image.frombytes('RGB',(W,H),render(int(arg)-1),'raw','RGB',0,-1)
        img.save('/tmp/vesper-f'+arg+'.png')
else:
    pipe=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-vf','vflip','-pix_fmt','yuv420p','-vcodec','libx264','-preset','veryfast','-threads','2','-crf','15','-movflags','+faststart',str(folder/'Vesper_Idle.mp4')],stdin=subprocess.PIPE)
    for i in range(144):
        pipe.stdin.write(render(i))
        if i%24==0:print('Rendered',i+1,flush=True)
    pipe.stdin.close();assert pipe.wait()==0
