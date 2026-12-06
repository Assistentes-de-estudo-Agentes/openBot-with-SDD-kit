"""Small deterministic benchmark of test efficacy, not an agent/model benchmark."""
import json, time, unittest, io, tempfile, pathlib, sys, subprocess
BASE='def allowed(age):\n    if age < 0:\n        raise ValueError("negative")\n    return age >= 18\n'
MUTANTS=[BASE.replace('>= 18','> 18'),BASE.replace('>= 18','>= 17'),BASE.replace('age < 0','age < -1'),BASE.replace('return age >= 18','return True')]
def evaluate(code):
    ns={};exec(compile(code,'benchmark_fixture.py','exec'),ns);fn=ns['allowed']
    class Cases(unittest.TestCase):
        def test_boundary(self): self.assertTrue(fn(18));self.assertFalse(fn(17))
        def test_negative(self):
            with self.assertRaises(ValueError):fn(-1)
        def test_adult(self):self.assertTrue(fn(40));self.assertFalse(fn(0))
    r=unittest.TextTestRunner(stream=io.StringIO()).run(unittest.defaultTestLoader.loadTestsFromTestCase(Cases));return {'passed':r.wasSuccessful(),'tests':r.testsRun,'failures':len(r.failures)+len(r.errors)}
if __name__=='__main__':
    start=time.monotonic(); baseline=evaluate(BASE);mutations=[evaluate(x) for x in MUTANTS];killed=sum(not x['passed'] for x in mutations); print(json.dumps({'fixture':'age validation; four actual source mutants','baseline':baseline,'mutants':mutations,'killed':killed,'total':len(mutations),'mutation_score':100*killed/len(mutations),'seconds':round(time.monotonic()-start,4),'scope':'Local test efficacy demo; no model or OpenBot comparison.'},indent=2));sys.exit(0 if baseline['passed'] and killed==len(mutations) else 1)
