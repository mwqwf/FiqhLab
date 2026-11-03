"""إنشاء سؤال قيمة صريح لوجه جسر: محجوب وبلا أحكام، مع رفض ذري وتوافق «هل»."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from fiqhlab_factory import curate
from fiqhlab_factory.claims import load
from tests.test_audit import pack_dir
from tests.test_d105_resolution import _jsonl, _write

MID='masala:faraid.m01.method'
VID='var:faraid.m01.method.answer'
def operation():
 return {'op':'new_masala','masala':MID,'for_khilaf':'khilaf:test','file':'part.jsonl','why':'سؤال قيمة مستقل لوجه جسر',
         'title':{'ar':'صفة الضم','en':'Combining method'},'question':{'ar':'ما صفة ضم النقدين؟','en':'How are the currencies combined?'},
         'answer_variable':{'key':'answer','name':{'ar':'طريقة الضم','en':'Combination method'},'values':{
          'by_parts':{'ar':'بالأجزاء','en':'By parts'},'by_value':{'ar':'بالقيمة','en':'By value'}}}}
class NewValueMasala(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.base=pack_dir(Path(t.name)/'claims',n=1);self.part=self.base/'faraid/part.jsonl'
  rs=_jsonl(self.part);rs.append({'entity':'KhilafLink','code':'khilaf:test','kind':'khilaf','madhahib':['hanbali'],'masail':[], 'links':{},'unlinked':{'hanbali':'لا شاهد بعد'},'candidates':[]});_write(self.part,rs);self.store=curate.Store(self.base,'faraid')
 def snapshot(self):
  return json.dumps({str(p):rs for p,rs in self.store.files.items()},ensure_ascii=False,sort_keys=True),sorted(self.store.taken),self.part.read_bytes()
 def refuse(self,op):
  before=self.snapshot()
  with self.assertRaises(SystemExit):curate.new_masala(self.store,op)
  self.assertEqual(before,self.snapshot())
 def test_creates_held_enum_and_bilingual_machine_text_only(self):
  self.assertTrue(curate.new_masala(self.store,operation()));_,m=self.store.find(MID);_,v=self.store.find(VID)
  self.assertEqual(['var:faraid.m01.method.answer'],m['variables']);self.assertIn(curate.HELD,m['tags']);self.assertEqual(('enum','jawab',['by_parts','by_value']),(v['type'],v['role'],v['values']))
  self.assertFalse([r for typ in ('Qawl','Claim') for r in self.store.all(typ) if r.get('masala_id')==MID or r.get('subject_ref','').startswith('qawl:faraid.m01.method')])
  for owner in (MID,VID):
   ts=[r for r in self.store.all('Text') if r['owner_ref']==owner];self.assertEqual({'ar','en'},{r['lang'] for r in ts});self.assertTrue(all(r['provenance']=='machine' for r in ts))
  for p,rs in self.store.files.items():_write(p,rs)
  self.assertEqual([],load(self.base).errors)
 def test_idempotent_exact_repetition(self):
  op=operation();curate.new_masala(self.store,op);before=self.snapshot();self.assertFalse(curate.new_masala(self.store,op));self.assertEqual(before,self.snapshot())
 def test_repeated_definition_cannot_change_values_or_text(self):
  curate.new_masala(self.store,operation())
  for change in ('values','question','omit'):
   op=operation()
   if change=='values':op['answer_variable']['values']['by_parts']['ar']='تغيير'
   elif change=='question':op['question']['ar']='كيف يتغير الجواب؟'
   else:del op['answer_variable']
   with self.subTest(change=change):self.refuse(op)
 def test_missing_or_invalid_answer_spec_is_atomic(self):
  for spec in (None,{},[],{'key':'answer','name':{},'values':{}},dict(operation()['answer_variable'],role='shart'),dict(operation()['answer_variable'],key='../answer')):
   op=operation();op['answer_variable']=spec
   with self.subTest(spec=spec):self.refuse(op)
 def test_translation_and_value_key_guards_are_atomic(self):
  for change in ('empty_name','missing_english','one_value','invalid_key'):
   op=operation();v=op['answer_variable']
   if change=='empty_name':v['name']['ar']=' '
   elif change=='missing_english':del v['values']['by_value']['en']
   elif change=='one_value':del v['values']['by_value']
   else:v['values']['not valid']=v['values'].pop('by_parts')
   with self.subTest(change=change):self.refuse(op)
 def test_question_contract_is_local_and_not_a_guard_bypass(self):
  for question in ('هل يضم النقدان؟','تضم الأموال بالقيمة','ما صفة الضم وهل يجب؟','ما صفة الضم ومن يجيزه؟','ما صفة الضم؛وكم نصاب الذهب؟','ما صفة الضم ولمن يجب؟','ما صفة الضم وكم نصاب الذهب؟','كيف يضم الذهب إلى الفضة وهل تجب زكاة الحلي؟','ما صفة الضم؟ وما شرطه؟','ما صفة الضم؟ وتجب الزكاة','ما صفة الضم'):
   op=operation();op['question']['ar']=question
   with self.subTest(question=question):self.refuse(op)
 def test_value_question_without_explicit_spec_remains_rejected(self):
  op=operation();del op['answer_variable'];self.refuse(op)
 def test_answer_definition_does_not_expand_old_split_route(self):
  op=operation();del op['for_khilaf'];op['split_from']='masala:faraid.m01';self.refuse(op)
 def test_all_generated_ids_respect_lock_including_value_labels(self):
  for ident in (VID,'text:faraid.m01.method.answer.name.value.by_parts.en'):
   with self.subTest(ident=ident):
    self.store.taken.add(ident);self.refuse(operation());self.store.taken.remove(ident)
 def test_legacy_hal_has_same_rows_and_no_answer(self):
  op=operation();del op['answer_variable'];op['question']={'ar':'هل يضم النقدان؟','en':'Are they combined?'};curate.new_masala(self.store,op);_,m=self.store.find(MID);self.assertEqual([],m['variables']);self.assertFalse([v for v in self.store.all('Variable') if v.get('role')=='jawab'])
 def test_non_string_title_or_question_refuses_before_any_mutation(self):
  for section in ('title','question'):
   for lang in ('ar','en'):
    op=operation();op[section][lang]=['ليس نصا']
    with self.subTest(section=section,lang=lang):self.refuse(op)
 def test_old_split_idempotence_survives_later_answer_variable(self):
  old=self.store.all('Masala')[0];old['tags']=[curate.HELD]
  op=operation();del op['answer_variable'];del op['for_khilaf'];op['split_from']=old['id'];op['question']={'ar':'هل يضم النقدان؟','en':'Are they combined?'}
  curate.new_masala(self.store,op);f,m=self.store.find(MID);m['variables']=[VID];self.store.files[f].append({'entity':'Variable','id':VID,'name_key':'text:late.name','type':'enum','role':'jawab','values':['a','b']});before=self.snapshot();self.assertFalse(curate.new_masala(self.store,op));self.assertEqual(before,self.snapshot())
 def test_missing_bridge_and_missing_file_do_not_mutate(self):
  for field,value in [('for_khilaf','khilaf:missing'),('file','absent.jsonl')]:
   op=operation();op[field]=value
   with self.subTest(field=field):self.refuse(op)
if __name__=='__main__':unittest.main()
