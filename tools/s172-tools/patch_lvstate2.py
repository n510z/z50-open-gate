p = r'Z:\proshivka\emulator\tools\z50_usb\z50_debug.py'
t = open(p, encoding='utf-8', newline='').read()
old = "('app_lv_object',0xc2387c80,0x50,'ram'),"
assert t.count(old) == 1
if 'settings_snap' not in t:
    t = t.replace(old, old +
        "\n            ('settings_snap',0xc238692c,0x10,'ram'),       # 0x10144130: settings 0x1524, 0x158e (photo/movie), 0x1581..."
        "\n            ('key_store',0xc1f94b84,0x30,'ram'),           # MCU key store (word 9 = lever byte 0x57)", 1)
    open(p, 'w', encoding='utf-8', newline='').write(t)
    print('patched')
else:
    print('already')
