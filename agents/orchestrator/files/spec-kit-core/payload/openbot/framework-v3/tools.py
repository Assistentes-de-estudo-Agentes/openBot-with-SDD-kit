#!/usr/bin/env python3
"""Auxiliary framework tooling: dependency planning, worktrees, upstream inspection, native CLI."""
import argparse, hashlib, json, pathlib, re, shutil, subprocess, sys, zipfile, tempfile, os
from collections import defaultdict
P=pathlib.Path
sys.dont_write_bytecode=True

def need(x,msg):
    if not x: raise ValueError(msg)
def show(x): print(json.dumps(x,ensure_ascii=False,indent=2))
def path(root,rel):
    p=P(rel); need(not p.is_absolute() and '..' not in p.parts and '.git' not in p.parts and p.parts,'Caminho inválido'); r=root/p; need(r.resolve().is_relative_to(root),'Fora do projeto'); need(not any((root.joinpath(*p.parts[:i])).is_symlink() for i in range(1,len(p.parts)+1)),'Symlink recusado'); return r

def graph(data):
    tasks=data['tasks']; ids={t['id']:t for t in tasks}; need(len(ids)==len(tasks) and tasks,'IDs duplicados/vazios')
    for k,t in ids.items():
        need(re.fullmatch(r'T\d+',k) and t['agent'] in ('developer','frontend','backend','database','qa'),'ID/agent inválido'); need(isinstance(t['depends_on'],list) and set(t['depends_on'])<=ids.keys() and k not in t['depends_on'],'Dependência inválida')
        need(isinstance(t['writes'],list) and t['writes'],'Escopo de escrita ausente')
        for x in t['writes']:
            p=P(x); need(not p.is_absolute() and '..' not in p.parts and '.git' not in p.parts and p.parts and not any(c in x for c in '*?[]\\'),'Escopo inválido: '+x)
    done=set(); waves=[]
    def overlaps(a,b): return P(a)==P(b) or P(a) in P(b).parents or P(b) in P(a).parents
    while len(done)<len(ids):
        ready=[k for k,t in sorted(ids.items()) if k not in done and set(t['depends_on'])<=done]; need(ready,'Ciclo de dependências')
        wave=[]; writes=[]
        for k in ready:
            w=ids[k]['writes']
            if not any(overlaps(a,b) for a in w for b in writes): wave.append(k); writes+=w
        waves.append(wave); done.update(wave)
    return waves

def git(root,*args): return subprocess.run(['git','-C',str(root),*args],check=True,capture_output=True,text=True,timeout=120).stdout.strip()
def compare(archive,reference):
    def inventory(f):
        with zipfile.ZipFile(f) as z:
            names=[i.filename for i in z.infolist() if not i.is_dir()]; need(len(names)==len(set(names)),'Nomes ZIP duplicados'); need(sum(i.file_size for i in z.infolist())<=200_000_000,'ZIP demasiado grande'); return {n.split('/',1)[-1]:hashlib.sha256(z.read(n)).hexdigest() for n in names}
    a,b=inventory(reference),inventory(archive); return {'added':sorted(b.keys()-a.keys()),'removed':sorted(a.keys()-b.keys()),'changed':sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]),'unchanged':sum(a[k]==b[k] for k in a.keys()&b.keys())}
def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='cmd',required=True)
    q=sub.add_parser('graph');q.add_argument('manifest')
    q=sub.add_parser('worktree');q.add_argument('--project',required=True);q.add_argument('--destination',required=True);q.add_argument('--task',required=True);q.add_argument('--confirm',required=True)
    q=sub.add_parser('diff-upstream');q.add_argument('--baseline',required=True);q.add_argument('--candidate',required=True)
    q=sub.add_parser('specify');q.add_argument('--project',required=True);q.add_argument('--action',choices=['check','integration-list','integration-install','extensions','presets','bundles'],required=True);q.add_argument('--confirm',default='')
    q=sub.add_parser('preset');q.add_argument('name',choices=['standard','strict']);q.add_argument('--policy',required=True);q.add_argument('--output',required=True)
    a=p.parse_args()
    try:
        if a.cmd=='graph': show({'waves':graph(json.loads(P(a.manifest).read_text(encoding='utf-8'))),'note':'Planejamento apenas; execução sequencial por padrão.'})
        elif a.cmd=='worktree':
            root=P(a.project).resolve(); dest=P(a.destination).expanduser().resolve(); need(a.confirm=='CONFIRMO' and re.fullmatch(r'T\d+',a.task),'Confirmação/task inválida'); need(not dest.exists() and not dest.is_relative_to(root) and dest.parent.is_dir(),'Destino externo novo, pai existente'); need(not git(root,'status','--porcelain'),'Commit/arquive alterações autorizadas antes de criar worktree'); need(P(git(root,'rev-parse','--show-toplevel')).resolve()==root,'Raiz Git inválida'); branch='sdd/'+a.task.lower(); git(root,'worktree','add','-b',branch,str(dest),'HEAD'); show({'path':str(dest),'branch':branch,'base':git(root,'rev-parse','HEAD'),'warning':'Isolamento de edição, não de permissões. Sem merge automático.'})
        elif a.cmd=='diff-upstream': show(compare(a.candidate,a.baseline))
        elif a.cmd=='preset':
            f=P(a.output); need(not f.exists(),'Saída já existe'); v=json.loads(P(a.policy).read_text(encoding='utf-8')); floors={'line':80,'branch':70,'mutation':70} if a.name=='standard' else {'line':90,'branch':85,'mutation':85}; v['thresholds']={k:max(v['thresholds'][k],x) for k,x in floors.items()}; f.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); show({'output':str(f),'thresholds':v['thresholds'],'note':'Requer nova aprovação humana; não ativa exclusões.'})
        else:
            root=P(a.project).resolve(); exe=shutil.which('specify'); need(exe,'Specify CLI não instalada; veja documentação'); cmds={'check':['--version'],'integration-list':['integration','list'],'integration-install':['integration','install','generic','--integration-options=--commands-dir .openbot-specify/skills --skills'],'extensions':['extension','list'],'presets':['preset','list'],'bundles':['bundle','list']}; need(a.action!='integration-install' or a.confirm=='CONFIRMO','Instalação exige backup e confirmação'); return subprocess.run([exe,*cmds[a.action]],cwd=root,timeout=180).returncode
        return 0
    except Exception as e: print(str(e),file=sys.stderr); return 2
if __name__=='__main__': sys.exit(main())
