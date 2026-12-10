import pathlib,re,shutil,sys,json,hashlib
ROOT=pathlib.Path.cwd()
sys.path.insert(0,str(ROOT/'TESTS/formal'))
from extract_model import block_end
kind=sys.argv[1]
dest=pathlib.Path(sys.argv[2])
if kind=='p5':
 model='NESPCoreEscrowModel.sol';spec='EscrowLedgerSpec.sol';harness='EscrowLedgerHarness';contract='SpecLedgerTimeoutForfeit';entry='timeoutForfeit'
else:
 model='NESPCoreModel.sol';spec='DirectCreateSpec.sol';harness='AnyStateHarness';contract='SpecTimeoutPayouts';entry='timeoutSettle'
src=(ROOT/'TESTS/formal/generated'/model).read_text()
units={}
for m in re.finditer(r'^    (function|modifier) (\w+)\s*\(',src,re.M):
 end=block_end(src,m.start());units[m.group(2)]=(m.start(),end,src[m.start():end])
keep=set();todo=[entry]
while todo:
 name=todo.pop()
 if name in keep:continue
 keep.add(name)
 text=units[name][2]
 todo.extend(n for n in units if re.search(r'\b'+n+r'\b',text) and n!=name)
chunks=src
for n,(start,end,text) in sorted(units.items(),key=lambda p:p[1][0],reverse=True):
 if n not in keep:chunks=chunks[:start]+chunks[end:]
specsrc=(ROOT/'TESTS/formal'/spec).read_text()
first=re.search(r'^abstract contract ',specsrc,re.M).start()
selected=specsrc[:first]
for c in (harness,contract):
 m=re.search(r'^(?:abstract )?contract '+c+r'\b',specsrc,re.M)
 selected+=specsrc[m.start():block_end(specsrc,m.start())]+'\n'
for variant in ['baseline','sliced']:
 d=dest/variant
 (d/'TESTS/formal/generated').mkdir(parents=True,exist_ok=True)
 (d/'TESTS/formal/generated'/model).write_text(src if variant=='baseline' else chunks)
 (d/'TESTS/formal'/spec).write_text(selected)
 for p in ['CONTRACTS/core/Types.sol','CONTRACTS/interfaces/INESPEvents.sol']:
  (d/p).parent.mkdir(parents=True,exist_ok=True);shutil.copy(ROOT/p,d/p)
report={'kind':kind,'model':model,'spec':spec,'contract':contract,'kept_model_units':sorted(keep),
 'spec_sha256':hashlib.sha256(selected.encode()).hexdigest(),
 'kept_sha256':{n:hashlib.sha256(units[n][2].encode()).hexdigest() for n in keep},
 'removed_only_unreferenced_internal_units':True}
(dest/'slice.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
