"""Measure visible alpha across equally weighted solid-angle directions, offline."""
import numpy as np
import qualify_wrap_mapping as q


from layout_sampling import visible_samples


def coverage(samples, uv, region, atlas):
    total = np.zeros(3)
    pixels = 0
    for ids, weights in samples:
        paint = region[ids]>=0
        tex = np.einsum('ij,ijk->ik',weights[paint],uv[ids[paint]])
        total += q.sample(atlas[...,3:24:8],tex,region[ids[paint]]).sum(0)
        pixels += len(ids)
    return total/pixels
