import json,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from PySide6 import QtWidgets
from preset_system import load_presets,assemble,person_present,PresetError

class PresetTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.data=load_presets();cls.app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
 def test_all_data_and_none(self):
  self.assertEqual([len(self.data[k]) for k in ('positive','negative')],[8,9])
  for kind in ('positive','negative'):
   self.assertEqual(assemble('unchanged',self.data[kind][0],kind=kind),'unchanged')
   for item in self.data[kind][1:]:
    self.assertTrue(item['description_ko']);self.assertTrue(item['fragments']);self.assertTrue(assemble('',item,'tags',True,kind=kind));self.assertTrue(assemble('',item,'natural',True,kind=kind))
  lookup={p['id']:p for p in self.data['negative']};anti=set(lookup['anti_anime']['fragments'][0]['tags']);combined=set(lookup['realism_protection']['fragments'][0]['tags']);self.assertTrue(anti<=combined);self.assertFalse(set(lookup['anti_realism']['fragments'][0]['tags'])&combined)
 def test_conditions_and_dedup(self):
  p=next(x for x in self.data['positive'] if x['id']=='professional_portrait');self.assertEqual(assemble('landscape',p,person=False),'landscape');self.assertNotEqual(assemble('person',p,person=True),'person')
  p=next(x for x in self.data['positive'] if x['id']=='natural_realism');s=assemble('photorealistic photography',p,'tags');self.assertEqual(s.count('photorealistic photography'),1);s=assemble('scene',p,'tags',source='애니메이션 장면');self.assertNotIn('photorealistic photography',s);self.assertIn('authentic material textures',s)
  p=next(x for x in self.data['negative'] if x['id']=='anti_anime');self.assertEqual(assemble('',p,'tags',source='애니메이션 장면',kind='negative'),'')
 def test_person_detection_and_partial_conflicts(self):
  for source in ('여성이 걷는다','한 사람이 서 있다','a woman on a street'):self.assertTrue(person_present(source),source)
  for source in ('사람이 없는 거리','no people in the room','여성 마네킹','조용한 거리'):self.assertFalse(person_present(source),source)
  p=next(x for x in self.data['positive'] if x['id']=='professional_portrait');out=assemble('A woman.',p,'natural',True,'야간 조명의 여성');self.assertNotIn('soft directional lighting',out);self.assertIn('controlled contrast',out);self.assertIn('accurate skin tones',out)
  p=next(x for x in self.data['negative'] if x['id']=='realism_protection');out=assemble('',p,'tags',False,'애니메이션 장면',kind='negative');self.assertNotIn('anime',out);self.assertIn('severe compression artifacts',out)
 def test_corrupt_data(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);(root/'presets').mkdir();(root/'presets'/'positive_presets.json').write_text('[]');
   with self.assertRaises(PresetError):load_presets(root)
 def test_ui_capability_and_result(self):
  from babel_gui import MainWindow
  with tempfile.TemporaryDirectory() as d:
   data=Path(d)
   with patch('babel_gui.data_root',return_value=data),patch('app_data.data_root',return_value=data):
    w=MainWindow()
    try:
     self.assertEqual(w.positive_preset.count(),8);self.assertEqual(w.negative_preset.count(),9);self.assertEqual([w.resource_style.itemData(i) for i in range(w.resource_style.count())],['box','graph']);self.assertEqual(w.positive_preset.currentData(),'none')
     w.generator.setCurrentIndex(w.generator.findData('sdxl'));w.positive_preset.setCurrentIndex(w.positive_preset.findData('natural_realism'));w.negative_preset.set_selected_ids(['anti_anime']);w.negative_preset.selectionChanged.emit();self.assertTrue(w.negative_preset.isEnabled());snapshot=w._preset_snapshot();w._preset_pending=snapshot;result={'prompt':'A woman stands.'};w._apply_preset_result(result,'normal');self.assertIn('photorealistic photography',result['prompt']);self.assertIn('anime',result['negative']);self.assertTrue((data/'settings'/'preset_selections.json').exists())
     w.generator.setCurrentIndex(w.generator.findData('flux'));self.assertFalse(w.negative_preset.isEnabled());self.assertEqual(w.negative_preset.selected_ids(),[]);w.generator.setCurrentIndex(w.generator.findData('sdxl'));self.assertEqual(w.positive_preset.currentData(),'natural_realism');self.assertEqual(w.negative_preset.selected_ids(),['anti_anime'])
    finally:w.cleaned=True;w.close();self.app.processEvents()
    w2=MainWindow()
    try:
     w2.generator.setCurrentIndex(w2.generator.findData('sdxl'));self.assertEqual(w2.positive_preset.currentData(),'natural_realism');self.assertEqual(w2.negative_preset.selected_ids(),['anti_anime'])
    finally:w2.cleaned=True;w2.close();self.app.processEvents()
 def test_presets_use_no_extra_generation(self):
  from babel_gui import MainWindow
  class Process:
   def poll(self):return None
  class Server:
   def __init__(self,path):self.model=path;self.verified_model=path;self.process=Process();self.calls=0
   def chat(self,*args,**kwargs):self.calls+=1;return {'text':'A woman stands.','finish_reason':'stop'}
   def close(self):pass
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);model=root/'x.gguf';model.write_bytes(b'GGUF');server=Server(model)
   with patch('babel_gui.data_root',return_value=root),patch('app_data.data_root',return_value=root):
    w=MainWindow(server=server)
    try:
     w.config['model_path']=str(model);w.started=True;w.generator.setCurrentIndex(w.generator.findData('sdxl'));w.source.setPlainText('야간 조명의 여성');w.positive_preset.setCurrentIndex(w.positive_preset.findData('professional_portrait'));w.negative_preset.set_selected_ids(['anti_artificial_face_skin']);w.negative_preset.selectionChanged.emit();w.start_generation();end=time.monotonic()+5
     while w.busy and time.monotonic()<end:self.app.processEvents();time.sleep(.01)
     self.app.processEvents();self.assertFalse(w.busy);self.assertEqual(server.calls,1);self.assertIn('professional portrait photography',w.output.toPlainText());self.assertIn('controlled contrast',w.output.toPlainText());self.assertNotIn('soft directional lighting',w.output.toPlainText());self.assertIn('airbrushed skin',w.beta2_negative_output.toPlainText())
    finally:w.cleaned=True;w.close();self.app.processEvents()
 def test_timeline_preset_revises_without_server_call(self):
  from babel_gui import MainWindow
  with tempfile.TemporaryDirectory() as d,patch('babel_gui.data_root',return_value=Path(d)),patch('app_data.data_root',return_value=Path(d)):
   w=MainWindow()
   try:
    preset=next(p for p in self.data['positive'] if p['id']=='natural_realism');w._preset_pending={'generator':'minimax_h3','source':'조용한 거리','positive':preset,'negative':None};view={'review_shots':[{'shot_id':1,'english':'A quiet street.'}]}
    with patch.object(w.service,'revise',return_value={'review_shots':[{'shot_id':1,'english':'revised'}]}) as revise:
     w._apply_preset_result(view,'timeline');revise.assert_called_once();self.assertIn('A realistic photograph',revise.call_args.args[1]);self.assertEqual(view['review_shots'][0]['english'],'revised')
   finally:w.cleaned=True;w.close();self.app.processEvents()
if __name__=='__main__':unittest.main()
