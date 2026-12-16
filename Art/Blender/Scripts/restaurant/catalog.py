"""Bundle the exported GLB geometry and shared textures into one offline WebGL viewer."""
from pathlib import Path
from base64 import b64encode
import struct, sys, json, re

folder = Path(sys.argv[1])
rows = json.loads((folder/'report.json').read_text())
tables = []
for r in rows:
    name = r['name']
    blob = (folder/r['category']/name/(name+'.glb')).read_bytes()
    size = struct.unpack_from('<I',blob,12)[0]
    doc = json.loads(blob[20:20+size])
    offset = 28+size
    prim, = doc['meshes'][0]['primitives']
    def field(idx):
        acc = doc['accessors'][idx]
        view = doc['bufferViews'][acc['bufferView']]
        assert 'byteStride' not in view and acc.get('byteOffset',0)==0
        start = offset+view.get('byteOffset',0)
        return b64encode(blob[start:start+view['byteLength']]).decode()
    attrs = [field(prim['attributes'][key]) for key in ['POSITION','NORMAL','TEXCOORD_0']]
    assert doc['accessors'][prim['indices']]['componentType']==5123
    r['data'] = attrs+[field(prim['indices'])]
    r['label'] = re.sub('([a-z])([A-Z])',r'\1 \2',r['label'])
    tables.append(r)
template = Path(__file__).with_name('viewer.html').read_text()
for tile in ['BaseColor','ORM']:
    template = template.replace('@@'+tile+'@@',b64encode((folder/'Textures'/f'T_Trattoria_{tile}.png').read_bytes()).decode())
Path(sys.argv[2]).write_text(template.replace('/*MODELS*/[]',json.dumps(tables,separators=(',',':'))))
