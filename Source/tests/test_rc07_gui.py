import tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtWidgets
from babel_gui import MainWindow

class GuiBenchmark(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
 def test_navigation_history_locks_and_reset(self):
  w=MainWindow();b=w._benchmark
  try:
   with tempfile.TemporaryDirectory() as directory:
    model=Path(directory)/'mock-Q4_K_M.gguf';model.write_bytes(b'GGUF');w.config['model_path']=str(model);w._appearance['model_folder']=directory
    w.navigate('settings');w.benchmark_single_btn.click();self.assertIs(w.pages.currentWidget(),b.pages['single']['page'])
    p=b.pages['single'];self.assertEqual(p['models'][0].count(),2);p['models'][0].setCurrentIndex(1);self.assertTrue(p['prompt'].isReadOnly());p['test_type'].setCurrentIndex(2);p['prompt'].setPlainText('테스트');p['test_type'].setCurrentIndex(1);self.assertTrue(p['prompt'].isReadOnly());p['test_type'].setCurrentIndex(2);self.assertEqual(p['prompt'].toPlainText(),'테스트')
    def fake(*args,**kwargs):
     time.sleep(.1);return {'type':'single','status':'complete','models':[],'errors':[],'created_at':'now','environment':{},'profile':{},'settings':{},'prompt':'테스트'}
    with patch('benchmark_ui.run_benchmark',fake):
     p['start'].click();self.assertTrue(w.busy);self.assertFalse(w.generate_btn.isEnabled());w.navigate('image');b.open('single')
     end=time.monotonic()+3
     while b.running and time.monotonic()<end:self.app.processEvents();time.sleep(.01)
    self.assertFalse(b.running);self.assertFalse(w.busy);self.assertEqual(len(b.results['single']),1);b.open('multi');self.assertEqual(len(b.results['multi']),0);b.open('single');self.assertEqual(len(b.results['single']),1);objects=len(w.findChildren(QtWidgets.QWidget));[b.render('single') for _ in range(100)];self.assertEqual(len(w.findChildren(QtWidgets.QWidget)),objects);b.clear('single');self.assertEqual(b.results['single'],[])
    run={'round':1,'status':'success','generation_seconds':3.,'first_token_seconds':1.,'prompt_tps':2.,'output_tps':4.,'raw':'원문','resources':{}}
    b.results['single'].append({'models':[{'model':{'name':'long-model.gguf'},'runs':[run]}]});b.render('single');self.assertEqual('4.00',p['cards'][0].values[2][0].text());self.assertEqual(p['detail'].toPlainText(),'');self.assertEqual(p['raw'].toPlainText(),'');p['details_box'].toggle.click();self.assertIn('long-model',p['detail'].toPlainText());p['details_box'].toggle.click();self.assertEqual(p['detail'].toPlainText(),'');b.clear('single')
  finally:w.cleaned=True;w.close();self.app.processEvents()

 def test_legacy_model_migration(self):
  from app_data import defaults
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);folder=root/'모델';folder.mkdir();model=folder/'old.gguf';model.write_bytes(b'GGUF');config=defaults(Path.cwd());config['model_path']=str(model);data=root/'data';data.mkdir()
   with patch('babel_gui.load_settings',return_value=config),patch('babel_gui.data_root',return_value=data),patch('app_data.data_root',return_value=data):
    w=MainWindow()
    try:
     self.assertEqual(w._appearance['model_folder'],str(folder));self.assertEqual(Path(w.model_selector.currentData()),model);self.assertTrue((data/'appearance.json').exists());w._benchmark.open('single');self.assertEqual(Path(w._benchmark.pages['single']['models'][0].itemData(1)['path']),model)
    finally:w.cleaned=True;w.close();self.app.processEvents()

if __name__=='__main__':unittest.main()
