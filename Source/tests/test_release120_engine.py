import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from babel_phase2.engine import generate,InputError,normalize_edit_references
from babel_phase2.timeline_generation import generate_timeline
from babel_phase2.model_adapters import adapter_for_model,ModelArchitectureError

ROOT=Path(__file__).resolve().parents[1]
class Fake:
    def __init__(self,family,text):self.adapter=SimpleNamespace(family=family);self.text=text;self.calls=0
    def chat(self,*a,**k):self.calls+=1;return {'text':self.text,'finish_reason':'stop'}
class ReleaseTests(unittest.TestCase):
    def test_edit_reference_boundaries(self):
        text='image1, image2 and <image3>; image4.png my-image5 /image6 IMAGE7 image8_file'
        self.assertEqual(normalize_edit_references(text),'<image1>, <image2> and <image3>; image4.png my-image5 /image6 <image7> image8_file')
        self.assertEqual(normalize_edit_references(normalize_edit_references(text)),normalize_edit_references(text))
    def test_only_edit_output_changes(self):
        server=Fake('qwen35','Use image1 and <image2>.')
        result=generate(server,ROOT/'generators','qwen_image','원본을 변경',options={'qwen_mode':'edit'})
        self.assertEqual(result['prompt'],'Use <image1> and <image2>.')
        self.assertEqual(result['raw_qwen_output'],'Use image1 and <image2>.')
        result=generate(server,ROOT/'generators','qwen_image','원본',options={'qwen_mode':'generation'})
        self.assertEqual(result['prompt'],'Use image1 and <image2>.')
    def test_h3_is_rejected_before_inference(self):
        server=Fake('gemma4','text')
        with self.assertRaises(InputError):generate(server,ROOT/'generators','minimax_h3','사람이 걷는다')
        with self.assertRaises(InputError):generate_timeline(server,ROOT/'generators','0~2초: 걷는다','N/A','N/A')
        self.assertEqual(server.calls,0)
    def test_metadata_selection_and_excluded_architectures(self):
        with patch('babel_phase2.model_adapters.inspect') as inspect:
            inspect.return_value={'metadata':{'general.architecture':'qwen3'}}
            self.assertEqual(adapter_for_model('x').family,'qwen3')
            inspect.return_value={'metadata':{'general.architecture':'gemma4','general.basename':'gemma-4-E4B-it-OBLITERATED','general.file_type':7,'tokenizer.chat_template':'template'}}
            self.assertEqual(adapter_for_model('x').family,'gemma4')
            inspect.return_value['metadata']['general.basename']='other'
            with self.assertRaises(ModelArchitectureError):adapter_for_model('x')
            inspect.return_value={'metadata':{'general.architecture':'mistral3'}}
            with self.assertRaises(ModelArchitectureError):adapter_for_model('x')
