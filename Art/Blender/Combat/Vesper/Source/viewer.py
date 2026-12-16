"""Bundle the exported GLB into an offline orbit viewer."""
import base64, json, struct, sys
from pathlib import Path
src=Path(__file__).resolve().parent
data=(src.parent/'SM_Combat_Vesper_Draft.glb').read_bytes()
length=struct.unpack_from('<I',data,12)[0]
glb=json.loads(data[20:20+length])
triangles=sum(glb['accessors'][p['indices']]['count']//3 for p in glb['meshes'][0]['primitives'])
html=(src/'viewer.html').read_text().replace('@@COUNT@@',format(triangles,','))
Path(sys.argv[1]).write_text(html.replace('@@GLB@@',base64.b64encode(data).decode('ascii')))
