"""D-314: تعطيل القيمة وعزل إعادة الاعتماد، باختبارات اصطناعية بلا نموذج أو شبكة."""
import copy
import hashlib
import json
import os
import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import audit, audit_visual as av, file_provider as fp, llm
from test_audit_visual import pool
import test_census as census_tests
from test_census import LEAVES, fetch
import test_census_recheck as recheck_tests
import test_census_extension as extension_tests


def snapshot(root):
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob('*') if p.is_file()}


class ValueDisabledTest(unittest.TestCase):
    def test_value_refusal_precedes_all_access_and_rng(self):
        class Poison(dict):
            def get(self, *args):
                raise AssertionError('لا قراءة للصف أو السياق')
            def __bool__(self):
                raise AssertionError('لا فحص للسياق')
        rnd = random.Random(12)
        before = rnd.getstate()
        self.assertFalse(av.forge(Poison(), 'value', rnd, Poison(), Poison()))
        self.assertEqual(before, rnd.getstate())

    def test_alternative_narrations_labels_missing_fields_are_untouched(self):
        for value in [None, {}, 'four', {'var': 'v'}, {'value': 'four'}, {'var': 'v', 'value': 'four'}]:
            for text in ['أربعة وفي رواية عنه خمسة', 'أربعة', '']:
                row = {'value': value, 'excerpt': text, 'holder': 'أحمد', 'masala': 'm'}
                ctx = {'vars': {'v': {'values': ['four', 'four_alias', 'five']}}}
                others = [copy.deepcopy(row)]
                saved = copy.deepcopy((row, ctx, others))
                rnd = random.Random(2); state = rnd.getstate()
                self.assertFalse(av.forge(row, 'value', rnd, others, ctx))
                self.assertEqual(saved, (row, ctx, others))
                self.assertEqual(state, rnd.getstate())
        self.assertNotIn('value', av.FORGE_KINDS)

    def test_value_display_keeps_same_labels(self):
        a = {'value': {'var': 'v', 'value': 'a'}}
        b = {'value': {'var': 'v', 'value': 'b'}}
        ar = {'val': {('v', 'a'): 'أربعة', ('v', 'b'): 'أربعة'}}
        self.assertEqual(av.say_ruling(a, ar), av.say_ruling(b, ar))
        self.assertIn('أربعة', av.say_ruling(a, ar))
        self.assertEqual((.98, .2, 5, 4), (av.THRESHOLD, av.FORGE_RATIO, av.CENSUS_BATCH, av.CENSUS_REAL))

    def test_case_namespaces_preserve_old_and_separate_new(self):
        for kind, function in [('census', av.census_case), ('recheck', av.recheck_case)]:
            old = hashlib.sha256(f'{kind}:k001:raw'.encode()).hexdigest()[:16]
            self.assertEqual(old, function('k001', 'raw', forgery=3))
            self.assertNotEqual(old, function('k001', 'raw'))
            self.assertEqual(function('k001', 'raw'), function('k001', 'raw', forgery=4))
            for bad in [None, 2, 5, '4', 4.0, True]:
                with self.assertRaises(ValueError): function('k001', 'raw', forgery=bad)

    def test_active_interfaces_refuse_history_unknown_and_injected_types_before_effects(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); sheet = root/'p.census.jsonl'
            good = {'_audit': 'p', 'kind': 'census', 'tool': av.TOOL, 'forgery': av.FORGERY, 'auditor': av.AUDITOR}
            bads = [(dict(good, forgery=v), []) for v in (3, 99, None, '4', 4.0)]
            bads += [(dict(good, tool='v99'), [])]
            bads += [(good, [{'_forge': k}]) for k in ('value', 'mystery')]
            bads += [(good, [{'batch_state':'legacy','legacy':{'forged':1,'forged_caught':1}}])]
            bads += [(good, [{'_case': av.census_case('k001', 'cid', 3), '_cid': 'cid', 'batch': 'k001'}])]
            for head, rows in bads:
                av._write(sheet, head, rows); before = snapshot(root)
                with mock.patch.object(av, '_auditor_client') as client, mock.patch.object(fp, 'write_case') as write:
                    with self.assertRaises(SystemExit): av.run(sheet)
                    with self.assertRaises(SystemExit): av.report(sheet, log=True, out_dir=root/'log')
                    with self.assertRaises(SystemExit):
                        av.census('p', out_dir=root, provider=root/'fp', pool=[], leaves_index={}, titles={}, ar={})
                    with self.assertRaises(SystemExit):
                        av.census_recheck('p', [], '', [], out_dir=root, provider=root/'fp', pool=[], leaves_index={}, titles={}, ar={})
                    client.assert_not_called(); write.assert_not_called()
                self.assertEqual(before, snapshot(root))

    def test_legacy_shortcut_is_blocked_even_with_relabelled_current_head(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); sheet = root/'old.jsonl'
            av._write(sheet, {'tool': 'v14', 'forgery': 4, 'auditor': av.AUDITOR}, [{'_forge':'value'}])
            before = snapshot(root)
            with mock.patch.object(av, '_case_of', side_effect=AssertionError('لا غسل للهوية')):
                result, stats = av.legacy_trust(root, [sheet], {}, {}, {}, fetch)
            self.assertEqual({}, result)
            self.assertTrue(stats['blocked_missing_generator_provenance'])
            self.assertEqual(before, snapshot(root))

    def test_run_file_provider_does_not_reuse_raw_old_answer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); d = root/'fp'; d.mkdir(); sheet = root/'p.jsonl'
            row = pool(1)[0] | {'_archive':'arch', '_leaf':0, '_leaf2':None}
            prompt = av.prompt_for(row, '', {}, False); raw = fp.case_id(prompt, [fetch('arch',0)])
            old = {'id': raw, 'verdict':'correct', 'why':'قديم', 'by':av.MODEL_TAG, 'file_sha256':'old'}
            (d/'verdicts.jsonl').write_text(json.dumps(old)+'\n'); old_bytes=(d/'verdicts.jsonl').read_bytes()
            av._write(sheet, {'_audit':'p', 'tool':av.TOOL,'forgery':4,'auditor':av.AUDITOR}, [row])
            with mock.patch.dict(os.environ, {'FIQHLAB_FILE_PROVIDER':str(d)}), mock.patch.object(llm,'USAGE',Path(os.devnull)):
                client=llm.Client(av.AUDITOR)
                st=av.run(sheet,client=client,fetch=fetch,leaves=LEAVES,titles={},ar={})
                self.assertEqual(1,st['pending']); self.assertIsNone(av.read_sheet(sheet)[1][0]['verdict'])
                cid=fp.scoped_case_id(raw,'audit-visual:forgery:4')
                self.assertEqual([cid],list(fp.cases(d))); self.assertEqual(prompt,fp.cases(d)[cid]['prompt'])
                self.assertEqual(old_bytes,(d/'verdicts.jsonl').read_bytes())
                before=snapshot(d); av.run(sheet,client=client,fetch=fetch,leaves=LEAVES,titles={},ar={})
                self.assertEqual(before,snapshot(d))
                ans=root/'answers.json';ans.write_text(json.dumps([{'id':cid,'verdict':'correct','why':'جديد'}]))
                self.assertEqual(1,fp.import_(d,[ans])['accepted'])
                av.run(sheet,client=client,fetch=fetch,leaves=LEAVES,titles={},ar={})
                self.assertEqual('جديد',av.read_sheet(sheet)[1][0]['note'])
                # المعامل الافتراضي للمزوّد ما زال يقرأ معرفه القديم بلا إعادة كتابة.
                parts=[{'text':prompt}]
                import base64
                parts.append({'inline_data':{'data':base64.b64encode(fetch('arch',0)).decode()}})
                self.assertEqual('قديم',json.loads(fp.answer(d,parts))['why'])

    def test_sample_and_census_select_no_value_and_fail_without_partial_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with mock.patch.object(av,'forge',wraps=av.forge) as forge:
                sheet=av.sample('p',pool=pool(),leaves_index=LEAVES,out_dir=root/'sample')
                self.assertTrue(forge.call_args_list)
                self.assertNotIn('value',[c.args[1] for c in forge.call_args_list])
                self.assertNotIn('value',[r.get('_forge') for r in av.read_sheet(sheet)[1]])
            with mock.patch.object(av,'forge',return_value=False):
                before=snapshot(root)
                with self.assertRaises(SystemExit): av.sample('p',pool=pool(),out_dir=root/'fail')
                self.assertEqual(before,snapshot(root))
                with self.assertRaises(SystemExit):
                    av.census('p',pool=pool(12),leaves_index=LEAVES,out_dir=root/'census',provider=root/'fp',fetch=fetch,titles={},ar={},legacy_sheets=[])
                self.assertEqual(before,snapshot(root))

    def test_census_old_answers_and_mixed_versions_cannot_settle_new_batch(self):
        helper=census_tests.CensusTest();helper.setUp();self.addCleanup(helper.tearDown)
        helper.census(pool(12)); rows=helper.rows()
        self.assertNotIn('value',[r.get('_forge') for r in rows])
        old=[]
        for row in rows:
            cid=av.census_case(row['batch'],row['_cid'],3)
            old.append({'id':cid,'verdict':'wrong' if row.get('_forge') else 'correct','by':av.MODEL_TAG,'file_sha256':'old'})
        path=helper.d/'verdicts.jsonl';path.write_text(''.join(json.dumps(r)+'\n' for r in old))
        helper.census(pool(12));self.assertTrue(all(r['verdict'] is None for r in helper.rows()))
        # لا دفعة من أربعة أجوبة4 ومزوّرة3.
        mixed=[{'id':r['_case'],'verdict':'correct','by':av.MODEL_TAG,'file_sha256':'mixed'} for r in rows if not r.get('_forge')]
        path.write_text(''.join(json.dumps(r)+'\n' for r in old+mixed))
        helper.census(pool(12));self.assertTrue(all(r['verdict'] is None for r in helper.rows()))

    def test_recheck_namespaces_shortage_and_old_ledger_are_closed(self):
        helper=recheck_tests.RecheckTest();helper.setUp();self.addCleanup(helper.tearDown)
        before=snapshot(Path(helper.tmp.name))
        with mock.patch.object(av,'forge',return_value=False), self.assertRaises(SystemExit): helper.recheck([helper.target])
        self.assertEqual(before,snapshot(Path(helper.tmp.name)))
        with mock.patch.object(av,'forge',wraps=av.forge) as forge: helper.recheck([helper.target])
        self.assertNotIn('value',[c.args[1] for c in forge.call_args_list])
        ledger=helper.ledger();path=helper.d/'verdicts.jsonl'
        with path.open('a') as f:
            for row in ledger:
                f.write(json.dumps({'id':av.recheck_case(row['batch'],row['_cid'],3),'verdict':'wrong' if row.get('_forge') else 'correct','by':av.MODEL_TAG,'file_sha256':'old'})+'\n')
        st=helper.recheck();self.assertEqual(0,st['settled_trusted']);self.assertEqual(2,st['waiting_batches'])
        p=av.recheck_path('faraid',helper.out);head,rs=av.read_sheet(p);head['forgery']=3;av._write(p,head,rs)
        before=snapshot(Path(helper.tmp.name))
        with self.assertRaises(SystemExit):helper.recheck()
        self.assertEqual(before,snapshot(Path(helper.tmp.name)))

    def test_extension_exact_directional_matrix(self):
        matrix=[('v13',3,'v13',3,True),('v13',3,'v14',3,True),('v14',3,'v13',3,False),
                ('v14',4,'v14',4,True),('v13',3,'v14',4,False),('v14',3,'v14',4,False),
                ('v14',4,'v14',3,False),('v13',4,'v13',4,False),('v14',99,'v14',99,False)]
        for bt,bf,rt,rf,ok in matrix:
            with self.subTest(base=(bt,bf),round=(rt,rf)):
                h=extension_tests.ExtensionTest();h.setUp()
                try:
                    # أصل مستقل لا يُعاد ترقيمه ليوافق الجولة.
                    h.base_rows[0]=dict(h.base_rows[0],tool=bt,forgery=bf)
                    h.write_jsonl(h.base,h.base_rows)
                    h.head=dict(h.head,tool=rt,forgery=rf)
                    if rf not in (3,4):
                        h.head['forgery']=3;h.rebuild();h.head['forgery']=rf;h.rewrite_sheet()
                    else:h.rebuild()
                    result=h.status()
                    self.assertEqual(ok,result['complete'],result)
                finally:h.doCleanups()

    def test_sample_refuses_existing_sheet_or_pool_before_generation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); path=root/'p.v1.jsonl';side=audit.pool_path(path)
            for target in (path,side):
                target.write_bytes(b'old immutable history\n');before=snapshot(root)
                with mock.patch.object(av,'forge',side_effect=AssertionError('لا توليد')), self.assertRaises(SystemExit):
                    av.sample('p',seed=1,pool=pool(),out_dir=root)
                self.assertEqual(before,snapshot(root))
                target.unlink()

    def test_cli_history_is_explicitly_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'old.jsonl';av._write(p,{'_audit':'p','tool':'v14','forgery':3},[])
            before=snapshot(Path(tmp))
            self.assertEqual(1,av.main(['report',str(p),'--read-only']))
            self.assertEqual(before,snapshot(Path(tmp)))
            with self.assertRaises(SystemExit):av.main(['report',str(p)])

    def test_value_only_pool_fails_with_real_forge_without_partial_files(self):
        rows=[{'claim':f'c:{i}','qawl':f'q:{i}','masala':f'm:{i}','holder':'المذهب',
               'question':'كم المقدار؟','statement':'المذهب: THABIT','excerpt':'أربعة وفي رواية خمسة',
               'page':1,'source':'src:test','conditions':{'const':True},
               'value':{'var':'v','value':'four'}} for i in range(120)]
        ctx={'vars':{'v':{'type':'enum','values':['four','five']}}}
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);before=copy.deepcopy(rows)
            with self.assertRaisesRegex(SystemExit,'0 من 20'):
                av.sample('p',pool=rows,ctx=ctx,leaves_index={},out_dir=root/'new')
            self.assertEqual({},snapshot(root));self.assertEqual(before,rows)

    def test_historical_report_preserves_outcome_bytes_and_no_new_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/'old.jsonl'
            rows=[{'claim':str(i),'verdict':'wrong' if i<20 else 'correct',
                   **({'_forge':'value'} if i<20 else {})} for i in range(100)]
            av._write(p,{'_audit':'p','tool':'v14','forgery':3,'seed':1,'population':120},rows)
            before=snapshot(root);result=av.report(p,log=False)
            self.assertTrue(result['pass']);self.assertEqual((20,80,1.0),(result['forged_caught'],result['correct'],result['accuracy']))
            self.assertEqual(before,snapshot(root))
            with self.assertRaises(SystemExit):av.report(p,log=True,out_dir=root)
            self.assertEqual(before,snapshot(root))

    def test_client_namespace_is_file_only_and_default_file_identity_is_unchanged(self):
        with mock.patch.object(llm,'provider_keys',return_value=['test']), mock.patch.object(llm,'USAGE',Path(os.devnull)):
            c=llm.Client(['groq:test'])
            with mock.patch.object(c,'_call',return_value=('{"verdict":"correct"}',{})) as call:
                c.ask('نفس النص',image=b'IMAGE');before=call.call_args
                c.ask('نفس النص',image=b'IMAGE',case_namespace='audit-visual:forgery:4')
                self.assertEqual(before,call.call_args)
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ,{'FIQHLAB_FILE_PROVIDER':tmp}):
            c=llm.Client(av.AUDITOR)
            with self.assertRaises(llm.Pending):c.ask('نص',image=b'IMAGE')
            self.assertEqual([fp.case_id('نص',b'IMAGE')],list(fp.cases(Path(tmp))))

    def test_neighbor_review_checks_original_identity_without_accepting_v3_or_unlinked_history(self):
        head={'kind':'census','tool':av.TOOL,'forgery':4,'auditor':av.AUDITOR}
        cid=av.census_case('k001','old-image')
        row={'batch':'k001','_case':cid,'_cid':'new-image','rechecks':[
            {'state':'accepted','prior':{'batch':'k001','_case':cid,'_cid':'old-image'},
             'neighbor':{'cid_was':'old-image'}}]}
        av._require_current(head,[row])
        # المراجعة الثانية تحفظ هوية الحالة الجديدة، والأصل الأول يظل مرتبطًا بمعرف التعداد.
        row['rechecks'].append({'state':'open','prior':{'batch':'k001','_case':cid,'_cid':'new-image'},
                                'neighbor':{'cid_was':'new-image'}})
        row['_cid']='third-image';av._require_current(head,[row])
        for key,value in [('_case',av.census_case('k001','old-image',3)),('_cid','wrong-cid'),('batch','k999')]:
            bad=copy.deepcopy(row);bad['rechecks'][0]['prior'][key]=value
            with self.assertRaises(SystemExit):av._require_current(head,[bad])
        bad=copy.deepcopy(row);bad['rechecks'][0]['neighbor']['cid_was']='unlinked'
        with self.assertRaises(SystemExit):av._require_current(head,[bad])
        for field,value in [('prior',None),('prior',[]),('neighbor',[]),('neighbor',None)]:
            bad=copy.deepcopy(row);bad['rechecks'][0][field]=value
            with self.assertRaises(SystemExit):av._require_current(head,[bad])
        bad=copy.deepcopy(row);old=av.census_case('k001','old-image',3)
        bad['_case']=old;bad['rechecks'][0]['prior']['_case']=old
        with self.assertRaises(SystemExit):av._require_current(head,[bad])

    def test_second_neighbor_review_keeps_original_case_after_first_acceptance(self):
        import test_supplementary_leaves as supp_tests
        helper=supp_tests.SuppRecheckTest();helper.setUp();self.addCleanup(helper.tearDown)
        helper.recheck([helper.target],refresh=True)
        helper.agent({'r001':'correct','r002':'correct'})
        self.assertEqual(1,helper.recheck()['accepted']);helper.census()
        original=helper.row(helper.target)['_case']
        helper.recheck([helper.target],refresh=False)
        helper.agent({'r003':'correct','r004':'correct'})
        self.assertEqual(1,helper.recheck()['accepted']);helper.census()
        self.assertEqual(original,helper.row(helper.target)['_case'])
