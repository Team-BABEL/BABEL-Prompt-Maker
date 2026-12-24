import types,unittest,zipfile
from pathlib import Path
import tests.test_phase3_regression as previous
R=Path(__file__).resolve().parents[1]
class Phase3Baseline(unittest.TestCase):
 def test_n2p_snapshot_equivalence(self):
  with zipfile.ZipFile(R.parent/'babel_200_p2p_stabilization'/'phase4_phase3_source_snapshot.zip') as z:data=z.read('babel_phase2/engine.py')
  old=types.ModuleType('babel_phase2.phase4_old');old.__package__='babel_phase2';exec(compile(data,'phase3_snapshot/engine.py','exec'),old.__dict__)
  saved=previous.old;previous.old=old
  try:
   test=previous.AssemblyRegression()
   test.test_all_existing_profiles();test.test_phase2_policies_and_triggers();test.test_h3_and_existing_failures()
  finally:previous.old=saved
if __name__=='__main__':unittest.main()
