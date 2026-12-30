import sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/ue_wrapper'))
from run_calibration_session import CalibrationSession
from run_additive_session import AdditiveSession
from run_cohort_replacement_session import CohortReplacementSession
class CalibrationTests(unittest.TestCase):
 def test_passive_service_has_no_diagnostic_arguments(self):
  s=CalibrationSession.__new__(CalibrationSession);s.env={};s.receiver=NS();s.pid=1;s.work=Path('work');s.ue_exe=Path('ue.exe')
  with patch('ue_play.CohortSourceService') as service:s._after_launch()
  self.assertEqual(set(service.call_args.kwargs),{'replacement','world_offset','environment','consumer'})
  self.assertTrue(service.call_args.kwargs['replacement']);service.return_value.start.assert_called_once()
 def test_calibration_enables_accepted_damage_without_diagnostic_service(self):
  s=CalibrationSession.__new__(CalibrationSession);s.args=NS(damage_textures=False)
  with patch.object(CohortReplacementSession,'_prepare',return_value=True):s._prepare()
  self.assertTrue(s.args.damage_textures)
  s.env={};s.receiver=NS(break_models=False)
  with patch.object(CohortReplacementSession,'_prepare_game'):s._prepare_game()
  self.assertEqual(s.env['SFC_DAMAGE_TEXTURES'],'1')
  self.assertEqual(s.env['SFC_UE_COMPARISON'],'1')
 def test_calibration_enables_break_source_and_decoder_without_checkout_service(self):
  s=CalibrationSession.__new__(CalibrationSession);s.args=NS(damage_textures=False,break_models=False)
  with patch.object(CohortReplacementSession,'_prepare',return_value=True):s._prepare()
  self.assertTrue(s.args.break_models)
  s.env={'SFC_BREAK_SCENE':'0','SFC_NATIVE_GATE_DIAGNOSTICS':'0','SFC_PLAY_SESSION':'1'}
  s.receiver=NS(break_models=False)
  with patch.object(CohortReplacementSession,'_prepare_game'):s._prepare_game()
  self.assertTrue(s.receiver.break_models)
  self.assertEqual(s.env['SFC_BREAK_SCENE'],'1')
  self.assertEqual(s.env['SFC_NATIVE_GATE_DIAGNOSTICS'],'0')
  self.assertEqual(s.env['SFC_PLAY_SESSION'],'1')
 def test_normal_import_excludes_break_and_performance_checkout(self):
  import subprocess
  result=subprocess.run([sys.executable,'-B','-c',
   "import sys;sys.path.insert(0,'tools/ue_wrapper');import run_calibration_session;"
   "assert 'run_break_session' not in sys.modules;assert 'run_damage_session' not in sys.modules;"
   "assert 'performance_monitor' not in sys.modules"],cwd=ROOT,capture_output=True,text=True)
  self.assertEqual(result.returncode,0,result.stderr)
 def test_controller_keeps_zero_untimed_duration(self):
  s=CalibrationSession.__new__(CalibrationSession)
  with patch('run_additive_session.Session._configure_controller') as base:s._configure_controller()
  base.assert_called_once_with(s)
 def test_enforce_never_beeps_or_checks_elapsed_deadline(self):
  s=CalibrationSession.__new__(CalibrationSession);s.exit_monitor=NS(check=lambda:None);s.service=NS(poll=lambda:None);s.deadline=-1
  s.enforce()
 def test_actual_controller_config_uses_zero_duration(self):
  s=CalibrationSession.__new__(CalibrationSession)
  with tempfile.TemporaryDirectory() as tmp:
   s.work=Path(tmp);s.pid=42;s.receiver=NS(name='fixture-source');s.metadata={}
   s._configure_controller()
   text=s.config.read_text(encoding='utf-16')
   self.assertIn('MaxSeconds=0',text);self.assertEqual(s.controller_args[s.controller_args.index('--max-seconds')+1],'0')
 def test_actual_cmd_selects_calibration_only_for_explicit_flag(self):
  import subprocess
  with tempfile.TemporaryDirectory(prefix='sfc calibration ') as tmp:
   folder=Path(tmp);cmd=folder/'launch.cmd'
   cmd.write_bytes((ROOT/'tools/ue_wrapper/start_cohort_replacement_session.cmd').read_bytes())
   for name,kind in [('run_calibration_session.py','untimed'),('run_cohort_replacement_session.py','timed')]:
    (folder/name).write_text('print('+repr(kind)+')')
   args=['cmd.exe','/d','/c',str(cmd),'--appearance-profile',str(folder/'profile.json'),'--appearance-live-channel','Local\\SFCUEAppearance-0123456789abcdef0123456789abcdef','--calibration']
   result=subprocess.run('cmd.exe /d /v:off /s /c "'+subprocess.list2cmdline([str(cmd)]+args[4:])+'"',capture_output=True,text=True)
   self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertEqual(result.stdout.strip(),'untimed')
   result=subprocess.run('cmd.exe /d /v:off /s /c "'+subprocess.list2cmdline([str(cmd)]+args[4:6])+'"',capture_output=True,text=True)
   self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertEqual(result.stdout.strip(),'timed')
 def test_cleanup_after_parent_run(self):
  s=CalibrationSession.__new__(CalibrationSession);s.work=Path('owned-run')
  with patch.object(CohortReplacementSession,'run'),patch('session_recording.finish',return_value={'removed':1}) as finish:
   s.run()
  finish.assert_called_once()
if __name__=='__main__':unittest.main()
