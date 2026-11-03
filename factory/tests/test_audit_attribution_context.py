"""D209 source context is not a verdict; old cases and unclear remain immutable."""
import copy
import hashlib
import random
import unittest
from unittest.mock import patch
from fiqhlab_factory.claims import Corpus
from fiqhlab_factory.lint_claims import attribution_basis
from fiqhlab_factory.audit import items_from_corpus
from fiqhlab_factory import audit_visual as av,file_provider as fp
from fiqhlab_factory.census_extension import _context_comparable


def fixture():
    c=Corpus()
    entries=[('Source',{'id':'src:test','title':'تبيين الحقائق','role':['madhhab_text'],'madhhab':'hanafi'}),
      ('Locus',{'id':'loc:test','source_id':'src:test','vol':1,'page':277,'excerpt':'تجب فيها الزكاة'}),
      ('Claim',{'id':'claim:test','kind':'attribution','subject_ref':'qawl:test','locus_ids':['loc:test'],'extractor':{'model':'deterministic:corroborate_sheet'},'statement':'أبو حنيفة وأصحابه: WAJIB','status':'active','trust':'R1'}),
      ('Qawl',{'id':'qawl:test','masala_id':'masala:test','holder':'أبو حنيفة وأصحابه','madhhab':'hanafi','ruling':{'hukm':'WAJIB','conditions':{'const':True}}}),
      ('Masala',{'id':'masala:test','question_key':'text:q'}),
      ('Text',{'id':'text:q.ar','body':'هل تجب الزكاة؟'})]
    for kind,e in entries:c.entities[e['id']]=e;c.types[e['id']]=kind
    return c


def row(c):
    with patch('fiqhlab_factory.pack.shippable_claims',return_value=[c.entities['claim:test']]):
        return items_from_corpus('test',c)[0]


class AttributionContext(unittest.TestCase):
    def test_zahiri_eligibility_preserves_existing_d209_scope(self):
        c=fixture();c.entities['src:test']['madhhab']='zahiri';c.entities['qawl:test']['madhhab']='zahiri'
        r=row(c);self.assertEqual(r['attribution_basis']['madhhab'],'zahiri')
        self.assertIn('سياق المصدر الموثق',av.prompt_for(r,'كتاب',{},False))

    def test_holder_forgery_cannot_use_context_but_excerpt_and_condition_can(self):
        r=row(fixture());before=copy.deepcopy(r)
        self.assertFalse(av.forge(r,'holder',random.Random(1),[],{'page_text':{r['claim']:'النص'}}))
        self.assertEqual(r,before)
        self.assertTrue(av.forge(r,'excerpt',random.Random(1),[{'page':99,'excerpt':'نص صفحة أخرى'}]))
        self.assertEqual(r['excerpt'],'نص صفحة أخرى');self.assertEqual(r['attribution_basis'],before['attribution_basis'])
        r=copy.deepcopy(before);r['conditions']={'var':'var:x','op':'eq','value':True}
        self.assertTrue(av.forge(r,'condition',random.Random(1),[],{'ar':{}}))
        self.assertFalse(r['conditions']['value']);self.assertEqual(r['attribution_basis'],before['attribution_basis'])
    def test_matching_madhhab_report_is_context_not_verdict(self):
        c=fixture();b=attribution_basis(c,'claim:test');self.assertEqual(b['rule'],'D-209:a2');self.assertNotIn('verdict',b)
        r=row(c);self.assertEqual(r['attribution_basis'],b);p=av.prompt_for(r,'تبيين الحقائق',{},False)
        self.assertIn('لا يلزم أن تكون الدعوى صحيحة',p);self.assertIn('فاختر unclear',p);self.assertIn('حكاية قول مخالف',p)
        self.assertIn('المقتطف',p);self.assertIn('الشرط',p);self.assertNotIn('وأن النسبةَ إلى هذا القائل بعينه،',p)

    def test_comparative_foreign_missing_source_and_other_are_not_eligible(self):
        mutations=[('role',['madhhab_text','comparative']),('madhhab','maliki'),('role',[]),('madhhab',None)]
        for key,value in mutations:
            with self.subTest(key=key,value=value):
                c=fixture();c.entities['src:test'][key]=value;self.assertIsNone(attribution_basis(c,'claim:test'));self.assertNotIn('attribution_basis',row(c))
        c=fixture();c.entities['qawl:test']['madhhab']='other';self.assertIsNone(attribution_basis(c,'claim:test'))

    def test_all_loci_must_be_registered_and_same_madhhab(self):
        c=fixture();c.entities['claim:test']['locus_ids'].append('loc:missing');self.assertIsNone(attribution_basis(c,'claim:test'))
        c=fixture();c.entities['claim:test']['locus_ids'].append('loc:foreign');c.types['loc:foreign']='Locus';c.entities['loc:foreign']={'source_id':'src:missing'}
        self.assertIsNone(attribution_basis(c,'claim:test'))

    def test_non_corroboration_named_holder_does_not_gain_permission(self):
        c=fixture();c.entities['claim:test']['extractor']['model']='ordinary';self.assertIsNone(attribution_basis(c,'claim:test'))
        c.entities['qawl:test']['holder']='تقرير المؤلف في المذهب';self.assertEqual(attribution_basis(c,'claim:test')['claim_kind'],'author_report')

    def test_forged_row_context_cannot_override_registry(self):
        c=fixture();auth=row(c);fake=copy.deepcopy(auth);fake['attribution_basis']['sources'][0]['madhhab']='maliki'
        with self.assertRaises(ValueError):_context_comparable(auth,fake,'v14')
        c.entities['src:test']['role']=['comparative'];actual=row(c)
        with self.assertRaises(ValueError):_context_comparable(actual,auth,'v14')
        with self.assertRaises(ValueError):_context_comparable(auth,auth,'v13')

    def test_old_prompt_and_case_id_are_byte_identical(self):
        r={'page':277,'question':'هل تجب الزكاة؟','holder':'أبو حنيفة وأصحابه','statement':'أبو حنيفة وأصحابه: WAJIB','conditions':{'const':True},'excerpt':'تجب فيها الزكاة','madhhab':'hanafi'}
        p=av.prompt_for(r,'تبيين الحقائق',{},False)
        self.assertEqual(hashlib.sha256(p.encode()).hexdigest(),'daacf5d5cc434bbd9255d4a2aaba534e7367074f25dcd3d1b754707afc34e854')
        self.assertEqual(fp.case_id(p,[b'original-image-bytes']),'e660abdd5ea29a1f')
        r['verdict']='unclear';actual=copy.deepcopy(r);actual['attribution_basis']=attribution_basis(fixture(),'claim:test')
        comparable=_context_comparable(actual,r,'v13');self.assertNotIn('attribution_basis',comparable);self.assertEqual(r['verdict'],'unclear')
        self.assertEqual(av.prompt_for(r,'تبيين الحقائق',{},False),p)

    def test_context_change_gets_new_case_and_both_media_keep_unclear(self):
        c=fixture();r=row(c);old=copy.deepcopy(r);old.pop('attribution_basis');p=av.prompt_for(r,'تبيين الحقائق',{},False);pold=av.prompt_for(old,'تبيين الحقائق',{},False)
        self.assertNotEqual(fp.case_id(p,[b'pixels']),fp.case_id(pold,[b'pixels']))
        text=av.attribution_prompt('اقرأ **نصَّ الصفحة أدناه** وحده. وأن النسبةَ إلى هذا القائل بعينه،',r)
        self.assertIn('سياق المصدر الموثق',text);self.assertIn('فاختر unclear',text)

    def test_old_census_has_no_automatic_v14_upgrade(self):
        self.assertEqual(av.TOOL,'v14');self.assertNotIn('v13',av.TOOL_COMPAT)

if __name__=='__main__':unittest.main()
