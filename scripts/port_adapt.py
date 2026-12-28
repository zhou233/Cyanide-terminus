import re, sys
up = open('/tmp/upstream.m').read()
target_path = 'Cyanide/terminus/sources/krw/duo_milestone.m'
t = open(target_path).read()
if 'static BOOL RCQuiesceTransport' in t:
    print('already present'); sys.exit(0)
m = re.search(r'^.*kRCDuoHelperTransportTimeoutMs\s*=.*;$', up, re.M)
const = m.group(0) if m else 'static const uint32_t kRCDuoHelperTransportTimeoutMs = 5000;'
print('CONST:', const)
i = up.find('static BOOL RCQuiesceTransport')
assert i >= 0, 'RCQuiesceTransport not found upstream'
j = up.find('{', i); depth = 0; k = j
while k < len(up):
    if up[k] == '{': depth += 1
    elif up[k] == '}':
        depth -= 1
        if depth == 0: break
    k += 1
func = up[i:k+1]
print('FUNC:\n', func)
insert = const + '\n\n' + func + '\n\n'
anchor = '// BEGIN dummy accounting guard'
if anchor in t:
    t = t.replace(anchor, insert + anchor, 1)
else:
    anchor2 = 'static uint64_t gRCDuoHiddenDummy;'
    assert anchor2 in t
    t = t.replace(anchor2, insert + anchor2, 1)
open(target_path, 'w').write(t)
print('INSERTED')
