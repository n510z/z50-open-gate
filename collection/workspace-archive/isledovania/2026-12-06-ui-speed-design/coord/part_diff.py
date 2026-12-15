# Show how an agent report changed since it was assembled into the final document.
# Usage: python -I part_diff.py <final.md> "<## Часть N.>" <current REPORT-RU.md>
import sys
import difflib
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
doc = Path(sys.argv[1]).read_text(encoding='utf-8').replace('\u00a0', ' ')
head = sys.argv[2]
new = Path(sys.argv[3]).read_bytes().decode('utf-8-sig').replace('\r\n', '\n').replace('\r', '\n').replace('\u00a0', ' ')

lines = doc.split('\n')
starts = [i for i, l in enumerate(lines) if l.startswith(head)]
assert len(starts) == 1, starts
s = starts[0] + 1
assert lines[s] == '' and lines[s + 1].startswith('> Приведён дословно'), lines[s:s + 2]
e = next((i for i in range(s, len(lines)) if lines[i].startswith('## Часть ')), len(lines))
body = lines[s + 2:e]
while body and body[-1].strip() in ('', '---'):
    body.pop()
if body and not body[0].strip():            # blank line between the note and the body
    body.pop(0)

old = '\n'.join(body).rstrip('\n')
new = new.rstrip('\n')
d = list(difflib.unified_diff(old.split('\n'), new.split('\n'), 'assembled', 'current', lineterm='', n=0))
print('\n'.join(d) if d else 'NO CHANGES')
print('old lines', old.count('\n') + 1, 'new lines', new.count('\n') + 1)
