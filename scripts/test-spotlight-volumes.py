# Test the real shell script with stubbed disk/index/privilege commands.
from pathlib import Path
import tempfile, subprocess, plistlib, os
source=Path(__file__).resolve().parents[1]/'dot_local/bin/executable_spotlight-volumes'
uuid='BFD7CCE0-EEE0-4E19-A20E-AAD6AA6741DC'
with tempfile.TemporaryDirectory(prefix='spotlight-check-') as tmp:
 p=Path(tmp)
 (p/'info.plist').write_bytes(plistlib.dumps({'VolumeUUID':uuid,'MountPoint':'/Volumes/vault 1'}))
 mocks={
 'diskutil': '#!/bin/bash\n[ "$CASE" = absent ] && exit 1\ncat "$FIXTURE/info.plist"\n',
 'mdutil': '''#!/bin/bash
if [ "$1" = -i ]; then printf '%s\\n' "$@" >> "$FIXTURE/mutations"; touch "$FIXTURE/enabled"; exit 0; fi
if [ "$CASE" = unknown ]; then echo 'Spotlight server is disabled.'; exit 0; fi
if [ "$CASE" = enabled ] || [ -f "$FIXTURE/enabled" ]; then echo 'Indexing enabled.'; else echo 'Indexing disabled.'; fi
''',
 'sudo': '#!/bin/bash\n[ "$CASE" = denied ] && exit 1\n[ "$1" = -n ] && shift\nexec "$@"\n'}
 script=source.read_text()
 for name,body in mocks.items():
  f=p/name; f.write_text(body); f.chmod(0o755)
  script=script.replace(('/usr/sbin/' if name=='diskutil' else '/usr/bin/')+name,str(f))
 (p/'script').write_text(script)
 for case,mode,content,code,mutates in [
  ('enabled','--apply',uuid,0,False),('disabled','--apply',uuid,0,True),
  ('disabled','--apply-noninteractive',uuid,0,True),('denied','--apply-noninteractive',uuid,1,False),
  ('disabled','--status',uuid,1,False),('absent','--apply',uuid,0,False),
  ('unknown','--apply',uuid,1,False),('empty','--apply','',0,False),
  ('invalid','--apply',uuid+'\ninvalid-path',2,False)]:
  for name in ['enabled','mutations']: (p/name).unlink(missing_ok=True)
  (p/'config').write_text(content+'\n')
  r=subprocess.run(['/bin/bash',str(p/'script'),mode,str(p/'config')],env={**os.environ,'CASE':case,'FIXTURE':str(p)},capture_output=True,text=True)
  assert r.returncode==code,(case,r.returncode,r.stdout,r.stderr)
  assert (p/'mutations').exists()==mutates,(case,r.stdout,r.stderr)
  if mutates: assert (p/'mutations').read_text()=='-i\non\n/Volumes/vault 1\n'
  print('PASS',case,mode)
