"""Hidden 8x correctness control with one nonwaiting geometry read per interval."""
import argparse

import stage_source_stream as stream
from stage_source_stream import once,lab,full

BUILD=stream.BUILD.parent/'async'


def sources():
    parts=stream.sources()
    addon=once(parts['watch.cpp'],'#include "exclusive_source_stream.h"\nstatic order_test::Stream orderLog;',
               '#include "exclusive_source_async.h"\nstatic order_test::Async orderLog;')
    addon=once(addon,'        ctx=c;ctx->GetDevice(&device);',
               '        ctx=c;ctx->GetDevice(&device);\n        orderLog.init(c,device.Get());')
    addon=once(addon,'        orderLog.begin();','        orderLog.begin(false,true);')
    addon=once(addon,'        orderLog.finish();\n        active=false;', '        active=false;')
    parts['watch.cpp']=once(addon,'        if(!stats.witnesses || stats.witnesses!=1)throw 1;',
                           '        if(!stats.witnesses || stats.witnesses!=1)throw 1;\n        orderLog.finish();')
    return parts


def check(folder):
    return stream.check(folder,BUILD,sources,deferred=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['prepare','run'])
    if p.parse_args().action=='prepare':
        full.prepare(BUILD,sources)
    else:
        lab.run(BUILD,sources,check)
