#!/usr/bin/env python3
"""The dummy thread is hidden from CPU accounting before its mutex is forged,
and its options are restored before it is terminated."""
import pathlib, re, subprocess, sys, tempfile
SRC = pathlib.Path(__file__).resolve().parents[2] / "Cyanide/terminus/sources/krw/duo_milestone.m"
text = SRC.read_text()
guard = text.split("// BEGIN dummy accounting guard", 1)[1].split("\n", 1)[1].split("// END dummy accounting guard")[0]

# Order in the handoff: hide, then the store that forges the owner.
dance = text[text.index("static BOOL RCSetExceptionPortWithTRODance(\n    uint64_t selfTask"):]
hide = dance.index("RCDuoHideDummyFromAccounting(dummyThread, logger, error)) goto cleanup;")
assert hide < dance.index("*dummyMutexSafe = NO;\n    RCLog") < dance.index("RCDuoWorkerIOTROBegin(")
# Every place that terminates the dummy restores it first.
ends = [m.start() for m in re.finditer(r"thread_terminate\(dummy(Mach|ThreadMach)\)", text)]
assert len(ends) == 3
for end in ends:
    assert "RCDuoUnhideDummy(dummyThread, logger)" in text[end - 700:end], text[end - 200:end]

HARNESS = r'''
#import <Foundation/Foundation.h>
typedef void (^krw_log_block_t)(NSString *);
enum { RCThreadIdleOption = 0x80 };
static const uint32_t kRCDuoHelperTransportTimeoutMs = 1;
static struct { uint32_t thread_options; } kKRWDuoRemoteCallOffsetsCurrent = { 0xc8 };
static uint64_t gWord; static BOOL gOpen, gFailWrite, gDropWrite, gFailDrain; static int gDrains;
static NSError *RCError(NSInteger c, NSString *m) { return [NSError errorWithDomain:@"t" code:c userInfo:@{NSLocalizedDescriptionKey: m}]; }
static void RCLog(krw_log_block_t l, NSString *f, ...) {}
static BOOL RCReadSessionBegin(NSError **e, NSString *l) { assert(!gOpen); gOpen = YES; return YES; }
static BOOL RCReadSessionEnd(NSError **e, NSString *l) { assert(gOpen); gOpen = NO; return YES; }
static BOOL RCRead64(uint64_t a, uint64_t *v, NSError **e, NSString *l) { assert(gOpen && a == 0x10c8); *v = gWord; return YES; }
static BOOL RCWrite64(uint64_t a, uint64_t v, NSError **e, NSString *l) {
    assert(!gOpen && a == 0x10c8); if (gFailWrite) { if (e) *e = RCError(1, l); return NO; } if (!gDropWrite) gWord = v; return YES; }
static BOOL RCQuiesceTransport(uint32_t t, krw_log_block_t g, NSError **e, NSString *p) { gDrains++; return !gFailDrain; }
GUARD
int main(void) {
    const uint64_t original = 0x1234567800000002ULL; NSError *e = nil;
    gWord = original;
    assert(RCDuoHideDummyFromAccounting(0x1000, nil, &e) && gWord == (original | 0x80) && !gOpen);
    assert(RCDuoUnhideDummy(0x2000, nil) && gWord == (original | 0x80));   // another thread
    assert(RCDuoUnhideDummy(0x1000, nil) && gWord == original && gDrains == 1);
    assert(RCDuoUnhideDummy(0x1000, nil) && gDrains == 1);                 // nothing left to do
    gDropWrite = YES;                                                      // the store never lands
    assert(!RCDuoHideDummyFromAccounting(0x1000, nil, &e) && e && !gOpen);
    gDropWrite = NO; assert(RCDuoUnhideDummy(0x1000, nil) && gWord == original);
    assert(RCDuoHideDummyFromAccounting(0x1000, nil, &e));
    gFailWrite = YES; assert(!RCDuoUnhideDummy(0x1000, nil));              // keep the thread
    gFailWrite = NO; gFailDrain = YES; assert(!RCDuoUnhideDummy(0x1000, nil));
    gFailDrain = NO; assert(RCDuoUnhideDummy(0x1000, nil) && gWord == original);
    assert(RCDuoUnhideDummy(0, nil));
    puts("dummy guard OK"); return 0;
}
'''
with tempfile.TemporaryDirectory() as tmp:
    m = pathlib.Path(tmp) / "t.m"; m.write_text(HARNESS.replace("GUARD", guard))
    subprocess.run(["clang", "-fobjc-arc", "-UNDEBUG", "-framework", "Foundation", str(m), "-o", tmp + "/t"], check=True)
    sys.exit(subprocess.run([tmp + "/t"]).returncode)
