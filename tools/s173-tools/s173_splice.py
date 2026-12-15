from pathlib import Path
p = Path(r'Z:\proshivka\emulator\emulator\prepare_z50.py')
t = p.read_bytes().decode('utf-8')
nl = '\r\n' if '\r\ndef main():\r\n' in t else '\n'
print('newline', repr(nl), 'lines', t.count('\n'), 'cr', t.count('\r'))
f = Path(__file__).with_name('s173_func.py').read_text(encoding='utf-8').replace('\n', nl)
assert 'def z50_ppc_frame_model' not in t
a = nl + 'def main():' + nl
assert t.count(a) == 1
t = t.replace(a, nl + f + 'def main():' + nl)
b = '            text = z50_vclock_pause(text)' + nl
assert t.count(b) == 1
t = t.replace(b, b + '            text = z50_ppc_frame_model(text)' + nl)
p.write_bytes(t.encode('utf-8'))
print('ok')
