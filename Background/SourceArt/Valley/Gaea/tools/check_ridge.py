"""Offline continuity and architecture checks for Pass 3. Run with Blender Python."""
import ast, math, pathlib, sys
from math import sin, cos
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import compose

source = compose.HERE.parents[2]/'Content'/'Python'/'valley.py'
module = ast.parse(source.read_text(encoding='utf-8'))
for node in module.body:
    if isinstance(node, ast.FunctionDef) and node.name in ('smooth','noise','shore','H'):
        exec(compile(ast.Module(body=[node],type_ignores=[]),str(source),'exec'))
    if isinstance(node,ast.Assign) and getattr(node.targets[0],'id','')=='ROUTES':
        routes = ast.literal_eval(node.value)

x,y = np.meshgrid(np.arange(-300.,301.,4),np.arange(-302.,301.,4))
h = np.vectorize(H,otypes=[float])(x,y)
delta = np.abs(compose.H(x,y)-h)
print('Maximum height discrepancy (m)', delta.max())
assert delta.max()<1e-6
for (x0,y0),(x1,y1),width,dz in routes:
    n = math.ceil(math.dist((x0,y0),(x1,y1)))
    x,y = np.linspace(x0,x1,n+1),np.linspace(y0,y1,n+1)
    grade = np.abs(np.diff(compose.H(x,y)))/np.hypot(np.diff(x),np.diff(y))
    print((x0,y0), (x1,y1), 'grade',round(100*max(grade),2))
    if (x0,y0)!=(18,26):
        assert max(grade)<=.125
assert all(H(x,115)==0 for x in range(-4,5))
z = np.load(compose.OUT/'PP_Backdrop_Height.npy')
assert np.isfinite(z).all() and z.shape==(2049,2049)
print('Height range (m)',z.min(),z.max())
