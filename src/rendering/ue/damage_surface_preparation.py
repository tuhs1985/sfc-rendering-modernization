"""Launch-time surface detail preparation, shared by neutral geometry identity."""
from collections import defaultdict
import hashlib
import json

from damage_projection import mesh
from damage_projection_alignment import qualify_piece_alignment


class SurfacePreparation:
    def __init__(self,appearance):
        self.profile=appearance
        values=appearance['values']
        self.options=dict(tile=values['damage_projection_tile'],
                          rotation=tuple(values['damage_projection_rotation_'+s] for s in 'xyz'),
                          offset=tuple(values['damage_projection_offset_'+s] for s in 'xyz'),
                          variation=values['damage_projection_variation'],
                          density=values.get('damage_surface_density',1),
                          scar_scale=values.get('damage_surface_scar_scale',1))
        self._manifest=None
        self._footprint=None
        self._footprint_attempted=False
        self.footprint_error=None
        self._feather=(values['damage_feather_start_percent']/100,
                       values['damage_feather_percent']/100)
        self.curved_enabled=False
        self.curved_error=None
        self.layouts={}
        self.pieces={}
        self.pending_alignment={}
        self.last_faces=(None,None)

    def set_manifest(self,path):
        """Assign names only before polling; the optional worker reads later."""
        if self.layouts or self._footprint_attempted:
            raise ValueError('surface damage manifest is fixed after preparation starts')
        self._manifest=path

    def _layout(self,asset):
        adjusted=self.options['density']!=1 or self.options['scar_scale']!=1
        if adjusted and self._manifest is not None and not self._footprint_attempted:
            self._footprint_attempted=True
            try:
                from damage_footprint import load
                self._footprint=load(self._manifest,*self._feather)
            except Exception as error:
                # Optional damage failure must keep the already admitted base.
                self.footprint_error=str(error)
        if adjusted and self.footprint_error is not None:
            return None

        key=getattr(asset,'geometry_content',None) or asset.content
        if key not in self.layouts:
            from damage_surface import build
            model=mesh(asset)
            layout=None
            if self.curved_enabled and self._footprint is not None:
                try:
                    from curved_layout import read
                    layout=read(model,self.options,self._footprint)
                except Exception as error:
                    # Never lose ordinary stamps to an optional cache failure.
                    self.curved_error=str(error)
            if layout is None:
                layout=build(model,**self.options,footprint=self._footprint)
            self.layouts[key]=layout
        return self.layouts[key]

    def prepare(self,reader,revision,frame,atlas=None):
        if not frame['qualified']:return None
        content=reader.revisions[revision][0]
        asset=reader.assets[content]
        fragment=reader.origins[revision].get('fragment')
        if not fragment:
            layout=atlas or self._layout(asset)
            if layout is None:return None
            uv,regions,stats=layout.uv,layout.regions,layout.stats
        else:
            parent=reader.assets[reader.revisions[frame['parent_revision']][0]]
            key=(getattr(parent,'geometry_content',None) or parent.content,
                 getattr(asset,'geometry_content',None) or content,atlas.payload['lookup'] if atlas else None)
            if key not in self.pieces:
                proof=self.pending_alignment.pop(key[:2],None)
                if proof is None:
                    proof=qualify_piece_alignment(mesh(parent),mesh(asset))
                if not proof.qualified:return None
                layout=atlas or self._layout(parent)
                if layout is None:return None
                # Match oriented triangles through the qualified vertex map.
                cached,faces=self.last_faces
                if cached!=key[0]:
                    first={}
                    for i,p in enumerate(parent.positions):first.setdefault(tuple(p),i)
                    faces=defaultdict(list)
                    for face,tri in enumerate(mesh(parent).triangles):
                        ids=tuple(first[tuple(parent.positions[v])] for v in tri)
                        for shift in range(3):
                            order=tuple((j+shift)%3 for j in range(3))
                            faces[tuple(ids[j] for j in order)].append((face,order))
                    self.last_faces=(key[0],faces)
                uv=[];regions=[]
                for tri in mesh(asset).triangles:
                    ids=tuple(proof.vertex_maps[0][v] for v in tri)
                    matches=faces.get(ids,())
                    if len(matches)!=1:return None
                    face,order=matches[0]
                    uv.extend(layout.uv[face*3+j] for j in order)
                    regions.extend(layout.regions[face*3+j] for j in order)
                self.pieces[key]=(tuple(uv),tuple(regions),layout.stats)
            uv,regions,stats=self.pieces[key]
        if stats.get('accepted')==0:return None
        body=dict(schema='sfc.ue.surface-damage.v1',uv=uv,regions=regions,stats=stats,
                  source_geometry=getattr(asset,'geometry_content',None) or content)
        if atlas:body.update(atlas.payload)
        body['geometry_key']=hashlib.sha256(json.dumps(body,separators=(',',':'),sort_keys=True).encode()).hexdigest()
        return body
