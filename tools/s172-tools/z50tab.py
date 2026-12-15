BASE = 0x10020000
data = open(r'Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin', 'rb').read()
t = 0x11391fd0 - BASE
for i in range(56):
    r = data[t + i * 24:t + i * 24 + 24]
    print(f'{i:2d} 0x{i:02x}: ' + ' '.join(f'{b:02x}' for b in r))
