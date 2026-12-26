"""TEST #29. Offline rule-table comparison, no wallets or network. python3 -IB 03-逐格核对.py [--write]"""
import sys,hashlib,runpy,itertools,csv,io,collections,subprocess,pathlib
P=pathlib.Path(__file__).resolve().parent
if not __debug__:sys.exit("assertions required")
phases="I X X= Y H= H+ V V= V+ D D= D+ W W= W+ C L F M".split()
actions="普通入金 改选卖方 改罚没去向 接包 延履约期 延验收期 声明交付 发起争议 明确加价 部分降价 降至零 取消 主动付款 凭授权结清 超时结清 超时罚没 部分退押 全退押 履约公共退款 到期释放".split()
live={'X','V','D'}
def direct(p,u,e,q,r,z,s,m,a):
    if p in ('C','L','F','M'):return
    if not all(0<=v<2**256 for v in (e,q)) or a in (0,8) and e>2**256-21:return
    if p!='I' and not s or r and (not e or p not in live) or p.startswith('W') and (e or not q):return
    if not m and a in (3,8,9,10,11,12,13,16,17):return
    if z and (a in (0,8) or a==3 and q):return
    b=u=='B';seller=u=='S' and s
    oldQ=q if p!='I' else 0
    state=p[0];E=e;Q=oldQ;R=int(r);d=t=f=w=back=price=loss=slash=0;clock='keep'
    if a==0 and p=='I':E+=20;d=20
    elif a in (1,2) and p=='I' and b:pass
    elif a==3 and p=='I' and seller:Q=t=q;state='X';clock='startX'
    elif a==4 and p=='X' and b:clock='extendX'
    elif a==5 and p in ('X','V') and seller:clock='extendV'
    elif a==6 and p=='X' and seller:state='V';clock='startV'
    elif a==7 and p=='V' and b:state='D';clock='startD'
    elif a==8 and b and p in live:E+=20;d=20;R=1
    elif a==9 and seller and p in live and e>1:E-=1;back=1;R=0
    elif (a==10 and e and seller and p in live) or (a==11 and (p=='I' and (b or seller) or p in live and seller)):
        back=e;E=R=0;state='W' if Q else 'C';clock='freeze' if Q else 'clear'
    elif a==12 and b and p in live|{'X=','Y'} or a==13 and seller and r and p in live or a==14 and p in ('V=','V+'):
        f=e*250//10000;price=e-f;w=Q;state='L'
    elif a==15 and p in ('D=','D+'):loss=e;slash=Q;state='F'
    elif a==16 and b and p in live|{'W'} and Q>1:w=1;Q-=1
    elif a==17 and b and p in live|{'W'} and Q>0:
        w=Q;Q=0
        if p=='W':state='C'
    elif a==11 and b and p in ('X=','Y') or a==18 and p in ('H=','H+'):back=e;slash=Q;state='M'
    elif a==19 and p in ('W=','W+'):w=Q;state='C'
    else:return
    if state in ('C','M','L','F'):E=Q=R=0;clock='clear'
    assert e+d==E+back+price+f+loss and oldQ+t==Q+w+slash
    assert not R or (state in live and E>0)
    return (state,E,Q,R,d,t,back,price,f,w,loss,slash,clock)

def old(p,u,e,q,r,z,s,m,a):
    if a>15 or p in ('C','M','F','L') or p.startswith('W'):return False
    if not m and a in (8,9,10,11,12,13):return False
    if z and a in (0,8):return False
    if p=='I':return a==0 or u=='B' and a in (1,2,11) or u=='S' and s and a in (3,11)
    if p in ('X=','Y','H=','H+'):return a==11 and u!='O' or a==12 and u=='B'
    if p in ('V=','V+'):return a==14
    if p in ('D=','D+'):return a==15
    if u=='B':return a in (8,12) or a==4 and p=='X' or a==7 and p=='V'
    if u=='S':return a==11 or a==5 and p in ('X','V') or a==6 and p=='X' or a==9 and e>1 or a==10 and e>0 or a==13 and bool(r)
    return False

def states():
    for p,u,e,q,r,z,s,m in itertools.product(phases,'BSO',(0,1,2,100),(0,1,2,20),range(2),range(2),range(2),range(2)):
        if (p in phases[1:15] and not s) or r and (p not in live or not e):continue
        if p.startswith('W') and (e or not q) or p in ('C','M','L','F') and (e or q):continue
        yield p,u,e,q,r,z,s,m

def check_old():
    src=P/'TEST-25-baseline.csv'
    data=src.read_bytes() if src.exists() else subprocess.check_output(['git','show','d70448d7:TESTS/formal/model25/permissions/baseline.csv'],cwd=P)
    assert hashlib.sha256(data).hexdigest()=='3e12dc3a98f621f9725868c96b93bd6ae1a0cba54594f751d69eae5f0ceea5c5'
    rows=list(csv.reader(io.StringIO(data.decode('utf-8-sig'))))[1:]
    pp=dict(zip('待接包 履约期内 履约到期未交付 验收期内 验收到期 争议期内 争议到期 已结清 已取消 已罚没'.split(),'I X X= V V= D D= L C F'.split()))
    ok=0
    for p,u,e,r,z,a,y,_ in rows:
        o=old(pp[p],{'买方':'B','当前卖方':'S','其他人':'O'}[u],int(e),0,r=='有',z=='是',1,1,actions.index(a))
        assert o==(y=='允许');ok+=int(o)
    assert len(rows)==2880 and ok==266
    print('TEST #25 baseline',len(rows),ok)
def test():
    check_old()
    inv=runpy.run_path(str(P/'05-独立反推.py'))['infer']
    for amt in (0,2**256-21,2**256-20,2**256-1):
        for phase,act in [('I',0),('V',8)]:
            key=(phase,'B',amt,0,0,0,1,1,act)
            assert direct(*key)==inv(*key)
            assert bool(direct(*key))==(amt<=2**256-21)
    head='阶段 角色 E 押额 R 暂停 指派 匹配 动作号 动作 旧允许 新允许 后态 E后 Q后 R后 新价入 新押入 B退款 S净收 费 S退押 罚价 罚押 时钟'.split()
    rows=['\t'.join(head)]
    allowed=collections.Counter();mismatch=[];diff=collections.Counter()
    for state in states():
        p,u,e,q,r,z,s,m=state
        choices=[]
        for a,n in enumerate(actions):
            key=state+(a,)
            one=direct(*key);two=inv(*key)
            if one!=two:mismatch.append((key,one,two))
            if one:
                allowed[a]+=1;choices.append(a)
                post,E,Q,R,d,t,b,net,f,w,l,k,clk=one
                assert all(v>=0 for v in one[1:-1])
                if post in ('C','M','L','F'):assert not E+Q+R and clk=='clear'
                if post=='W':assert not E+R and Q>0
                if post!='L':assert not f+net
                for same,lock,overlap in itertools.product(range(2),repeat=3):
                    books=collections.Counter()
                    g='P' if same else 'G'
                    for coin,who,value in [('P','B',b),('P','S',net),('P','S' if overlap else 'fee',f),(g,'S',w),('P','Lock' if lock else 'Donate',l),(g,'Lock' if lock else 'Donate',k)]:
                        books[coin,who]+=value
                    for token in set(['P',g]):
                        due=(e+d-E if token=='P' else 0)+((q if p!='I' else 0)+t-Q if token==g else 0)
                        assert sum(v for (c,_),v in books.items() if c==token)==due
            prior=old(*key) if not p.startswith('W') and p!='M' and a<16 else None
            diff['新增动作或状态' if prior==None else '增权' if one and not prior else '收紧' if not one and prior else '同判']+=1
            out=one if one else (p,e,0 if p=='I' else q,r,0,0,0,0,0,0,0,0,'reject')
            rows.append('\t'.join(map(str,key+(n,'—' if prior is None else int(prior),int(bool(one)))+out)))
        if p in ('C','L','F','M'):assert not choices
        if p in ('H=','H+','V=','V+','D=','D+','W=','W+'):
            assert choices==[{'H':18,'V':14,'D':15,'W':19}[p[0]]]
        if p in ('X=','Y'):assert choices==([11,12] if u=='B' and m else [])
    print('TEST rows',len(rows)-1,'unique',len(set(rows))-1,'allowed',sum(allowed.values()),'reject',len(rows)-1-sum(allowed.values()),'mismatch',len(mismatch),'nonempty',len(allowed))
    print('TEST witnesses',dict(sorted(allowed.items())));print('TEST delta',dict(diff))
    if mismatch:print(mismatch[:4])
    assert not mismatch and len(rows)==len(set(rows)) and len(allowed)==20 and min(allowed.values())>0
    raw=('\n'.join(rows)+'\n').encode('utf-8-sig')
    path=P/'04-全量真值表.tsv'
    if '--write' in sys.argv:
        with path.open('xb')as f:f.write(raw)
    if path.exists():assert path.read_bytes()==raw
    print('TEST table SHA256',hashlib.sha256(raw).hexdigest())
if __name__=='__main__':test()
