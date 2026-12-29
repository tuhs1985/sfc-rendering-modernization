"""Worker-only UE material derivatives; original scene images remain untouched."""
import hashlib


class RoughnessPreparation:
    def __init__(self, appearance=None, *, enhancements=None):
        self.enhancements=enhancements
        self.values=dict((appearance or {}).get('values',{}))
        self.enabled=self.values.get('shading')=='Lit' and self.values.get('roughness_map_enabled',False)
        self.cache={}

    def derive(self,image):
        if not self.enabled:return None
        v=self.values
        key=(image.decoded_sha256,image.width,image.height)
        if self.enhancements and getattr(image,'filename',None):
            key=(*key,image.filename)
            if key not in self.cache:
                prepared=self.enhancements.roughness(image,v)
                if prepared:
                    self.cache[key]=prepared
        if key not in self.cache:
            from PIL import Image
            from roughness_maps import pixels
            source=Image.frombytes('RGBA',(image.width,image.height),image.bgra,'raw','BGRA')
            result=pixels(source,v['roughness'],v['roughness_map_strength'],v['roughness_map_black'],
                v['roughness_map_white'],v['roughness_map_invert'],v['roughness_map_gamma'])
            raw=result.tobytes('raw','BGRA');digest=hashlib.sha256(raw).hexdigest()
            descriptor=dict(file='roughness-'+digest+'.bgra',width=image.width,height=image.height,
                sha256=digest,original_sha256=image.original_sha256,
                classification='ARTISTIC_APPROXIMATION_NOT_NATIVE_MATERIAL')
            self.cache[key]=(descriptor,raw)
        descriptor,raw=self.cache[key]
        # Different source encodings can decode to identical texels. Share the
        # derivative bytes, but preserve each source's original association.
        if descriptor['original_sha256']!=image.original_sha256:
            return dict(descriptor,original_sha256=image.original_sha256),raw
        return self.cache[key]
