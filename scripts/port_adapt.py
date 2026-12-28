import re, sys
up = open('/tmp/upstream.m').read()
target_path = 'Cyanide/terminus/sources/krw/duo_milestone.m'
t = open(target_path).read()
m = re.search(r'^.*kRCDuoHelperTransportTimeoutMs\s*=.*;$', up, re.M)
const = m.group(0).strip() if m else 'static const uint32_t kRCDuoHelperTransportTimeoutMs = 5000;'
print('CONST:', const)
i = up.find('static BOOL RCQuiesceTransport')
assert i >= 0
j = up.find('{', i)
proto = up[i:j].strip() + ';'
print('PROTO:', proto)
print('target def at', t.find('static BOOL RCQuiesceTransport'), 'const at', t.find('kRCDuoHelperTransportTimeoutMs'), 'anchor at', t.find('// BEGIN dummy accounting guard'))
parts = []
if 'kRCDuoHelperTransportTimeoutMs =' not in t:
    parts.append(const)
if 'static BOOL RCQuiesceTransport' in t:
    parts.append(proto)
else:
    depth = 0; k = j
    while k < len(up):
        if up[k] == '{': depth += 1
        elif up[k] == '}':
            depth -= 1
            if depth == 0: break
        k += 1
    parts.append(up[i:k+1])
insert = '\n\n'.join(parts) + '\n\n'
anchor = '// BEGIN dummy accounting guard'
assert anchor in t
t = t.replace(anchor, insert + anchor, 1)
open(target_path, 'w').write(t)
print('INSERTED', insert)
