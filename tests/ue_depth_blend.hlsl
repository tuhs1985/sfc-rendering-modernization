// Offline insertion inside Blend, after Adaptive. interior(q) already passed.
#if SHAPE_WEIGHT == 1
    [branch] if (bend > .32) {
        int2 axis = abs(second.x) > abs(second.y) ? int2(1,0) : int2(0,1);
        uint id = shipAt(q);
        float units = pitch / (farDepth-d);
        // Only the closer tap needs recolouring. Test either direction
        // and reject ambiguous fits at narrow ridges.
        int fits = 0;
        float3 fitted = current.rgb;
        [unroll] for (int signIndex = -1; signIndex <= 1; signIndex += 2) {
            int2 stepAt = axis * signIndex;
            float a = deviceDepth(q-stepAt);
            float b = deviceDepth(q+stepAt);
            float c = deviceDepth(q+2*stepAt);
            if (!compatible(q-stepAt,-stepAt,id,a) ||
                !compatible(q+stepAt,stepAt,id,b) ||
                !compatible(q+2*stepAt,stepAt,id,c)) continue;
            float left = (a-deviceDepth(q-2*stepAt))*units;
            float right = (deviceDepth(q+3*stepAt)-c)*units;
            float nearLeft = (a-d)*units + left;
            float nearRight = (c-d)*units - right;
            if (abs(left-right)<.75 || abs(nearLeft)>.08 ||
                abs(nearRight-(b-d)*units)>.08) continue;
            float crossing = (nearRight-right-nearLeft)/(left-right);
            if (crossing < 0 || crossing > 1) continue;
            ++fits;
            fitted = lerp(current.rgb,image.Load(int3(q+stepAt,0)).rgb,max(0,.5-crossing));
        }
        [branch] if (fits==1) {
            // Require support across the crease too. A single fine strut
            // or an oblique silhouette can pass the axial test in isolation.
            int2 across=axis.yx;
            bool safe=true;
            [unroll] for(int side=-1;side<=1;side+=2) {
                int2 sidePos=q+across*side;
                float center=deviceDepth(sidePos);
                safe=safe && compatible(sidePos,side*across,id,center) &&
                    compatible(sidePos,axis,id,center) && compatible(sidePos,-axis,id,center);
            }
            if (safe) result=fitted;
        }
    }
#endif
