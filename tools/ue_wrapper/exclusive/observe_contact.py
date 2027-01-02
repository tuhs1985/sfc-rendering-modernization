"""Explicit OP observation in the existing native test-copy transaction."""
import json
import re
import sys

from observe_scene import SceneObservation, check, DLL as ORIGINAL, sha
from observe_operations import check_exit
from operation_trace import demand, EVENT, SIZE, PACKED, LIMIT
import source_maps as graphics
from contact_trace import Contact, PROBE, TRIAL, WorldContact, WORLD_PROBE, EffectsContact, EFFECTS_PROBE
import stage_contact as stage
from verify_contact import verify


class CompleteGraphics(graphics.Survey):
    def __init__(self,trial):
        self.trial=trial
        super().__init__()

    def collect(self,folder,pid,offers,*,fixture=False):
        check_exit(self.trial,pid)
        demand(not fixture,'Wrong graphics source')
        return super().collect(folder,pid,offers,fixture=False)


def bound(original,proof):
    demand(original==ORIGINAL and sha(original)==proof['scene']['observer'] and
           stage.DLL.resolve()==stage.DLL and sha(stage.DLL)==proof['contact'] and
           proof['contact']!=proof['scene']['observer'] and proof['version']==graphics.VERSION and
           proof['native_version']==Contact.version and proof['replacement'] is False and
           proof['suppression'] is False,'Stale OP contact or incorrect parent')
    return stage.DLL


def valid(capture,route,pid):
    return bool(capture and route and pid and route['pid']==pid and not route['fixture'] and
            not route['discarded'] and not route['other_thread_events'] and
            re.fullmatch('[0-9a-f]{64}',capture['sha256']) and
            all(capture[k] and capture[k]==route[k] for k in ('pid','hz','thread')) and
            capture['version']==graphics.VERSION and not capture['discarded'] and not capture['other'] and
            0<capture['closed']<=capture['bytes']<=SIZE and not capture['closed']%EVENT.size and
            not capture['bytes']%EVENT.size and 0<capture['compressed']<=PACKED and
            0<capture['peak_pending']<=capture['capacity']==LIMIT)


class ContactTrial(SceneObservation):
    probe_id=PROBE
    label=TRIAL
    detail=SceneObservation.detail+(' Passive OP only. Scene v65, source v73 up to 32 MiB compressed, '
            'translated v69 up to 64 MiB compressed. No screenshots or input capture.')
    files=stage
    receipt=staticmethod(verify)
    contact=source_report=None

    def __init__(self,argv):
        # The original control already established the mission transition.
        # Keep its default. A short text follow-up still uses every observer.
        self.effects=argv[:1]==['--effects']
        self.world=self.effects or argv[:1]==['--world']
        if self.world:
            self.probe_id=WORLD_PROBE
            self.detail=self.detail.replace('source v73','source v74')+(' Private tactical samples include '
                'projected effects and local glyph keys that can identify HUD labels. No pixel or input capture.')
        if self.effects:
            self.probe_id=EFFECTS_PROBE
            self.detail=self.detail.replace('source v74','source v75')+' Includes direct effect samples.'
        text=argv[:1]==['--text'] or self.world
        if text:
            argv=argv[1:]
        if argv not in ([],['--execute']):
            raise ValueError('Usage: check_contact.cmd [--text|--world|--effects] [--execute]')
        super().__init__(argv if text else ['--two-missions',*argv])
        self.preflight_message='OP contact preflight PASS. No game or renderer started.'

    def _prepare(self):
        ready=super()._prepare()
        demand(self.proof['scene']==self.scene_proof,'Different scene parent')
        bound(ORIGINAL,self.proof)
        demand(not self.world or self.proof.get('world_version')==WorldContact.version,
               'No world sample qualification')
        demand(not self.effects or self.proof.get('effects_version')==EffectsContact.version,
               'No effect sample qualification')
        return ready

    def observer(self):
        return CompleteGraphics(self)

    def _prepare_game(self):
        super()._prepare_game()
        demand(self.proof['scene']==self.scene_proof,'Different scene parent')
        component=bound(self.component_path,self.proof)
        self.contact=(EffectsContact if self.effects else WorldContact if self.world else Contact)(self.scenes.name)
        self.env['SFC_CONTACT_OBS']=self.contact.name
        self.metadata.update(contact_component=sha(component),source_version=self.contact.version,
                             mcp_mode='closed recording only')
        (self.work/'manifest.json').write_text(json.dumps(self.metadata,indent=2),encoding='utf8')

    def _configure_controller(self):
        super()._configure_controller()
        check(self.env)
        i=self.controller_args.index('--dll')+1
        demand(self.gate==self.component_path and self.controller_args[i]==str(self.gate) and
               self.controller_args.count('--dll')==1 and
               Contact.name_pattern.fullmatch(self.contact.name) and
               self.env['SFC_CONTACT_OBS']==self.contact.name and
               self.env['SFC_SCENE_OBS'][-32:]==self.contact.name[-32:],'Unbound diagnostic command')
        self.gate=self.component_path=bound(self.gate,self.proof)
        self.controller_args[i]=str(self.gate)

    def _instructions(self):
        if self.world:
            print('Private world sample. Native SFC remains visible. HUD glyph keys may identify labels. '
                  'Use a local skirmish. Leave the console open through normal cleanup.',flush=True)
            return
        if self.missions==1:
            print('Native SFC text observation. One short skirmish. Keep the console open through cleanup.',flush=True)
            return
        print('Native SFC observation only. Use two small skirmishes in this launch. '
              'Keep the terminal open until cleanup finishes.',flush=True)

    def _begin_observation(self):
        if self.effects:
            print('One short battle. Fire phasers and a heavy weapon. Let the enemy fire back. '
                  'If convenient, launch a drone or mine and let a ship break up. Exit normally.',flush=True)
            return
        if self.world:
            print('Use the FCA and KFF if available. Keep the grid and HUD on. Fire at close range, '
                  'open and close Fleet, pause briefly, resume and exit normally. One short battle.',flush=True)
            return
        if self.missions==1:
            print('Keep a ship in view, open and close Fleet, then pause and resume. '
                  'Exit normally after about 15 seconds of combat. No second mission needed.',flush=True)
            return
        print('First battle, orbit and hold maximum zoom for 3 seconds. Pull back, fire and take a hit. '
              'Toggle HUD and grid, open and close Fleet, pause and resume. '
              'Forfeit, start a second small skirmish, orbit, then exit normally. '
              'Aim for about 25 seconds in the first battle and 10 in the second.',flush=True)

    def _stop_extensions(self):
        try:
            super()._stop_extensions()
        finally:
            if self.contact:
                try:
                    check_exit(self,getattr(self,'pid',0))
                    demand(self.summary,'Missing same-process scene evidence')
                    self.source_report=self.contact.save(self.work,self.pid,self.summary)
                    demand(valid(self.survey.capture,self.observation,self.pid),'Incomplete translated work')
                    demand(all(self.source_report[k]==self.survey.capture[k] for k in ('pid','hz','thread')),
                           'Different graphics producer')
                except Exception as exc:
                    self.error=(self.error or '')+' Contact review incomplete. '+str(exc)
                finally:
                    self.contact.close()

    def _report(self):
        self.result.update(source_trace=self.source_report,contact_component=self.proof['contact'],
                           work_trace=self.survey.capture if self.survey else None,
                           mcp_mode='closed recording only',separation_qualified=False)
        super()._report()


if __name__=='__main__':
    ContactTrial(sys.argv[1:]).run()
