"""إعادة بناء لا استعادة بايتية: هوية المدقق الجديدة لا تعيد تسمية أحكام الماضي."""
import json
import os
import subprocess
import sys
import unittest
from unittest import mock
from fiqhlab_factory import audit_visual as av, file_provider as fp
from tests import test_census as tc


class FileAuditorIdentityTest(unittest.TestCase):
    setUp = tc.CensusTest.setUp
    tearDown = tc.CensusTest.tearDown
    rows = tc.CensusTest.rows
    agent = tc.CensusTest.agent
    census = tc.CensusTest.census

    def gpt(self):
        from contextlib import ExitStack
        stack = ExitStack()
        stack.enter_context(mock.patch.object(fp, 'MODEL', 'file:gpt-session'))
        stack.enter_context(mock.patch.object(av, 'AUDITOR', ['file:gpt-session']))
        stack.enter_context(mock.patch.object(av, 'MODEL_TAG', 'file:gpt-session'))
        return stack

    def test_default_and_explicit_choices(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(fp.selected_auditor(), 'file:claude-session')
        with mock.patch.dict(os.environ, {'FIQHLAB_FILE_AUDITOR':'file:gpt-session'}):
            self.assertEqual(fp.selected_auditor(), 'file:gpt-session')
        with mock.patch.dict(os.environ, {'FIQHLAB_FILE_AUDITOR':'invented'}):
            with self.assertRaises(ValueError): fp.selected_auditor()

    def test_actual_import_reads_explicit_identity(self):
        env={**os.environ,'FIQHLAB_FILE_AUDITOR':'file:gpt-session'}
        code='from fiqhlab_factory import file_provider as f,audit_visual as a; assert f.MODEL==a.MODEL_TAG=="file:gpt-session"; assert a.AUDITOR==[f.MODEL]'
        r=subprocess.run([sys.executable,'-c',code],capture_output=True,text=True,env=env)
        self.assertEqual(r.returncode,0,r.stderr)

    def test_gpt_correct_census_keeps_true_identity(self):
        with self.gpt():
            self.census(tc.pool(8))
            self.agent()
            result=self.census(tc.pool(8))
            self.assertTrue(result['status']['complete'],result)
            self.assertTrue(all(r.get('by')=='machine:file:gpt-session' for r in self.rows()))
            self.assertTrue(all(r['by']=='file:gpt-session' for r in fp.verdicts(self.d).values()))

    def test_gpt_missed_forgery_cannot_complete(self):
        with self.gpt():
            self.census(tc.pool(8))
            self.agent(miss_in={'k001'})
            result=self.census(tc.pool(8))
            self.assertFalse(result['status']['complete'])
            self.assertLess(result['status']['correct'],8)

    def test_missing_by_is_historical_claude_only(self):
        self.d.mkdir()
        (self.d/'verdicts.jsonl').write_text(json.dumps({'id':'x','verdict':'correct','why':'old'})+'\n')
        self.assertIn('x',fp.verdicts(self.d,expected_model='file:claude-session'))
        with self.assertRaises(ValueError): fp.verdicts(self.d,expected_model='file:gpt-session')

    def test_foreign_identity_rejected_before_import_write(self):
        self.d.mkdir()
        p=self.d/'verdicts.jsonl'
        p.write_text(json.dumps({'id':'x','verdict':'correct','by':'file:claude-session'})+'\n')
        before=p.read_bytes()
        with self.gpt(), self.assertRaises(ValueError): fp.import_(self.d,[])
        self.assertEqual(p.read_bytes(),before)
        self.assertFalse((self.d/'imports.jsonl').exists())

    def test_foreign_identity_rejected_by_answer(self):
        self.d.mkdir()
        (self.d/'verdicts.jsonl').write_text(json.dumps({'id':'x','verdict':'correct','by':'file:claude-session'})+'\n')
        with self.gpt(), self.assertRaises(ValueError): fp.answer(self.d,[{'text':'question'}])
        self.assertFalse((self.d/'cases.jsonl').exists())

    def test_unknown_explicit_by_cannot_be_legacy(self):
        self.d.mkdir()
        p=self.d/'verdicts.jsonl'
        for actor in ('',None,'file:unknown'):
            p.write_text(json.dumps({'id':'x','by':actor})+'\n')
            with self.assertRaises(ValueError): fp.verdicts(self.d,expected_model='file:claude-session')
