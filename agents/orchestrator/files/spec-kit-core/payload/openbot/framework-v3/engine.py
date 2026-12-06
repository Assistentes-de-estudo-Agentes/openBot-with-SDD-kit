#!/usr/bin/env python3
"""Deterministic, single-writer SDD coordinator. Python 3.11+, Git, SQLite."""
import argparse, hashlib, json, os, re, sqlite3, subprocess, sys, uuid, datetime
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'quality-tools'))
import gate

CORE=[('constitution','governance'),('approve-constitution',None),('specify','product'),('clarify','analyst'),('approve-spec',None),('plan','architect'),('approve-plan',None),('tasks','planner'),('analyze','reviewer'),('quality-plan','architect'),('quality-plan-review','test-auditor'),('quality-plan-qa','qa'),('approve-implement',None),('implement','developer'),('qa','qa'),('security','security'),('review','reviewer'),('converge','auditor'),('quality-run','quality-gate')]
ROLES={'qa':'qa','security':'security','review':'reviewer','converge':'auditor','test_audit':'test-auditor','regression':'regression','e2e':'e2e','performance':'performance','red_team':'red-team','database':'database-auditor','accessibility':'ux-auditor'}
TAIL=[('quality-verify','quality-gate'),('delivery','devops'),('approve-delivery',None)]
REQ={'constitution':['.specify/memory/constitution.md'],'specify':['spec.md'],'clarify':['spec.md'],'plan':['plan.md'],'tasks':['tasks.md'],'quality-plan':['quality-policy.json'],'qa':['traceability.json']}
APP={'approve-constitution':['.specify/memory/constitution.md'],'approve-spec':['spec.md','.specify/memory/constitution.md'],'approve-plan':['spec.md','plan.md','.specify/memory/constitution.md'],'approve-implement':['spec.md','plan.md','tasks.md','quality-policy.json','.specify/memory/constitution.md']}

def need(c,m):
    if not c: raise ValueError(m)
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def enc(x): return json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'))
def sha(b): return hashlib.sha256(b).hexdigest()
def dump(x): print(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False))
def filehash(root,rel,normalize=False):
    p=gate.safe(root,rel); need(p.is_file() and p.stat().st_size>0,'Artefato ausente/vazio: '+rel)
    b=p.read_bytes()
    if normalize and p.name=='tasks.md': b=re.sub(rb'(?m)^(\s*[-*]\s+\[)[ xX](\]\s+T\d+\b)',rb'\1 \2',b)
    return sha(b)
def rel(s,x): return x if x.startswith('.specify/') else s['feature']+'/'+x
def hashes(root,s,items,normalize=False): return {rel(s,x):filehash(root,rel(s,x),normalize) for x in items}
def fingerprint(root,s):
    _,f,_,_,_,extra=gate.context(argparse.Namespace(project=str(root),feature=s['feature'],approved_policy_sha256=s['policy_sha']))
    return gate.snapshot(root,extra+[str((f/'traceability.json').relative_to(root))])[0]
def approval_hashes(root,s,phase):
    if phase=='approve-implement':
        h=hashes(root,s,APP[phase],True); graph=gate.safe(root,rel(s,'task-graph.json')); h[rel(s,'task-graph.json')]=filehash(root,rel(s,'task-graph.json')) if graph.exists() else 'ABSENT'; return h
    if phase=='approve-delivery':
        return {'snapshot':fingerprint(root,s),'receipt':filehash(root,str((run_dir(root,s)/'approved-receipt.json').relative_to(root)))}
    return hashes(root,s,APP[phase],phase=='approve-implement')
def check_approval(root,s,phase):
    need(phase in s['approvals'],'Aprovação ausente: '+phase)
    need(approval_hashes(root,s,phase)==s['approvals'][phase]['hashes'],'Artefatos aprovados mudaram: '+phase)
def scope(root,s):
    for phase in ('approve-constitution','approve-spec','approve-plan','approve-implement'):
        if phase in s['approvals']: check_approval(root,s,phase)
def policy_sha(root,s): return filehash(root,rel(s,'quality-policy.json'))
def run_dir(root,s):
    rid=s.get('run_id'); need(isinstance(rid,str) and gate.ID.fullmatch(rid),'Run ID ausente/inválido')
    return gate.safe(root,'.specify/openbot/quality/'+sha(s['feature'].encode())[:16]+'/runs/'+rid)
def verify(root,s):
    scope(root,s); need(s['run_id'],'Run ausente')
    p=subprocess.run([sys.executable,str(Path(gate.__file__).resolve()),'verify','--project',str(root),'--feature',s['feature'],'--approved-policy-sha256',s['policy_sha'],'--run',s['run_id']],capture_output=True,text=True,timeout=120)
    need(p.returncode==0,'Gate reprovado: '+(p.stdout or p.stderr)[-3000:]); result=json.loads(p.stdout); need(result['status']=='PASS','Gate sem PASS'); return result

def phases(s):
    # Prepare test suites before the frozen technical run. No writer concurrency.
    prep=[('prepare-regression','regression')]+[(f'prepare-{x}',ROLES[x]) for x in gate.OPTIONAL if x in s['audits']]
    i=next(i for i,x in enumerate(CORE) if x[0]=='qa'); return CORE[:i]+prep+CORE[i:]+[(f'audit-{x}',ROLES[x]) for x in s['audits']]+TAIL
def phase(s): return phases(s)[s['index']][0] if s['index']<len(phases(s)) else 'complete'
def advance(s): s['index']+=1; s['job']=None; s['status']='COMPLETE' if phase(s)=='complete' else 'READY'
def current(s): return {'phase':phase(s),'agent':phases(s)[s['index']][1] if phase(s)!='complete' else None,'status':s['status'],'paused':s['paused'],'job':s['job'],'feature':s['feature'],'run_id':s['run_id'],'cycles':s['cycles'],'usage':s['usage'],'limits':s['limits'],'policy_sha':s['policy_sha'],'approvals':s['approvals']}

def mutate(root,s,a):
    cmd=a.cmd; ph=phase(s)
    if cmd=='pause': s['paused']=True; return
    if cmd=='resume': s['paused']=False; return
    if cmd=='recover':
        need(s['job'] and s['job']['id']==a.job and s['status'] in ('DISPATCHING','PENDING','BLOCKED'),'Sem pendência correspondente'); need(a.confirm=='CONFIRMO' and a.reason.strip(),'Confirmação e motivo obrigatórios')
        # Never automatically retry an uncertain send. Operator checked the native queue.
        s['job']=None; s['status']='READY'; return
    if cmd=='restart':
        need(s['job'] is None,'Resolva job pendente primeiro'); need(a.confirm=='CONFIRMO' and a.reason.strip(),'Confirmação e motivo obrigatórios'); need(a.phase in ('constitution','specify','plan','tasks','implement'),'Fase de reinício inválida')
        target=next(i for i,x in enumerate(CORE) if x[0]==a.phase); need(target<=s['index'],'Não pode pular fases');
        if a.phase=='implement':
            scope(root,s); need(s['cycles']<3,'Limite de três ciclos: revise planejamento e solicite nova aprovação'); s['cycles']+=1
        else:
            s['cycles']=0
            for k in list(s['approvals']):
                if k=='approve-delivery' or next(i for i,x in enumerate(CORE) if x[0]==k)>=target: del s['approvals'][k]
            s['policy_sha']=None; s['audits']=list(gate.AUDITS)
        s['approvals'].pop('approve-delivery',None); s['index']=target; s['run_id']=None; s['subtasks']=[]; s['status']='READY'; return
    need(not s['paused'],'Projeto pausado')
    if cmd=='approve':
        need(s['status']=='READY' and ph==a.phase and ph.startswith('approve-'),'Gate humano não está disponível'); need(a.confirm=='CONFIRMO','Confirmação explícita necessária')
        h=approval_hashes(root,s,ph); need(a.digest==sha(enc(h).encode()),'Digest de aprovação mudou; consulte approval-preview')
        scope(root,s)
        if ph=='approve-implement':
            ps=policy_sha(root,s); ctx=argparse.Namespace(project=str(root),feature=s['feature'],approved_policy_sha256=ps); _,_,p,_,_,_=gate.context(ctx)
            s['policy_sha']=ps; s['audits']=list(gate.AUDITS)+[k for k in gate.OPTIONAL if p['stages'][k]['applicable']]; s['cycles']=1
        if ph=='approve-delivery': verify(root,s)
        s['approvals'][ph]={'hashes':h,'at':now(),'actor':'operator','digest':a.digest}; advance(s); return
    if cmd=='subdispatch':
        need(ph=='implement' and s['status']=='BLOCKED' and s['job'] and s['job'].get('outcome')=='NEEDS_INPUT','Subtarefa exige pedido do Tech Lead'); scope(root,s); need(s['usage']['jobs']<s['limits']['jobs'] and s['usage']['tokens_reported']<s['limits']['tokens'],'Limite de execução atingido'); need(a.agent in ('frontend','backend','database') and a.agent_id.strip(),'Especialista inválido');
        import tools
        data=gate.jsonread(gate.safe(root,rel(s,'task-graph.json'))); tools.graph(data); task=next((t for t in data['tasks'] if t['id']==a.task and t['agent']==a.agent),None); need(task,'Tarefa não consta do grafo aprovado'); need(re.search(r'\b'+re.escape(a.task)+r'\b',gate.safe(root,rel(s,'tasks.md')).read_text(encoding='utf-8')),'Tarefa não consta de tasks.md');
        for dependency in task['depends_on']: need(dependency in s.get('subtasks',[]) or re.search(r'(?m)^\s*[-*]\s+\[[xX]\]\s+'+re.escape(dependency)+r'\b',gate.safe(root,rel(s,'tasks.md')).read_text(encoding='utf-8')),'Dependência pendente: '+dependency)
        need(a.task not in s.get('subtasks',[]),'Subtarefa já registrada'); s['job']={'id':uuid.uuid4().hex,'agent':a.agent,'agent_id':a.agent_id,'phase':'implement','at':now(),'project_root':str(root),'feature_dir':s['feature'],'policy_sha':s['policy_sha'],'subtask':task}; s['usage']['jobs']+=1; s['status']='DISPATCHING'; return
    if cmd=='dispatch':
        need(s['status']=='READY' and ph!='complete' and not ph.startswith('approve-'),'Fase não despachável'); scope(root,s); need(s['usage']['jobs']<s['limits']['jobs'],'Limite de jobs atingido'); need(s['usage']['tokens_reported']<s['limits']['tokens'],'Limite de tokens declarados atingido')
        agent=phases(s)[s['index']][1]; need(a.agent==agent and a.agent_id.strip(),'Agente incorreto ou sem ID real'); s['job']={'id':uuid.uuid4().hex,'agent':agent,'agent_id':a.agent_id,'phase':ph,'at':now(),'project_root':str(root),'feature_dir':s['feature'],'run_id':s['run_id'],'policy_sha':s['policy_sha']}; s['usage']['jobs']+=1; s['status']='DISPATCHING'; return
    need(s['job'] and s['job']['id']==a.job,'Job não corresponde ao pendente')
    if cmd=='sent': need(s['status']=='DISPATCHING','Envio já registrado'); s['status']='PENDING'; return
    if cmd=='result':
        need(s['status'] in ('PENDING','DISPATCHING'),'Job não aguarda resposta'); need(a.sender==s['job']['agent_id'],'Remetente não corresponde ao ID delegado'); need(a.tokens>=0,'Tokens inválidos'); s['usage']['tokens_reported']+=a.tokens
        if a.outcome!='OK': s['status']='BLOCKED'; s['job']['outcome']=a.outcome; return
        scope(root,s)
        if s['job'].get('subtask'):
            s.setdefault('subtasks',[]).append(s['job']['subtask']['id']); s['job']=None; s['status']='READY'; return
        if ph in REQ: hashes(root,s,REQ[ph])
        if ph=='specify':
            active=Path(gate.jsonread(gate.safe(root,'.specify/feature.json'))['feature_directory']); need((active if active.is_absolute() else root/active).resolve()==gate.safe(root,s['feature']).resolve(),'Feature criada difere do caminho planejado')
        if ph=='quality-run':
            s['run_id']=a.run; d=run_dir(root,s); r=gate.jsonread(gate.safe(d,'run.json')); need(r['run_id']==a.run and r['policy_sha256']==s['policy_sha'] and r['status']=='PENDING_AUDITS' and not r['errors'],'Run técnico não aprovado'); need(r['snapshot']==fingerprint(root,s),'Snapshot do run obsoleto')
        if ph.startswith('audit-'):
            d=run_dir(root,s); role=ph[6:]; r=gate.jsonread(gate.safe(d,'audits/'+role+'.json')); need(r['role']==role and r['run_id']==s['run_id'] and r['run_sha256']==gate.digest(d/'run.json') and r['status']=='PASS' and not any(f['severity'] in ('HIGH','CRITICAL') for f in r['findings']),'Parecer bloqueado')
        if ph in ('quality-verify','delivery'): verify(root,s)
        advance(s); return
    raise ValueError('Comando inválido')

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--project',required=True); p.add_argument('--db',help='SQLite fora do projeto (opcional; use mesmo caminho em todos os comandos)'); sub=p.add_subparsers(dest='cmd',required=True)
    q=sub.add_parser('init'); q.add_argument('--feature',required=True); q.add_argument('--max-jobs',type=int,default=150); q.add_argument('--max-tokens',type=int,default=2000000)
    for name in ('status','approval-preview','history','pause','resume','verify'): sub.add_parser(name)
    q=sub.add_parser('approve'); q.add_argument('--phase',required=True); q.add_argument('--digest',required=True); q.add_argument('--confirm',required=True)
    q=sub.add_parser('dispatch'); q.add_argument('--agent',required=True); q.add_argument('--agent-id',required=True)
    q=sub.add_parser('subdispatch'); q.add_argument('--agent',required=True); q.add_argument('--agent-id',required=True); q.add_argument('--task',required=True)
    q=sub.add_parser('sent'); q.add_argument('--job',required=True)
    q=sub.add_parser('result'); q.add_argument('--job',required=True); q.add_argument('--sender',required=True); q.add_argument('--outcome',choices=['OK','FAILED','BLOCKED','NEEDS_INPUT'],required=True); q.add_argument('--run'); q.add_argument('--tokens',type=int,default=0)
    q=sub.add_parser('recover'); q.add_argument('--job',required=True); q.add_argument('--confirm',required=True); q.add_argument('--reason',required=True)
    q=sub.add_parser('restart'); q.add_argument('--phase',required=True); q.add_argument('--confirm',required=True); q.add_argument('--reason',required=True)
    a=p.parse_args()
    try:
        root=Path(a.project).expanduser().resolve(); need(root.is_dir() and Path(os.fsdecode(gate.git(root,'rev-parse','--show-toplevel')).strip()).resolve()==root,'Raiz Git obrigatória')
        db=Path(a.db).expanduser().absolute() if a.db else gate.safe(root,'.specify/openbot/history/v3.sqlite'); need(not db.is_symlink(),'DB symlink recusado'); need(not db.resolve().is_relative_to(root) or db.resolve().is_relative_to(gate.safe(root,'.specify/openbot/history')),'DB dentro do repo somente em history'); db.parent.mkdir(parents=True,exist_ok=True)
        with sqlite3.connect(db,timeout=10) as con:
            con.execute('BEGIN IMMEDIATE'); con.execute('CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY CHECK(id=1), data TEXT NOT NULL)'); con.execute('CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY, data TEXT NOT NULL, hash TEXT NOT NULL)'); row=con.execute('SELECT data FROM state WHERE id=1').fetchone()
            if a.cmd=='init':
                need(row is None,'Execução já existe; preserve/arquive DB antes de outra feature'); need(a.max_jobs>0 and a.max_tokens>0,'Limites inválidos'); f=gate.safe(root,a.feature); need(f!=root and f.relative_to(root).as_posix().startswith('specs/'),'Feature deve estar em specs/');
                s={'version':3,'root':str(root),'feature':f.relative_to(root).as_posix(),'index':0,'status':'READY','paused':False,'job':None,'approvals':{},'audits':list(gate.AUDITS),'run_id':None,'policy_sha':None,'cycles':0,'usage':{'jobs':0,'tokens_reported':0},'limits':{'jobs':a.max_jobs,'tokens':a.max_tokens}}
            else:
                need(row is not None,'Execute init primeiro'); s=json.loads(row[0]); need(s['root']==str(root),'DB de outro projeto'); last=con.execute('SELECT data FROM events ORDER BY seq DESC LIMIT 1').fetchone(); need(last and json.loads(last[0])['state_sha']==sha(enc(s).encode()),'Estado diverge do último checkpoint')
                if a.cmd=='status': dump(current(s)); return 0
                if a.cmd=='history':
                    prev=''; out=[]
                    for n,data,h in con.execute('SELECT seq,data,hash FROM events ORDER BY seq'):
                        need(sha((prev+data).encode())==h,'Histórico alterado'); prev=h; out.append({'seq':n,'event':json.loads(data),'hash':h})
                    dump(out); return 0
                if a.cmd=='approval-preview':
                    ph=phase(s); need(ph.startswith('approve-') and s['status']=='READY','Sem aprovação pendente'); h=approval_hashes(root,s,ph); dump({'phase':ph,'hashes':h,'digest':sha(enc(h).encode())}); return 0
                if a.cmd=='verify': dump(verify(root,s)); return 0
                mutate(root,s,a)
            event=enc({'at':now(),'action':a.cmd,'phase':phase(s),'status':s['status'],'state_sha':sha(enc(s).encode()),'job':a.job if hasattr(a,'job') else (s['job']['id'] if s['job'] else None),'reason':getattr(a,'reason',None)})
            prev=con.execute('SELECT hash FROM events ORDER BY seq DESC LIMIT 1').fetchone(); con.execute('INSERT INTO events(data,hash) VALUES (?,?)',(event,sha(((prev[0] if prev else '')+event).encode()))); con.execute('INSERT INTO state(id,data) VALUES (1,?) ON CONFLICT(id) DO UPDATE SET data=excluded.data',(enc(s),)); dump(current(s)); return 0
    except Exception as e: print(json.dumps({'status':'BLOCKED','error':str(e)},ensure_ascii=False),file=sys.stderr); return 2
if __name__=='__main__': sys.exit(main())
