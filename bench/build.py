"""Bundle the box station model and Three.js as one offline HTML file."""
from pathlib import Path
import base64, gzip, json, os, subprocess
os.chdir(Path(__file__).resolve().parent)
deps=Path(os.environ.get('NODE_PATH','node_modules')).resolve()
os.environ['NODE_PATH']=str(deps)
subprocess.run([deps/'.bin/esbuild','live.js','--bundle','--minify','--outfile=dist/live.js'],check=True)
models=dict(model=base64.b64encode(gzip.compress(Path('../cad/models/station.glb').read_bytes(),mtime=0)).decode(),profiles=json.loads(Path('../profiles.json').read_text()))
script=Path('dist/live.js').read_text().replace('</script','<\\/script')
page=Path('template.html').read_text()+'<!--'+(deps/'three/LICENSE').read_text()+'-->'
Path('dist/index.html').write_text(page+'<script>const models='+json.dumps(models)+'</script><script>'+script+'</script></html>')
