"""Fast, offline framework tests. No real OpenBot and no external test engines."""
import contextlib, io, json, pathlib, subprocess, sys, tempfile, unittest, sqlite3
from unittest.mock import patch
sys.dont_write_bytecode=True
import engine as e
import tools
class EngineTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=pathlib.Path(self.tmp.name); subprocess.run(['git','init','-q',str(self.root)],check=True); self.f=self.root/'specs/001-demo'; self.f.mkdir(parents=True)
        self.put('.specify/memory/constitution.md','Rules'); self.put('specs/001-demo/spec.md','FR-001'); self.put('specs/001-demo/plan.md','Plan'); self.put('specs/001-demo/tasks.md','- [ ] T001 Task'); self.put('.specify/feature.json',json.dumps({'feature_directory':'specs/001-demo'})); self.put('specs/001-demo/traceability.json','{}')
        policy=json.loads((pathlib.Path(e.gate.__file__).parent/'quality-policy.example.json').read_text());
        for k,v in policy['stages'].items():
            if not v['applicable']: v['reason']='Not relevant to this fixture.'
        self.put('specs/001-demo/quality-policy.json',json.dumps(policy)); self.call('init','--feature','specs/001-demo')
    def put(self,p,v):
        p=self.root/p;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(v,encoding='utf-8')
    def call(self,*args,ok=True):
        out=io.StringIO();err=io.StringIO()
        with patch.object(sys,'argv',['engine.py','--project',str(self.root),*args]),contextlib.redirect_stdout(out),contextlib.redirect_stderr(err): rc=e.main()
        self.assertEqual(rc,0 if ok else 2,out.getvalue()+err.getvalue()); return json.loads(out.getvalue() or err.getvalue()) if ok else {"blocked":True,"message":err.getvalue()}
    def job(self,expected,**kwargs):
        s=self.call('status');self.assertEqual(s['phase'],expected); j=self.call('dispatch','--agent',s['agent'],'--agent-id',s['agent']+'-id')['job']; self.call('sent','--job',j['id']); args=['result','--job',j['id'],'--sender',j['agent_id'],'--outcome','OK'];
        if kwargs.get('run'): args+=['--run',kwargs['run']]
        return self.call(*args)
    def approve(self):
        p=self.call('approval-preview');return self.call('approve','--phase',p['phase'],'--digest',p['digest'],'--confirm','CONFIRMO')
    def reach_implementation(self):
        for ph in ['constitution','approve-constitution','specify','clarify','approve-spec','plan','approve-plan','tasks','analyze','quality-plan','quality-plan-review','quality-plan-qa','approve-implement']:
            if ph.startswith('approve-'): self.approve()
            else:self.job(ph)
    def test_order_pause_wrong_sender_duplicate_and_recover(self):
        self.call('dispatch','--agent','developer','--agent-id','dev',ok=False); self.call('pause');self.call('dispatch','--agent','governance','--agent-id','g',ok=False);self.call('resume');j=self.call('dispatch','--agent','governance','--agent-id','g')['job'];self.call('dispatch','--agent','governance','--agent-id','g',ok=False);self.call('result','--job',j['id'],'--sender','wrong','--outcome','OK',ok=False);self.call('recover','--job',j['id'],'--reason','Checked native queue','--confirm','CONFIRMO');self.job('constitution');self.call('result','--job',j['id'],'--sender','g','--outcome','OK',ok=False);self.assertEqual(self.call('status')['phase'],'approve-constitution');self.assertTrue(self.call('history'))
    def test_approval_staleness_and_restart(self):
        self.job('constitution');p=self.call('approval-preview');self.put('.specify/memory/constitution.md','New rules');self.call('approve','--phase',p['phase'],'--digest',p['digest'],'--confirm','CONFIRMO',ok=False);self.approve();self.put('.specify/memory/constitution.md','Changed after approval');self.call('dispatch','--agent','product','--agent-id','p',ok=False);self.call('restart','--phase','constitution','--confirm','CONFIRMO','--reason','Reapproval');self.assertEqual(self.call('status')['approvals'],{})
    def test_full_planning_and_tasks_scope(self):
        self.reach_implementation(); self.put('specs/001-demo/tasks.md','- [x] T001 Task');self.job('implement');self.job('prepare-regression');self.put('specs/001-demo/tasks.md','- [x] T001 Scope change');self.call('dispatch','--agent','qa','--agent-id','qa',ok=False)
    def test_budget_and_cycle_limits(self):
        self.reach_implementation();
        for _ in range(2):self.call('restart','--phase','implement','--confirm','CONFIRMO','--reason','Correction')
        self.call('restart','--phase','implement','--confirm','CONFIRMO','--reason','Correction',ok=False)
        j=self.call('dispatch','--agent','developer','--agent-id','d')['job'];self.call('result','--job',j['id'],'--sender','d','--outcome','OK','--tokens','2000000');self.call('dispatch','--agent','qa','--agent-id','q',ok=False)
    def test_specialist_subtask(self):
        self.put('specs/001-demo/task-graph.json',json.dumps({'tasks':[{'id':'T001','agent':'backend','depends_on':[],'writes':['src/api']}]})); self.reach_implementation();j=self.call('dispatch','--agent','developer','--agent-id','d')['job'];self.call('result','--job',j['id'],'--sender','d','--outcome','NEEDS_INPUT');self.call('subdispatch','--agent','frontend','--agent-id','f','--task','T001',ok=False);s=self.call('subdispatch','--agent','backend','--agent-id','b','--task','T001');j=s['job'];self.call('result','--job',j['id'],'--sender','b','--outcome','OK');self.assertEqual(self.call('status')['phase'],'implement');self.job('implement')
    def test_checkpoint_tamper(self):
        db=self.root/'.specify/openbot/history/v3.sqlite'
        with sqlite3.connect(db) as c:
            s=json.loads(c.execute('SELECT data FROM state').fetchone()[0]);s['index']=8;c.execute('UPDATE state SET data=?',(json.dumps(s),))
        self.call('status',ok=False)
    def test_delivery_with_gate_fixture(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('quality_fixture',pathlib.Path(e.gate.__file__).with_name('selftest.py'));mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        fixture=mod.GateTest('test_pass_and_stale_code');self.addCleanup(fixture.doCleanups)
        def gate_call(action,*args,expected=0):
            out=io.StringIO();err=io.StringIO()
            with patch.object(sys,'argv',['gate.py',action,'--project',str(fixture.r),'--feature','specs/001-demo','--approved-policy-sha256',fixture.policy,*args]),contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):rc=e.gate.main()
            self.assertEqual(rc,expected,out.getvalue()+err.getvalue());return rc,json.loads(out.getvalue() or err.getvalue())
        fixture.call=gate_call;fixture.setUp();self.root=fixture.r;self.call('init','--feature','specs/001-demo');self.reach_implementation()
        for ph in ['implement','prepare-regression','qa','security','review','converge']:self.job(ph)
        r,d=fixture.run_gate();self.job('quality-run',run=r['run_id']);fixture.audits(r,d)
        for role in e.gate.AUDITS:self.job('audit-'+role)
        self.job('quality-verify');self.job('delivery');self.approve();self.assertEqual(self.call('status')['status'],'COMPLETE');self.put('code.txt','43');self.call('verify',ok=False)
    def test_no_fake_gate_pass(self):
        self.reach_implementation()
        for ph in ['implement','prepare-regression','qa','security','review','converge']:self.job(ph)
        j=self.call('dispatch','--agent','quality-gate','--agent-id','g')['job']; self.call('result','--job',j['id'],'--sender','g','--outcome','OK','--run','fake',ok=False); self.assertEqual(self.call('status')['phase'],'quality-run')
class ToolsTest(unittest.TestCase):
    def test_graph(self):
        d={'tasks':[{'id':'T001','agent':'backend','depends_on':[],'writes':['src']},{'id':'T002','agent':'frontend','depends_on':[],'writes':['src/ui']},{'id':'T003','agent':'qa','depends_on':['T001','T002'],'writes':['tests']}]};self.assertEqual(tools.graph(d),[['T001'],['T002'],['T003']]);d['tasks'][0]['depends_on']=['T003'];self.assertRaises(ValueError,tools.graph,d)
if __name__=='__main__':unittest.main(verbosity=2)
