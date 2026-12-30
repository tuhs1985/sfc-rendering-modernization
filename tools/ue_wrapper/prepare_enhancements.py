"""One explicit build for the launcher and headless use. Never starts SFC or UE."""
import argparse
from pathlib import Path
import shutil
import struct
import sys
import time
from uuid import uuid4

import damage_selection as damage
from damage_selection import prep
import appearance_profile
import enhancement_store as store
import prepared_break
import prepared_damage
import prepared_geometry
import prepared_materials

WRAPPER = prep.ROOT/'artifacts/ue-foundation'


def _observations(wrapper,custom):
    """Read small descriptors and file lengths only. Match by source before reuse."""
    library=store.Library(wrapper)
    snapshot=library.open()
    if not snapshot or not snapshot.damage:
        return {}
    doc=snapshot.damage
    folder=library.marker.parent
    totals={}
    def size(name):
        return store.local(folder,name).stat().st_size
    # Material writes are content-addressed. Count shared objects once per folder.
    objects={}
    for item in snapshot.entries.values():
        r=item['recipe']
        if r['kind']=='damage':
            continue
        key=r['name'].rsplit('/',1)[0]
        n=item['size']
        if r['kind']=='roughness' and not item['info'].get('storage'):
            n//=4
        objects.setdefault(key,{})[item['sha']]=n
    cards={}
    for name in snapshot.attachments:
        if custom and name.startswith('binding-'):
            ref=store.read(store.local(folder,name),64).decode('ascii')
            binding=damage.lib.read(folder,ref,16*damage.lib.PAGE)
            cards[binding['key']]=size(binding['atlas']+'.atlas')
    pack=None
    if cards:
        pack=damage.lookup.card_index(folder,doc['pack'],doc['planes'],doc['relief'],doc['placement'])
    for row in damage.lib.entries(folder,doc['index']):
        path=row['path']
        key=path.rsplit('/',1)[0]
        if custom and not row['family'] and not pack:
            continue
        n=size(row['layout']+'.json')+size(row['atlas']+'.atlas')
        if custom and not row['family']:
            n+=cards.get(damage.binding_key(row,pack),0)
        entry=totals.setdefault((path,row['source']),(sum(objects.get(key,{}).values()),{}))
        costs=entry[1]
        variant=row['variant']
        costs[variant]=costs.get(variant,0)+n
    return totals


def estimate(game, families, variants, custom, wrapper):
    """Forecast full output, never treat the forecast as a write reservation."""
    try:
        history=_observations(wrapper,custom)
    except store.INVALID:
        history={}
    mib=1024**2
    size=0
    measured=0
    folders=set()
    ships=0
    for name,family in families.items():
        path=store.local(game,name)
        if not path.is_file():
            continue
        ships+=not family
        count=1 if family else variants
        data=history.get((name,store.digest(prep.source(game,name)))) if history else None
        if data:
            measured+=1
            base,costs=data
            mean=sum(costs.values())//len(costs)
            size+=sum(costs.get(i,mean) for i in range(count))
        else:
            # Rounded observed original and custom layout sizes from FCA and LPFT.
            # New hulls vary. The actual writer checks space at every publication.
            size+=count*(5+(16 if custom and not family else 0))*mib
            base=sum(store.local(path.parent,f.name).stat().st_size*
                     (4 if f.suffix.lower()=='.mod' else 5)
                     for f in path.parent.iterdir()
                     if f.suffix.lower() in ('.bmp','.dds','.tga','.jpg','.png','.jpeg','.mod'))
        if path.parent not in folders:
            folders.add(path.parent)
            size+=base
        brk=store.local(game,name[:-4]+'_brk.mod')
        if brk.is_file():
            size+=brk.stat().st_size*4
    # Nine original 256-square BGRA triples and one shared GPU card sheet set.
    size+=27*256*256*4+(36*mib+damage.lib.PAGE if custom and ships else 0)
    return dict(estimate_bytes=size,free_bytes=shutil.disk_usage(wrapper).free,
                measured_models=measured,models=len(families))


def _attach_damage(build, game, doc, check):
    """Retain the verified v2 objects rather than duplicating large atlases."""
    folder = build.library.marker.parent
    def attach(name, expected=None):
        path = store.local(folder, name)
        if path.name not in build.attachments:
            build.attach(path)
        if expected and build.attachments[path.name] != expected:
            raise ValueError('Changed damage asset')
    def pages(key):
        attach(key+'.json',key)
        page=damage.lib.read(folder,key,damage.lib.PAGE)
        for child in page.get('children',()):
            pages(child['sha'])
    if doc['index']['root']:
        pages(doc['index']['root'])
    pack = None
    if doc.get('pack'):
        for field,ext in (('pack','.pack'),('planes','.planes')):
            key=store.checked(doc[field])
            attach(key+ext,key)
        if doc.get('card_index')==1:
            pack=damage.lookup.card_index(folder,doc['pack'],doc['planes'],doc['relief'],doc['placement'])
        else:
            pack=damage.cards.restore(folder,doc['pack'])
        pack.relief=doc.get('relief',False)
        pack.placement=doc.get('placement')
    count=0
    for row in damage.lib.entries(folder,doc['index']):
        check()
        attach(row['layout']+'.json',row['layout'])
        attach(row['atlas']+'.atlas',row['atlas'])
        if not row['variant'] and not row['family']:
            name=row['path'][:-4]+'_brk.mod'
            r=store.recipe('materials',name,'0'*64)
            brk=build.entries.get(store.address(r))
            if brk:
                src=brk['recipe']['source']
                path=prepared_break.cache_path(folder,row['source'],row['lod'],src)
                if path.is_file():
                    attach(path.name)
                    cache=store.document(store.read(path,32*1024**2)[64:])
                    if cache.get('preload'):
                        key=store.checked(cache['preload'])
                        attach(key+'.brkmesh',key)
        if pack and not row['family']:
            key=damage.binding_key(row,pack)
            link=folder/('binding-'+key)
            if link.is_file():
                attach(link.name)
                token=store.checked(store.read(link,64).decode('ascii'))
                attach(token+'.json',token)
                atlas=store.checked(damage.lib.read(folder,token,16*damage.lib.PAGE)['atlas'])
                attach(atlas+'.atlas',atlas)
                count+=1
    if count!=doc['custom']:
        raise ValueError('Incomplete custom atlas selection')


def _collect(build, materials, name, check, warn):
    """Follow material associations, including images used in two different roles."""
    game=materials.game
    before=set(build.entries)
    built,reused=build.built,build.reused
    try:
        levels,hit=prepared_geometry.prepare(build,game,name)
    except (FileNotFoundError,ValueError,IndexError,KeyError,struct.error) as error:
        for key in set(build.entries)-before:
            del build.entries[key]
        build.built,build.reused=built,reused
        warn(f'{name}: {error}')
        return None
    table=build.entries[store.address(store.recipe('materials',name,'0'*64))]
    materials.observed[store.local(game,name)]=table['recipe']['source']
    refs={}
    for level in levels:
        for row in level['materials']:
            if not row['faces']:
                continue
            for role in ('diffuse','illumination'):
                link=row[role]
                if link and link['path']:
                    path=name.rsplit('/',1)[0]+'/'+link['path']
                    refs[path]=refs.get(path,False) or role=='diffuse'
                elif link or role=='diffuse':
                    warn(f'{name}: missing or ambiguous {role}')
    for path,primary in refs.items():
        check()
        try:
            materials.add(path,primary)
        except (FileNotFoundError,ValueError) as error:
            warn(f'{path}: {error}')
    return 'reused' if hit else 'built'


def prepare(args, library, stop, emit=prep.emit):
    start=time.monotonic()
    args.game=Path(args.game).absolute()
    args.wrapper=library.wrapper
    settings=appearance_profile.load(args.profile)
    profile_bytes=store.read(args.profile,appearance_profile.LIMIT)
    families=damage.roster(args.game,args.scope)
    plan=estimate(args.game,families,args.variants,bool(args.pack),library.wrapper)
    emit(state='estimate',**plan)
    stats=dict(completed=0,total=len(families),warnings=0,fallback=0,layouts_built=0,
               layouts_reused=0,art_built=0,art_reused=0)
    phase=dict(phase='Models',phase_completed=0,phase_remaining=len(families))
    if not families:
        raise ValueError('No eligible ships in this game copy')

    with library.build(args.mod) as build:
        def progress():
            return dict(**stats,**phase,built=build.built,reused=build.reused,remaining=len(families)-stats['completed'])
        def update(label,done,total):
            phase.update(phase=label,phase_completed=done,phase_remaining=total-done)
        def layout_progress(**item):
            state=item['state']
            if state in ('model','complete'):
                update('Layouts',item['completed'],len(families))
            if state in ('artwork','cards') or (state=='unsupported' and 'total' in item):
                update('Artwork',item['completed'],item['total'])
            if state in ('built','reuse'):
                stats['layouts_built' if state=='built' else 'layouts_reused']+=1
            if state=='cards':
                stats['art_reused' if item['result']=='reused' else 'art_built']+=1
            if state=='breakup-fallback':
                stats['warnings']+=1
            emit(**item,**phase)
        def warn(reason):
            stats['warnings']+=1
            emit(state='warning',reason=str(reason)[:350])
        def check():
            damage.check_stop(stop)
        try:
            check()
            prep.reserve(library.root,args.reserve)
            materials=prepared_materials.MaterialBuilder(build,args.game,settings,warn)
            for path,family in families.items():
                check()
                prep.reserve(library.root,args.reserve)
                before=build.built,build.reused
                result=_collect(build,materials,path,check,warn)
                breakup='absent'
                if result is None:
                    stats['fallback']+=1
                    emit(state='unsupported',path=path,reason='No prepared geometry. Using the normal fallback.')
                else:
                    child=path[:-4]+'_brk.mod'
                    if store.local(args.game,child).is_file():
                        breakup=_collect(build,materials,child,check,warn) or 'fallback'
                stats['completed']+=1
                update('Models',stats['completed'],len(families))
                emit(state='model-ready',path=path,model=result or 'fallback',breakup=breakup,
                     model_built=build.built-before[0],model_reused=build.reused-before[1],**progress())
            if stats['fallback']==len(families):
                raise ValueError('No usable models. Previous selection retained.')
            check()
            update('Layouts',0,len(families))
            emit(state='damage',**progress())
            prepared_damage.prepare(build,args.game,settings['values'],materials.observed,check)
            args.compact_cards=True
            doc=damage.activate(args,library.marker.parent,stop,publish=False,families=families,progress=layout_progress,full_materials=True)
            check()
            update('Verification',0,1)
            _attach_damage(build,args.game,doc,check)
            materials.verify()
            if store.read(args.profile,appearance_profile.LIMIT)!=profile_bytes:
                raise ValueError('Profile changed during preparation')
            total=sum({row['sha']:row['size'] for row in build.entries.values()}.values())
            total+=sum((library.marker.parent/n).stat().st_size for n in build.attachments)
            emit(state='verifying',bytes=total,**progress())
            key=build.publish(cancelled=stop.exists,damage=doc)
            update('Verification',1,1)
            return dict(generation=key,bytes=total,seconds=round(time.monotonic()-start,3),
                        **progress(),**doc)
        except InterruptedError:
            emit(state='cancelled',reason='Cancelled. Previous selection retained.',**progress())
            raise


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['estimate','prepare','rollback','disable','status'])
    p.add_argument('--game',type=Path,default=damage.GAME)
    p.add_argument('--wrapper',type=Path,default=WRAPPER)
    p.add_argument('--profile',type=Path)
    p.add_argument('--mod',action='append',default=[],help='Mod folder ID, lowest priority first')
    p.add_argument('--scope',choices=['pair','roster'],default='pair')
    p.add_argument('--variants',type=int,choices=range(1,5),default=1)
    p.add_argument('--pack',type=Path)
    p.set_defaults(label='library',reserve=0,variant=0)
    args=p.parse_args()
    lib=store.Library(args.wrapper)
    if args.action=='estimate':
        families=damage.roster(args.game,args.scope)
        prep.emit(state='estimate',**estimate(args.game,families,args.variants,bool(args.pack),lib.wrapper))
    elif args.action=='status':
        snapshot=lib.open()
        prep.emit(state='status',generation=snapshot.key if snapshot else None,
                  mods=snapshot.mods if snapshot else [],resources=len(snapshot.entries) if snapshot else 0)
    elif args.action=='rollback':
        key=lib.rollback()
        prep.emit(state='restored',generation=key)
    elif args.action=='disable':
        with lib.build():
            damage.disable(lib.marker.parent)
        prep.emit(state='disabled')
    else:
        if not args.profile:
            p.error('Use a saved appearance profile')
        stop=lib.marker.parent/('cancel-'+uuid4().hex)
        store.local(lib.wrapper,'data/curved-layouts/v2-library').mkdir(parents=True,exist_ok=True)
        prep.emit(state='start',cancel=str(stop))
        try:
            prep.emit(state='selected',**prepare(args,lib,stop))
        finally:
            stop.unlink(missing_ok=True)


if __name__=='__main__':
    try:
        main()
    except InterruptedError:
        sys.exit(2)
    except Exception as error:
        prep.emit(state='failed',reason=str(error)[-450:])
        sys.exit(1)
