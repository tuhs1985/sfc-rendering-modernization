"""SFC gameplay development MCP. Default invocation is offline observation only."""
from pathlib import Path
import sys

if __name__ == '__main__':
    # Support the isolated (-I) interpreter without importing from the caller's directory.
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from gameplay_mcp import catalog
from gameplay_mcp.transport import failure, response, serve, tool

SESSION = {'type':'string','maxLength':64,'pattern':'[A-Za-z0-9_-]{1,64}'}
FRAME = {'type':'integer','minimum':0,'maximum':4294967295}
SOURCE = {'type':'string','enum':list(catalog.APPROVED)}
READ = {'session':SESSION}
OFFER = dict(READ,frame=FRAME)
TOOLS = [
    tool('list_sources','List reviewed recording IDs. Opening checks the complete recording.'),
    tool('get_session','Show the current source, clock, supported observations and limits.'),
    tool('open_recording','Read one approved recording and replace the current offline selection.',
         {'source':SOURCE},['source']),
    tool('get_trial_report','Retrieve measured missions, timing and limitations.',READ,['session']),
    tool('get_performance','Read timing totals or an exact numbered ship offer and labelled samples.',
         OFFER,['session']),
    tool('get_camera','Read the camera for one exact numbered ship frame.',OFFER,['session','frame']),
    tool('get_visible_ships','Read submitted ship instances and fragments. Visibility is not inferred.',
         dict(OFFER,offset={'type':'integer','minimum':0,'maximum':65535}),['session','frame']),
    tool('get_graphics_work','Read attempted native operations by exact ship frame OR display interval. '
         'Pages of 32. No measured UI labels, GPU execution or input.',
         dict(OFFER,interval={'type':'integer','minimum':1,'maximum':32768},
              offset={'type':'integer','minimum':0,'maximum':8388607}),['session']),
    tool('get_game_frame','Check an image number. Only packaged-first has isolated test patches.',
         dict(READ,image={'type':'integer','minimum':1,'maximum':32768}),['session','image']),
]


class ReplayApp:
    def __init__(self):
        self.recording = None

    def tools(self):
        return TOOLS

    def call(self, name, args):
        if name == 'list_sources':
            return response(dict(sources=[dict(id=key,arm=r.arm,retained=catalog.present(r))
                                          for key,r in catalog.APPROVED.items()],
                                 mode='recorded',control=False,live=False))
        if name == 'open_recording':
            # A rejected open must never leave an old selection usable as the requested run.
            self.recording = None
            if args['source']=='packaged-first':
                from gameplay_mcp.packaged import Packaged
                self.recording = Packaged()
            else:
                from gameplay_mcp.recording import Recording
                self.recording = Recording(args['source'])
        if name in ('open_recording','get_session'):
            if not self.recording:
                return response(dict(session=None,mode='recorded',control=False,live=False))
            return response(self.recording.info())
        if not self.recording or args['session'] != self.recording.session:
            return failure('Open the recording and use its current session ID.')
        if self.recording.run.arm=='fixture-c':
            return self.recording.answer(name,args)
        return response(self.recording.query(name,args))

    def cancel(self):
        pass

    def close(self):
        self.recording = None


def main():
    if len(sys.argv)!=1:
        return 2
    serve(ReplayApp(),sys.stdin.buffer,sys.stdout.buffer)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
