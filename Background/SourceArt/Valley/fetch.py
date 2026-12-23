"""Fetch the selected CC0 source files from Poly Haven and ambientCG."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import zipfile
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parent
MODELS = {'coastal_cliff_02':'2k', 'coast_rocks_02':'2k', 'rock_face_02':'2k',
          'boulder_01':'1k', 'shrub_01':'1k', 'grass_medium_02':'1k'}
SURFACES = ['Ground091','Gravel028']

def download(url, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        part = dest.with_suffix(dest.suffix + '.part')
        subprocess.run(['curl.exe','-fsSL','--proto','=https','--retry','2',
                        '--max-time','100','--max-filesize','100000000',
                        '-A','ValleySourceArt/1.0 (local game environment asset staging)',
                        '-o',str(part),url],check=True)
        part.rename(dest)
    return dict(file=dest.relative_to(ROOT).as_posix(),url=url,bytes=dest.stat().st_size,
                sha256=hashlib.sha256(dest.read_bytes()).hexdigest())

def collect(key):
    if key in MODELS:
        size = MODELS[key]
        folder = ROOT / 'PolyHaven' / key
        base = f'https://dl.polyhaven.org/file/ph-assets/Models/gltf/{size}/{key}/'
        name = f'{key}_{size}.gltf'
        files = [download(base + name,folder / name)]
        doc = json.loads((folder / name).read_bytes())
        for item in doc['buffers'] + doc['images']:
            rel = item['uri']
            if not re.fullmatch(r'(?:textures/)?[a-zA-Z0-9_-]+\.(?:bin|jpg|png|jpeg)',rel):
                raise ValueError(rel)
            url = base + rel
            if rel.startswith('textures/'):
                url = base.replace('/gltf/','/jpg/') + Path(rel).name
            files.append(download(url,folder / rel))
            if 'byteLength' in item:
                assert files[-1]['bytes'] == item['byteLength']
        page = 'https://polyhaven.com/a/' + key
    else:
        name = key + '_2K-JPG.zip'
        dest = ROOT / 'ambientCG' / name
        files = [download('https://ambientcg.com/get?file=' + name,dest)]
        with zipfile.ZipFile(dest) as archive:
            assert archive.testzip() is None
            for channel in ['Color','NormalDX','Roughness']:
                filename = f'{key}_2K-JPG_{channel}.jpg'
                target = dest.parent / key / filename
                target.parent.mkdir(exist_ok=True)
                if not target.exists():
                    target.write_bytes(archive.read(filename))
        page = 'https://ambientcg.com/view?id=' + key
    print(key, sum(f['bytes'] for f in files), flush=True)
    return dict(asset=key,source=page,license='CC0-1.0',files=files)

if __name__ == '__main__':
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = [pool.submit(collect,k) for k in [*MODELS,*SURFACES]]
    data = [job.result() for job in results]
    (ROOT / 'sources.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
