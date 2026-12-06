#!/usr/bin/env python3
"""OpenBot Spec Kit v2: local quality runner. Python 3.11+, Git, no dependencies."""
import argparse, collections, datetime, hashlib, json, math, os, re, subprocess, sys, uuid
from pathlib import Path
import xml.etree.ElementTree as ET

CORE = ('unit','acceptance','regression','coverage','mutation','security','build')
OPTIONAL = ('e2e','performance','red_team','database','accessibility')
AUDITS = ('qa','security','review','converge','test_audit','regression')
REQUIRED_REPORT = {'unit':'junit','acceptance':'junit','regression':'junit','coverage':'coverage','mutation':'mutation','e2e':'junit'}
FLOORS = {'line':80,'branch':70,'mutation':70}
ID = re.compile(r'^[a-zA-Z0-9_-]{1,100}$')
HEX = re.compile(r'^[a-f0-9]{64}$')

def need(condition, message):
    if not condition: raise ValueError(message)
def utc(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def jsonread(p): return json.loads(p.read_text(encoding='utf-8'))
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp'); tmp.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8'); tmp.replace(p)
def safe(root,rel):
    need(isinstance(rel,str) and rel and not Path(rel).is_absolute(),'Caminho relativo obrigatório')
    parts=Path(rel).parts; need('..' not in parts and '.git' not in parts,'Caminho proibido: '+rel)
    p=root.joinpath(*parts)
    for i in range(1,len(parts)+1): need(not root.joinpath(*parts[:i]).is_symlink(),'Symlink recusado: '+rel)
    need(p.resolve().is_relative_to(root.resolve()),'Fora do root: '+rel); return p

def git(root,*args):
    p=subprocess.run(['git','-C',str(root),*args],capture_output=True,check=True,timeout=60); return p.stdout

def snapshot(root,extra):
    need(Path(os.fsdecode(git(root,'rev-parse','--show-toplevel')).strip()).resolve()==root,'Use raiz Git exata')
    names={os.fsdecode(x) for x in git(root,'ls-files','-z','--cached','--others','--exclude-standard').split(b'\0') if x}
    names.update(extra); hashes={}
    for name in sorted(names):
        if name=='.specify/openbot/state.json' or name.startswith('.specify/openbot/quality/') or name.startswith('.specify/openbot/history/'): continue
        p=safe(root,name)
        if not p.exists(): hashes[name]='DELETED'; continue
        need(p.is_file(),'Diretório/submódulo não suportado: '+name)
        hashes[name]=digest(p)
    return hashlib.sha256(json.dumps(hashes,sort_keys=True,ensure_ascii=True).encode()).hexdigest(),hashes

def context(a):
    root=Path(a.project).expanduser().resolve(); need(root.is_dir(),'Projeto inexistente')
    feature=safe(root,a.feature); need(feature.is_dir(),'Feature inexistente')
    policy=safe(feature,'quality-policy.json'); need(policy.is_file(),'Falta quality-policy.json')
    sha=digest(policy); need(sha==a.approved_policy_sha256,'SHA da política não corresponde à aprovação')
    p=jsonread(policy); need(p.get('version')==2,'Versão da política inválida')
    stages=p['stages']; need(set(stages)==set(CORE+OPTIONAL),'Etapas obrigatórias/condicionais incompletas')
    thresholds=p['thresholds']; need(set(thresholds)==set(FLOORS),'Limiares incompletos')
    for k,v in FLOORS.items(): need(type(thresholds[k]) in (int,float) and v<=thresholds[k]<=100,'Limiar abaixo do mínimo: '+k)
    for k,v in stages.items():
        need(isinstance(v,dict),'Etapa inválida: '+k)
        if v.get('applicable') is False:
            need(k in OPTIONAL and isinstance(v.get('reason'),str) and len(v['reason'].strip())>=12 and not v['reason'].upper().startswith('EXEMPLO'),'N/A proibido/sem justificativa: '+k); continue
        need(v.get('applicable') is True,'Declare aplicabilidade: '+k)
        cmd=v.get('argv'); need(isinstance(cmd,list) and cmd and all(isinstance(x,str) and x.strip() for x in cmd),'Comando ausente: '+k)
        need(type(v.get('timeout_seconds')) is int and 1<=v['timeout_seconds']<=14400,'Timeout inválido: '+k)
        kind=v.get('kind'); need(kind in ('junit','coverage','mutation','exit'),'Formato inválido: '+k)
        if k in REQUIRED_REPORT: need(kind==REQUIRED_REPORT[k],'Relatório obrigatório: '+k)
        if kind!='exit':
            report=v.get('report'); need(isinstance(report,str) and report not in ('','.','..') and ID.fullmatch(report.replace('.','_')) and report not in ('result.json','gate.json','log.txt'),'Nome de relatório inválido: '+k)
            need(any('{report}' in x for x in cmd),'Use {report} no comando: '+k)
        need(isinstance(v.get('criteria'),str) and len(v['criteria'].strip())>=8,'Critérios ausentes: '+k)
    storage=safe(root,'.specify/openbot/quality/'+hashlib.sha256(a.feature.encode()).hexdigest()[:16]); storage.mkdir(parents=True,exist_ok=True)
    extra=[str(policy.relative_to(root)),str((feature/'spec.md').relative_to(root)),str((feature/'tasks.md').relative_to(root)),str((feature/'plan.md').relative_to(root)),'.specify/memory/constitution.md','.specify/feature.json']
    for name in extra: need(safe(root,name).is_file(),'Artefato obrigatório ausente: '+name)
    active=jsonread(safe(root,'.specify/feature.json'))['feature_directory']; active_path=Path(active); need((active_path if active_path.is_absolute() else root/active_path).resolve()==feature.resolve(),'Feature não corresponde à ativa')
    return root,feature,p,sha,storage,extra

def parse_junit(path):
    need(path.stat().st_size<=30_000_000,'JUnit muito grande')
    raw=path.read_bytes(); need(b'<!DOCTYPE' not in raw.upper() and b'<!ENTITY' not in raw.upper(),'XML inseguro')
    tree=ET.fromstring(raw); cases={}
    for c in tree.iter('testcase'):
        name=c.get('name'); need(bool(name),'Caso sem nome')
        key=(c.get('classname','')+'::'+name).lstrip(':'); need(key not in cases,'ID JUnit duplicado: '+key)
        status='error' if c.find('error') is not None else 'failed' if c.find('failure') is not None else 'skipped' if c.find('skipped') is not None else 'passed'
        cases[key]=status
    need(bool(cases),'JUnit sem testes'); return cases

def pct(n,d): need(type(n) is int and type(d) is int and 0<=n<=d and d>0,'Métrica sem denominador válido'); return 100*n/d

def coverage(path):
    v=jsonread(path); t=v['totals']; need(bool(v.get('files')),'Coverage sem arquivos')
    need(v['meta']['branch_coverage'] is True,'Cobertura de branches não medida')
    return {'line':pct(t['covered_lines'],t['num_statements']),'branch':pct(t['covered_branches'],t['num_branches'])}

def mutation(path):
    v=jsonread(path); counts=collections.Counter(); need(bool(v['files']),'Mutation sem arquivos')
    for f in v['files'].values():
        for mut in f['mutants']: counts[mut['status']]+=1
    valid={'Killed','Survived','NoCoverage','Timeout','CompileError','RuntimeError','Ignored','Pending'}
    need(set(counts)<=valid,'Status mutation desconhecido'); need(not any(counts[s] for s in ('Pending','RuntimeError','CompileError')),'Mutantes pendentes/erros de execução/compilação')
    # Conservative: timeouts and ignored mutants count against the score, not as kills.
    return {'mutation':pct(counts['Killed'],sum(counts.values())),'counts':dict(counts)}

def execute(root,stage,config,directory):
    directory.mkdir(parents=True,exist_ok=False); log=directory/'log.txt'; report=directory/config.get('report','unused.json')
    cmd=[x.replace('{report}',str(report)).replace('{run_dir}',str(directory)) for x in config['argv']]
    need(not report.exists(),'Relatório preexistente')
    start=utc(); rc=None; error=None
    try:
        with log.open('wb') as out:
            result=subprocess.run(cmd,cwd=root,stdout=out,stderr=subprocess.STDOUT,timeout=config['timeout_seconds'],shell=False); rc=result.returncode
    except (OSError,subprocess.TimeoutExpired) as e: error=str(e)
    r={'stage':stage,'argv':cmd,'started':start,'finished':utc(),'exit_code':rc,'error':error,'log_sha256':digest(log) if log.exists() else None,'report':None,'metrics':{},'cases':{}}
    try:
        if config['kind']!='exit':
            need(report.is_file() and not report.is_symlink(),'Relatório ausente/inseguro'); r['report']={'file':report.name,'sha256':digest(report)}
            if config['kind']=='junit': r['cases']=parse_junit(report)
            elif config['kind']=='coverage': r['metrics']=coverage(report)
            elif config['kind']=='mutation': r['metrics']=mutation(report)
    except Exception as e: r['error']=str(e)
    write(directory/'result.json',r); return r

def proof(directory,r):
    need(digest(safe(directory,'log.txt'))==r['log_sha256'],'Log alterado')
    if r['report']:
        f=safe(directory,r['report']['file']); need(digest(f)==r['report']['sha256'],'Relatório alterado')

def tdd(a):
    root,feature,p,sha,store,extra=context(a); rid=uuid.uuid4().hex; need(re.fullmatch(r'FR-\d+',a.requirement),'FR inválido')
    before,_=snapshot(root,extra); d=safe(store,'tdd/'+rid); r=execute(root,'unit',p['stages']['unit'],d); after,_=snapshot(root,extra)
    need(before==after,'Código/entradas mudaram durante TDD'); cases=r['cases']; target=cases.get(a.test_id)
    ok=not r['error'] and ((a.phase=='red' and r['exit_code'] not in (None,0) and target=='failed' and all(v in ('passed','skipped') or (k==a.test_id and v=='failed') for k,v in cases.items())) or (a.phase=='green' and r['exit_code']==0 and target=='passed' and all(v in ('passed','skipped') for v in cases.values())))
    rec={'id':rid,'phase':a.phase,'requirement':a.requirement,'test_id':a.test_id,'policy_sha256':sha,'snapshot':before,'utc':utc(),'result_sha256':digest(d/'result.json'),'pass':ok}; write(d/'tdd.json',rec)
    print(json.dumps(rec,ensure_ascii=False)); return 0 if ok else 1

def requirements(spec):
    text=spec.read_text(encoding='utf-8'); ids=set(re.findall(r'\b(?:FR|SC|US)-\d+\b',text)); ids.update('US-'+x for x in re.findall(r'^\s*#{1,6}\s+User Story\s+(\d+)\b',text,re.M|re.I)); need(any(x.startswith('FR-') for x in ids),'Spec sem FR'); return ids

def matrix(root,feature,store,sha,hashes,results):
    mat=jsonread(safe(feature,'traceability.json')); rows=mat['requirements']; expected=requirements(safe(feature,'spec.md')); need(isinstance(rows,list),'Matriz inválida')
    ids=[x['id'] for x in rows]; need(len(ids)==len(set(ids)) and set(ids)==expected,'Matriz deve cobrir exatamente IDs FR/SC/US da spec: '+str(sorted(expected-set(ids))))
    for row in rows:
        req=row['id']; files=row['code']; need(isinstance(files,list) and files,'Código ausente: '+req)
        for f in files: need(f in hashes and hashes[f]!='DELETED' and safe(root,f).is_file(),'Código fora do snapshot: '+str(f))
        tests=row['tests']; need(isinstance(tests,list) and tests,'Testes ausentes: '+req)
        for t in tests: need(t['stage'] in ('unit','acceptance','regression','e2e') and results.get(t['stage'],{}).get('cases',{}).get(t['id'])=='passed','Teste não aprovado: '+req+' '+str(t))
        if req.startswith('FR-'):
            bdd=row['bdd']; f=bdd['file']; need(f.endswith('.feature') and f in hashes and hashes[f]!='DELETED','BDD fora do snapshot: '+req)
            txt=safe(root,f).read_text(encoding='utf-8'); need('@'+req in txt and bdd['scenario'] and bdd['scenario'] in txt,'Cenário BDD ausente: '+req)
            need(any(t['stage']=='acceptance' for t in tests),'FR sem teste de aceitação: '+req)
            pair=[]
            for phase in ('red','green'):
                rid=row['tdd'][phase]; need(bool(ID.fullmatch(rid)),'ID TDD inválido'); d=safe(store,'tdd/'+rid); rec=jsonread(safe(d,'tdd.json')); r=jsonread(safe(d,'result.json'))
                need(rec['id']==rid and rec['pass'] is True and rec['phase']==phase and rec['requirement']==req and rec['policy_sha256']==sha and digest(d/'result.json')==rec['result_sha256'],'TDD inválido: '+req); proof(d,r)
                target=r['cases'].get(rec['test_id']); need(not r['error'] and ((phase=='red' and target=='failed' and r['exit_code'] not in (None,0)) or (phase=='green' and target=='passed' and r['exit_code']==0)),'RED/GREEN inconsistente: '+req); pair.append(rec)
            need(pair[0]['test_id']==pair[1]['test_id'] and pair[0]['utc']<pair[1]['utc'] and pair[0]['snapshot']!=pair[1]['snapshot'],'Par TDD inválido: '+req)
            need(any(t['stage']=='unit' and t['id']==pair[0]['test_id'] for t in tests),'TDD não mapeado à suíte final: '+req)
    return len(rows)

def run(a):
    root,feature,p,sha,store,extra=context(a); extra.append(str((feature/'traceability.json').relative_to(root))); rid=uuid.uuid4().hex; d=safe(store,'runs/'+rid); d.mkdir(parents=True,exist_ok=False)
    before,hashes=snapshot(root,extra); errors=[]; results={}; checks={}
    if re.search(r'^\s*[-*]\s+\[ \]\s+T\d+\b',safe(feature,'tasks.md').read_text(encoding='utf-8'),re.M): errors.append('Tarefas Spec Kit pendentes')
    for name in CORE+OPTIONAL:
        cfg=p['stages'][name]
        if cfg['applicable'] is False: checks[name]={'status':'N/A','reason':cfg['reason']}; continue
        r=execute(root,name,cfg,d/name); results[name]=r; checks[name]={'status':'PASS','exit_code':r['exit_code'],'metrics':r['metrics'],'tests':dict(collections.Counter(r['cases'].values())),'result_sha256':digest(d/name/'result.json')}
        issues=[]
        if r['exit_code']!=0 or r['error']: issues.append(str(r['error'] or 'exit code '+str(r['exit_code'])))
        if cfg['kind']=='junit' and (not r['cases'] or any(v!='passed' for v in r['cases'].values())): issues.append('JUnit falhou, ignorou ou não executou casos')
        for k,v in r['metrics'].items():
            if k in FLOORS and v<p['thresholds'][k]: issues.append(f'{k} {v:.2f}% < {p["thresholds"][k]}%')
        if issues: checks[name]['status']='FAIL'; errors.extend(name+': '+x for x in issues)
    try: count=matrix(root,feature,store,sha,hashes,results)
    except Exception as e: count=0; errors.append('traceability: '+str(e))
    after,_=snapshot(root,extra)
    if before!=after: errors.append('Snapshot alterado durante execução')
    report={'run_id':rid,'run_dir':str(d),'utc':utc(),'policy_sha256':sha,'snapshot':before,'tool_sha256':digest(Path(__file__)),'checks':checks,'traceability_count':count,'errors':errors,'status':'FAIL' if errors else 'PENDING_AUDITS'}
    write(d/'run.json',report); print(json.dumps(report,ensure_ascii=False,indent=2)); return 1 if errors else 0

def verify(a):
    root,feature,p,sha,store,extra=context(a); need(bool(ID.fullmatch(a.run)),'Run ID inválido'); d=safe(store,'runs/'+a.run); extra.append(str((feature/'traceability.json').relative_to(root))); runrec=jsonread(safe(d,'run.json')); errors=[]; audit_hashes={}
    try:
        fp,hashes=snapshot(root,extra); need(runrec['run_id']==a.run and runrec['policy_sha256']==sha and runrec['snapshot']==fp and runrec['tool_sha256']==digest(Path(__file__)),'Run obsoleto/incompatível'); need(runrec['status']=='PENDING_AUDITS' and not runrec['errors'],'Execução técnica não aprovada')
        results={}
        for name in CORE+OPTIONAL:
            cfg=p['stages'][name]; check=runrec['checks'][name]
            if not cfg['applicable']: need(check['status']=='N/A','N/A inconsistente'); continue
            need(check['status']=='PASS','Etapa não aprovada: '+name); f=safe(d,name+'/result.json'); need(digest(f)==check['result_sha256'],'Resultado alterado: '+name); r=jsonread(f); proof(d/name,r); need(r['exit_code']==0 and not r['error'],'Resultado inválido'); results[name]=r
            if cfg['kind']=='junit': need(parse_junit(d/name/r['report']['file'])==r['cases'] and all(v=='passed' for v in r['cases'].values()),'JUnit inválido')
            elif cfg['kind'] in ('coverage','mutation'):
                values=(coverage if cfg['kind']=='coverage' else mutation)(d/name/r['report']['file']); need(values==r['metrics'] and all(values[k]>=p['thresholds'][k] for k in values if k in FLOORS),'Métrica inválida')
        need(matrix(root,feature,store,sha,hashes,results)==runrec['traceability_count'],'Matriz inconsistente')
    except Exception as e: errors.append(str(e))
    for name in AUDITS+tuple(k for k in OPTIONAL if p['stages'][k]['applicable']):
        try:
            f=safe(d,'audits/'+name+'.json'); aobj=jsonread(f); audit_hashes[name]=digest(f)
            need(aobj['role']==name and aobj['run_id']==a.run and aobj['snapshot']==runrec['snapshot'] and aobj['run_sha256']==digest(d/'run.json'),'Parecer não corresponde ao run')
            need(aobj['status']=='PASS' and isinstance(aobj['summary'],str) and len(aobj['summary'].strip())>=20,'Parecer ausente ou não aprovado')
            need(isinstance(aobj['findings'],list) and isinstance(aobj['evidence'],list) and aobj['evidence'],'Evidência/achados ausentes')
            for item in aobj['evidence']:
                fpath=safe(d,item['file']); need(fpath.is_file() and digest(fpath)==item['sha256'],'Evidência inexistente/alterada')
            for finding in aobj['findings']:
                need(finding['severity'] in ('LOW','MEDIUM','HIGH','CRITICAL') and isinstance(finding['description'],str),'Achado inválido'); need(finding['severity'] not in ('HIGH','CRITICAL'),'Achado bloqueante: '+finding['description'])
        except Exception as e: errors.append(name+': '+str(e))
    receipt=safe(d,'approved-receipt.json')
    current={'snapshot':runrec['snapshot'],'run_sha256':digest(d/'run.json'),'audit_sha256':audit_hashes}
    if receipt.exists() and jsonread(receipt)!=current: errors.append('Parecer ou run alterado após PASS; gere novo run')
    if not errors and not receipt.exists(): write(receipt,current)
    final={'run_id':a.run,'utc':utc(),'status':'FAIL' if errors else 'PASS','errors':errors,'snapshot':runrec['snapshot'],'run_sha256':digest(d/'run.json'),'audit_sha256':audit_hashes}; write(d/'gate.json',final); print(json.dumps(final,ensure_ascii=False,indent=2)); return 1 if errors else 0

def main():
    parser=argparse.ArgumentParser(description=__doc__); sub=parser.add_subparsers(dest='action',required=True)
    for action in ('tdd','run','verify'):
        p=sub.add_parser(action); p.add_argument('--project',required=True); p.add_argument('--feature',required=True); p.add_argument('--approved-policy-sha256',required=True)
        if action=='tdd': p.add_argument('--phase',choices=('red','green'),required=True); p.add_argument('--requirement',required=True); p.add_argument('--test-id',required=True)
        if action=='verify': p.add_argument('--run',required=True)
    a=parser.parse_args()
    try: return {'tdd':tdd,'run':run,'verify':verify}[a.action](a)
    except Exception as e: print(json.dumps({'status':'BLOCKED','error':str(e)},ensure_ascii=False),file=sys.stderr); return 2
if __name__=='__main__': sys.exit(main())
