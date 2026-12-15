import json, sys
j = json.load(open(sys.argv[1], encoding='utf-8'))
print('checkpoint_wall_s', j.get('checkpoint_wall_s'))
for d in j['samples']:
    print('t=%3s lv=%s step=0x%02x fc=%s mp=%s flag1=%s lvsvc=%s f85c=%s' % (d['t'], d['lv_lock'], d['startlv_step'], d['mode_fc_c18c05fb'], d['movie_prep_c18c0609'], d['event_flags1_c20115b0'], d['lvsvc_c23879a4'], d['flag_c296e85c']))
print('hits', {k: v for k, v in j.get('bp_hits_20s', {}).items() if v})
print('first', j.get('bp_first_hit_s'), 'other', j.get('bp_stop_other'))
print('counts', {k: v for k, v in j['log_counts'].items() if v})
print('--key'); print('\n'.join(j['log_key_lines']))
print('--ppc'); print('\n'.join(j['log_ppc_first']))
print('--tail'); print('\n'.join(j['log_tail'][-12:]))
