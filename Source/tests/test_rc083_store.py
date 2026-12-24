import tempfile,unittest
from pathlib import Path
from prompt_store import PromptLibrary,LibraryError
class Deletion(unittest.TestCase):
 def test_atomic_bulk_delete(self):
  with tempfile.TemporaryDirectory() as d:
   store=PromptLibrary(Path(d)/'library.sqlite3');record={'title':'test','modality':'image','generator':'flux','profile_id':'default','workflow':'normal','korean':'여우','english':'A fox.','variant':None,'mode':None,'negative':None,'settings':{},'h3':{}}
   a=store.save(record);b=store.save(record)
   with self.assertRaises(LibraryError):store.delete_many([a['id'],'missing'])
   self.assertEqual(len(store.list()),2)
   store.delete_many([a['id'],b['id']]);self.assertEqual(store.list(),[])
if __name__=='__main__':unittest.main()
