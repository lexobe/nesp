"""TEST 33 adapter bindings. Structural checks only, see the proof report."""
from collections import Counter
import re
from TESTAst29 import check
from TESTBinding29 import walk

# Binding of observable entry points to pure actions, including which observation is relevant.
ROUTES = {
    'depositEscrow': '0,amount,true', 'createAndDeposit': '0,amount,true',
    'setContractor': '1,0,true', 'setForfeitPolicy': '2,0,true',
    'acceptOrder': '3,0,expected==termsHash(id)',
    'extendDue': '4,0,true', 'extendReview': '5,0,true', 'markReady': '6,0,true',
    'raiseDispute': '7,0,true', 'increasePrice': '8,amount,expected==exposureHash(id,false)',
    'returnPrice': '9,amount,expectedE==_orders[id].escrow',
    'cancelOrder': '11,0,expected==termsHash(id)',
    'settle': '12,0,phaseOf(id)==expectedPhase&&expectedE==_orders[id].escrow',
    'timeoutSettle': '14,0,true', 'timeoutForfeit': '15,0,true',
    'releaseBond': '16,amount,expectedQ==_orders[id].bond',
    'timeoutDelivery': '18,0,true', 'increaseBond': '20,amount,expected==exposureHash(id,true)',
    'propose': '21,0,observed==termsHash(id),x,y',
    'acceptProposal': '22,0,observed==termsHash(id)',
    'withdrawProposal': '23,0,observed==termsHash(id)',
    'lateRefund': '24,0,expectedE==_orders[id].escrow'
}


def verify(adapter, source, functions):
    def text(n):
        i,length,file = map(int,n['src'].split(':'))
        check(file==adapter['id'],'file')
        return re.sub(r'\s+','',source[i:i+length].decode())
    root, = [n for n in adapter['AST']['nodes'] if n['nodeType']=='ContractDefinition']
    check(root['name']=='TESTNESP33' and not root['baseContracts'],'contract')
    fns = {}
    for n in root['nodes']:
        if n['nodeType'] in ('FunctionDefinition','ModifierDefinition'):
            k = n['name'] or n['kind']
            check(k not in fns and n['body'],k)
            fns[k]=n
    rows = {name:[text(s) for s in f['body']['statements']] for name,f in fns.items()}
    check(rows['guarded']==['if(busy!=1||msg.sender==address(0))revertInvalid()','busy=2','_','busy=1'],'reentry')
    check(rows['onlyGov']==['if(msg.sender!=governance)revertInvalid()','_'],'gov')
    check(rows['_run']==['Proposalstoragep=offers[id]','_apply(id,action,amount,matches,p.x,p.y)'],'offer data')
    check(rows['termsHash']==['returnkeccak256(abi.encode(VERSION,block.chainid,address(this),id,_orders[id],offers[id]))'],'identity')
    check('offers' not in text(fns['exposureHash']['body']) and 'revision' not in text(fns['exposureHash']['body'])
          and 'phaseOf(id)' in text(fns['exposureHash']['body']),'top-up independence')
    check(rows['phaseOf'][-1]=='returnRules.phaseAt(o.state,block.timestamp,_deadline(o),o.choiceSec)','clock')
    check(rows['_deadline']==['if(o.state==1)returnuint256(o.startTime)+o.dueSec',
        'if(o.state==2)returnuint256(o.readyAt)+o.revSec','if(o.state==3)returnuint256(o.disputeStart)+o.disSec',
        'return0'],'deadlines')
    for key,field,maximum in [('extendDue','dueSec','maxDueSec'),('extendReview','revSec','maxRevSec')]:
        check(rows[key][1]==f'if(seconds_<=o.{field}||seconds_>o.{maximum})revertInvalid()'
              and rows[key][-1]==f'o.{field}=seconds_','extension')
    check(all(s in rows['_create'] for s in ('o.revision=1','o.choiceSec=o.revSec',
        'if(o.maxDueSec>o.dueSec)required|=2','if(o.maxRevSec>o.revSec)required|=4',
        'if(t.consent!=required)revertInvalid()','o.consent=required')),'creation')
    links = {f['id']:n for n,f in {**functions,**{k:fns[k] for k in ('_run','_apply','_book','_credit','_pool')}}.items()}
    callers = Counter()
    writes = {}
    for name,fn in fns.items():
        for n in walk(fn):
            if n.get('nodeType')=='FunctionCall':
                target = links.get(n['expression'].get('referencedDeclaration'))
                if target:
                    callers[name,target]+=1
            lhs = None
            if n.get('nodeType')=='Assignment':
                lhs=n['leftHandSide']
            elif n.get('nodeType')=='UnaryOperation' and n.get('operator') in ('++','--','delete'):
                lhs=n['subExpression']
            if lhs and (text(lhs).startswith(('offers[','o.','_orders[','credits[','lockedForfeitBalance[','donationBalance[')) or text(lhs)=='nextOrderId'):
                writes.setdefault(name,[]).append(text(lhs))
    wanted=Counter({('phaseOf','phaseAt'):1,('_apply','permitted'):1,('_apply','applyRule'):1,
            ('_run','_apply'):1,('_apply','_book'):1,('_book','_credit'):5,('_book','_pool'):2})
    for name,args in ROUTES.items():
        target = '_apply' if name=='propose' else '_run'
        wanted[name,target]+=1
        check(f'{target}(id,{args})' in rows[name] and [text(m) for m in fns[name]['modifiers']]==['guarded'],name)
    check(callers==wanted,str(callers-wanted)+str(wanted-callers))
    check(set(writes)=={'_create','setContractor','setForfeitPolicy','extendDue','extendReview',
                        '_apply','_credit','_pool','withdraw','withdrawDonation'},'writes')
    check(writes['_apply']==['offers[id]','o.revision','offers[id]','o.startTime','o.readyAt','o.disputeStart',
                             'o.state','o.escrow','o.bond'],'adapter writes')
    check(rows['_apply']==[
        'Orderstorageo=_orders[id]','Rules.Inputmemoryi','i.phase=phaseOf(id)',
        'i.actor=msg.sender==o.client?0:msg.sender==o.contractor?1:2','addressmaker=offers[id].maker',
        'i.maker=maker==address(0)?2:maker==o.client?0:1','i.action=a','i.e=o.escrow',
        'i.q=o.state==0?o.bondRequired:o.bond','i.amount=amount','i.x=x','i.y=y','i.paused=paused',
        'i.matches=matches','if(o.feeRecipient!=address(0))i.bps=o.feeBps',
        'if(!Rules.permitted(i))revertInvalid()','Rules.Outputmemoryout=Rules.applyRule(i)',
        'if(a==0||a==8){_receiveExact(o.tokenAddr,amount);emitEscrowDeposited(id,msg.sender,amount,out.e);}'
        'elseif(a==3||a==20){uint256delta=a==3?i.q:amount;_receiveExact(o.bondToken,delta);'
        'if(delta!=0)emitBondDeposited(id,msg.sender,o.bondToken,delta);}',
        'if(a==8||a==9)emitAmountAdjusted(id,msg.sender,i.e,out.e)',
        'if(maker!=address(0)){emitProposalCleared(id,o.revision,a);deleteoffers[id];}',
        'o.revision++','emitRevised(id,o.revision,a,msg.sender)',
        'if(a==21){offers[id]=Proposal(msg.sender,x,y);emitProposed(id,o.revision,msg.sender,x,y);}',
        'if(a==3||a==6||a==7){if(block.timestamp>type(uint48).max)revertInvalid();'
        'if(a==3)o.startTime=uint48(block.timestamp);if(a==6)o.readyAt=uint48(block.timestamp);'
        'if(a==7)o.disputeStart=uint48(block.timestamp);}',
        'o.state=out.stage','o.escrow=out.e','o.bond=out.q',
        'if(a==3||a==6||a==7)emitPhaseStarted(id,out.stage,_deadline(o))',
        'if(a==3||a==8||a==20)emitExposure(id,o.consent,out.e,out.q,o.forfeitPolicy)',
        '_book(id,o,out,a)'],'adapter')
    check(rows['_book']==[
        'if(out.compensation!=0)_credit(id,o.client,o.bondToken,out.compensation,4)',
        'if(out.stage==4)emitSettlement(id,out.payout+out.fee,out.compensation,out.fee)',
        'if(out.refund!=0)_credit(id,o.client,o.tokenAddr,out.refund,1)',
        'if(out.payout!=0)_credit(id,o.contractor,o.tokenAddr,out.payout,0)',
        'if(out.fee!=0)_credit(id,o.feeRecipient,o.tokenAddr,out.fee,2)',
        'if(out.releaseQ!=0)_credit(id,o.contractor,o.bondToken,out.releaseQ,3)',
        'if(out.forfeitE!=0)_pool(id,o.tokenAddr,out.forfeitE,o.forfeitPolicy,false)',
        'if(out.forfeitQ!=0)_pool(id,o.bondToken,out.forfeitQ,o.forfeitPolicy,true)',
        'if(out.stage>=4)emitClosed(id,out.stage,a,msg.sender)'],'postings')
    check(rows['_credit'][0]=='credits[asset][who]+=amount' and
        rows['_pool'][0]=='if(policy==LOCK)lockedForfeitBalance[asset]+=amount;elsedonationBalance[asset]+=amount','pools')
    check(rows['withdraw'][0:4]==['uint256amount=credits[asset][msg.sender]','if(amount==0)revertInvalid()',
        'credits[asset][msg.sender]=0','_pay(asset,msg.sender,amount)'],'withdraw')
    check([text(m) for m in fns['withdrawDonation']['modifiers']]==['guarded','onlyGov']
          and 'donationBalance[asset]-=amount' in rows['withdrawDonation'],'donation')
    check(rows['_receiveExact']==[
        'if(asset==address(0)){if(msg.value!=amount)revertInvalid();}'
        'else{if(msg.value!=0)revertInvalid();if(amount==0)return;IERC20token=IERC20(asset);'
        'uint256beforeBal=token.balanceOf(address(this));token.safeTransferFrom(msg.sender,address(this),amount);'
        'if(token.balanceOf(address(this))-beforeBal!=amount)revertInvalid();}'],'exact receipts')
    check('if(beforeBal-token.balanceOf(address(this))!=amount)revertInvalid()' in text(fns['_pay']['body']),
          'exact token debit')
    check([text(m) for m in fns['withdraw']['modifiers']]==['guarded'],'withdrawal lock')
    return dict(routes=ROUTES,writes=writes,statements=rows)
