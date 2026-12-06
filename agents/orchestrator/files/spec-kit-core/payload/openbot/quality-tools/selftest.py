"""Tests of quality runner using a temporary Git repository, no external packages.
JUnit fixtures generated from real unittest assertions; coverage/mutation are synthetic
format fixtures, NOT measured software quality. No actual OpenBot runtime involved.
"""
import hashlib, json, pathlib, subprocess, sys, tempfile, unittest
GATE=pathlib.Path(__file__).with_name('gate.py').resolve()

def put(path, value):
    path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(value) if not isinstance(value,str) else value,encoding='utf-8')
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
FIXTURE='''import sys, json, unittest, xml.etree.ElementTree as E
from pathlib import Path
stage=sys.argv[1]; path=Path(sys.argv[2]) if len(sys.argv)>2 else None
if stage in ('unit','acceptance','regression'):
    class Rule(unittest.TestCase):
        def test_rule(self): self.assertEqual(int(Path('code.txt').read_text()), 42)
    result=unittest.TestResult(); unittest.defaultTestLoader.loadTestsFromTestCase(Rule).run(result)
    suite=E.Element('testsuite'); case=E.SubElement(suite,'testcase',classname='Rule',name='test_rule')
    for test,detail in result.failures: E.SubElement(case,'failure').text=detail
    for test,detail in result.errors: E.SubElement(case,'error').text=detail
    E.ElementTree(suite).write(path,encoding='utf-8'); sys.exit(0 if result.wasSuccessful() else 1)
elif stage=='coverage':
    n=int(Path('coverage-fixture.txt').read_text()); path.write_text(json.dumps({'meta':{'branch_coverage':True},'totals':{'covered_lines':n,'num_statements':100,'covered_branches':8,'num_branches':10},'files':{'code.txt':{}}}))
elif stage=='mutation':
    n=int(Path('mutation-fixture.txt').read_text()); path.write_text(json.dumps({'files':{'code.txt':{'mutants':[{'status':'Killed'}]*n+[{'status':'Survived'}]*(10-n)}}}))
else: sys.exit(0 if Path('code.txt').read_text()=='42' else 1)
'''
class GateTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.r=pathlib.Path(self.tmp.name); self.f=self.r/'specs/001-demo'; self.f.mkdir(parents=True)
        subprocess.run(['git','init','-q',str(self.r)],check=True)
        put(self.r/'fixture.py',FIXTURE); put(self.r/'code.txt','0'); put(self.r/'coverage-fixture.txt','85'); put(self.r/'mutation-fixture.txt','8'); put(self.r/'bdd.feature','@FR-001\nScenario: rule\n Given input\n Then output\n'); put(self.f/'spec.md','# User Story 1\nFR-001 rule\nSC-001 output\n'); put(self.f/'tasks.md','- [x] T001 implemented'); put(self.f/'plan.md','Plan'); put(self.r/'.specify/memory/constitution.md','Constitution'); put(self.r/'.specify/feature.json',{'feature_directory':'specs/001-demo'})
        p=json.loads(GATE.with_name('quality-policy.example.json').read_text());
        for k,v in p['stages'].items():
            if not v['applicable']: v['reason']='Not applicable to this isolated fixture project.'; continue
            v['argv']=[sys.executable,'fixture.py',k]+(['{report}'] if v['kind']!='exit' else [])
        put(self.f/'quality-policy.json',p); self.policy=sha(self.f/'quality-policy.json')
        self.red=self.call('tdd','--phase','red','--requirement','FR-001','--test-id','Rule::test_rule')[1]['id']; put(self.r/'code.txt','42'); self.green=self.call('tdd','--phase','green','--requirement','FR-001','--test-id','Rule::test_rule')[1]['id']
        self.matrix={'requirements':[{'id':'FR-001','code':['code.txt'],'tests':[{'stage':'unit','id':'Rule::test_rule'},{'stage':'acceptance','id':'Rule::test_rule'}],'bdd':{'file':'bdd.feature','scenario':'rule'},'tdd':{'red':self.red,'green':self.green}},{'id':'US-1','code':['code.txt'],'tests':[{'stage':'acceptance','id':'Rule::test_rule'}]},{'id':'SC-001','code':['code.txt'],'tests':[{'stage':'regression','id':'Rule::test_rule'}]}]}; put(self.f/'traceability.json',self.matrix)
    def call(self,action,*args,expected=0):
        proc=subprocess.run([sys.executable,str(GATE),action,'--project',str(self.r),'--feature','specs/001-demo','--approved-policy-sha256',self.policy,*args],capture_output=True,text=True)
        self.assertEqual(proc.returncode,expected,proc.stdout+proc.stderr); return proc.returncode,json.loads(proc.stdout or proc.stderr)
    def run_gate(self,expected=0):
        _,r=self.call('run',expected=expected); return r,pathlib.Path(r['run_dir'])
    def audits(self,r,d):
        for role in ('qa','security','review','converge','test_audit','regression'):
            put(d/'audits'/f'{role}.json',{'role':role,'run_id':r['run_id'],'snapshot':r['snapshot'],'run_sha256':sha(d/'run.json'),'status':'PASS','summary':'Synthetic audit for gate self-test only.','findings':[],'evidence':[{'file':'unit/result.json','sha256':sha(d/'unit/result.json')}]})
    def verify(self,r,expected=0): return self.call('verify','--run',r['run_id'],expected=expected)[1]
    def test_pass_and_stale_code(self):
        r,d=self.run_gate(); self.assertEqual(r['status'],'PENDING_AUDITS'); self.audits(r,d); self.assertEqual(self.verify(r)['status'],'PASS'); put(self.r/'code.txt','43'); self.verify(r,1)
    def test_missing_and_high_audit(self):
        r,d=self.run_gate(); self.verify(r,1); self.audits(r,d); f=d/'audits/security.json'; a=json.loads(f.read_text()); a['findings']=[{'severity':'CRITICAL','description':'Fixture critical finding'}]; put(f,a); self.verify(r,1)
    def test_coverage_and_mutation_fail(self):
        put(self.r/'coverage-fixture.txt','79'); put(self.r/'mutation-fixture.txt','6'); r,d=self.run_gate(1); self.assertEqual(r['checks']['coverage']['status'],'FAIL'); self.assertEqual(r['checks']['mutation']['status'],'FAIL')
    def test_incomplete_matrix(self):
        self.matrix['requirements'].pop(); put(self.f/'traceability.json',self.matrix); self.run_gate(1)
    def test_altered_log(self):
        r,d=self.run_gate(); self.audits(r,d); put(d/'unit/log.txt','changed'); self.verify(r,1)
    def test_policy_changed(self):
        p=self.f/'quality-policy.json'; p.write_text(p.read_text()+' '); self.call('run',expected=2)
    def test_bad_tdd(self): self.call('tdd','--phase','red','--requirement','FR-001','--test-id','Rule::test_rule',expected=1)
    def test_unfinished_tasks_and_failed_test(self):
        put(self.f/'tasks.md','- [ ] T001 incomplete'); put(self.r/'code.txt','0'); r,d=self.run_gate(1); self.assertEqual(r['checks']['unit']['status'],'FAIL'); self.assertIn('Tarefas Spec Kit pendentes',r['errors'])
    def test_audit_changed_after_pass(self):
        r,d=self.run_gate(); self.audits(r,d); self.verify(r); f=d/'audits/qa.json'; a=json.loads(f.read_text()); a['summary']+=' Changed.'; put(f,a); self.verify(r,1)
    def test_optional_applicable_missing_audit(self):
        # Policy change invalidates TDD, and mandatory role must be present if applicable.
        p=json.loads((self.f/'quality-policy.json').read_text()); p['stages']['performance']={'applicable':True,'kind':'exit','argv':[sys.executable,'fixture.py','performance'],'criteria':'Fixture performance limit.','timeout_seconds':20}; put(self.f/'quality-policy.json',p); self.call('run',expected=2)
if __name__=='__main__': unittest.main(verbosity=2)
