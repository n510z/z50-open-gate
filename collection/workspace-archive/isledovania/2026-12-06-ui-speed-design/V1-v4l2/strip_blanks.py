import re, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

path = sys.argv[1]
with open(path, encoding='utf-8') as f:
    lines = f.read().split('\n')

pat = re.compile(r'^(\s*[-*] |\s*\d+\. )')
out, in_fence = [], False
i = 0
while i < len(lines):
    ln = lines[i]
    if ln.lstrip().startswith('```'):
        in_fence = not in_fence
        out.append(ln); i += 1; continue
    if (not in_fence and ln == '' and out and pat.match(out[-1]) and i + 1 < len(lines)
            and pat.match(lines[i + 1])):
        i += 1  # drop blank line between two list items
        continue
    out.append(ln); i += 1

with open(path, 'w', encoding='utf-8', newline='') as f:
    f.write('\n'.join(out))
print('lines now:', len(out))
