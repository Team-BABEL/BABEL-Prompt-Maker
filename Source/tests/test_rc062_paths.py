import json,shutil,tempfile,unittest
from pathlib import Path
from app_data import defaults,save_settings,load_settings,validate_settings
from babel_paths import resolve_path,portable_path

class Paths(unittest.TestCase):
 def test_portable_move_korean_spaces_symbols_and_long_path(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder)/('한글 공간 !'+('가'*35))/'프로그램';(root/'runtime').mkdir(parents=True);(root/'models').mkdir();(root/'data').mkdir();(root/'generators').mkdir()
   shutil.copytree(Path(__file__).resolve().parent.parent/'generators'/'flux',root/'generators'/'flux')
   (root/'runtime'/'llama-server.exe').write_bytes(b'MZfake');model=root/'models'/'모델 파일 !.gguf';model.write_bytes(b'GGUFfake')
   config=defaults(root);config['model_path']=str(model);settings=root/'data'/'settings.json';save_settings(config,root,settings)
   stored=json.loads(settings.read_text(encoding='utf8'));self.assertFalse(Path(stored['model_path']).is_absolute());self.assertFalse(Path(stored['server_path']).is_absolute())
   moved=Path(folder)/'새 위치 !'/('나'*40)/'BABEL';moved.parent.mkdir(parents=True);shutil.move(str(root),str(moved));loaded=load_settings(moved,moved/'data'/'settings.json')
   self.assertEqual(Path(loaded['model_path']),moved/'models'/'모델 파일 !.gguf');self.assertEqual(Path(loaded['server_path']),moved/'runtime'/'llama-server.exe');self.assertEqual(Path(loaded['output_dir']),moved/'data')
 def test_long_existing_model_path(self):
  with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent.parent) as folder:
   root=Path(folder);model=root/('가'*75)/('나'*75)/('다'*75)/'model.gguf';model.parent.mkdir(parents=True);model.write_bytes(b'GGUF');self.assertGreater(len(str(model)),260)
   relative=portable_path(model,root);self.assertEqual(resolve_path(relative,root),model);self.assertTrue(resolve_path(relative,root).is_file())
 def test_cross_drive_external_model_validation(self):
  root=Path(__file__).resolve().parent.parent
  with tempfile.TemporaryDirectory() as folder:
   model=Path(folder)/'모델 공백!.gguf';model.write_bytes(b'GGUF');self.assertNotEqual(model.drive.lower(),root.drive.lower())
   config=defaults(root);config['model_path']=str(model);checked=validate_settings(config,root)
   self.assertEqual(Path(checked['model_path']),model);self.assertEqual(Path(checked['server_path']),root/'runtime'/'llama-server.exe')
if __name__=='__main__':unittest.main()
