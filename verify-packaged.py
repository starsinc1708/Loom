import os
import pathlib
import subprocess
import sys
import tempfile

exe = pathlib.Path(sys.argv[1]).resolve()
source = '''import theme
state picked = [9] from theme.components(.text)
state reportScale = 7 from theme.scale()
state key = -987 from theme.key()
Rect().fillWidth().frame(height: 40).onMenu { emit("probe", picked == nil, picked[0], reportScale, key == nil) }
'''
with tempfile.TemporaryDirectory() as tmp:
    folder = pathlib.Path(tmp)
    doc = folder / 'theme-probe.loom'
    doc.write_text(source, encoding='utf-8')
    for scale in (1, 2):
        shot = folder / ('probe-%s.png' % scale)
        p = subprocess.run([str(exe), str(doc), '--size', '120x40', '--scale', str(scale), '--verbose', '--menu', '50,20', '--shot', str(shot)], text=True, capture_output=True, timeout=90, check=True)
        outs = [s for s in (p.stdout+'\n'+p.stderr).splitlines() if s.startswith('LoomDesktop: event probe(')]
        if outs != [f'LoomDesktop: event probe(false, 0, {scale}, false)'] or not shot.is_file():
            raise SystemExit(f'Unexpected output at {scale}x: {outs}')
        print(outs[0])
