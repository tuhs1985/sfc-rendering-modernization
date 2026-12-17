# 3B.1 — Offline damage card validation

The opt-in reader in tools/ue_wrapper/damage_cards.py supports named stages and independent patch positions. It feeds the development preview only. Without a pack the original family selection, diagonal regions, black key and companions remain on the existing path. No setting, game file, generator launch or active layout changed.

## Example v1 pack

Use paths inside the pack directory. This example defines a 12 × 6 metre tear and a 2 × 2 metre mark. Image dimensions can differ between levels. The illumination and roughness images must each match their level's colour dimensions and pixel alignment. The reader can detect size errors but cannot detect misplaced painted details inside a matching image.

~~~json
{
  "version": 1,
  "alpha": "authored",
  "levels": [
    {"tier": "light", "color": "light.png"},
    {"tier": "medium", "color": "medium.png", "illumination": "medium-si.png"},
    {"tier": "heavy", "color": "heavy.png", "illumination": "heavy-si.png", "roughness": "heavy-r.png"}
  ],
  "stamps": [
    {"id": "tear", "width_m": 12, "rects": {
      "light": [0, 0, 128, 64], "medium": [64, 128, 192, 96], "heavy": [128, 0, 256, 128]
    }},
    {"id": "mark", "width_m": 2, "rect": [0, 128, 32, 32]}
  ]
}
~~~

Label all three levels or retain the original unnamed light, medium, heavy order. Use either one shared rect or three named rects per stable stamp ID. Rectangles use left, top, width and height in pixels. Keep the same aspect ratio and centre across stages. Pad with transparent space to align smaller variants. Resolution changes preserve physical width and height.

Authored mode requires an alpha channel. Black-key mode uses the existing feather thresholds on encoded RGB. Missing companions default to zero emission and full roughness in the preview. Samples are normalized source values for registration checks, without UE lighting or colour conversion. Crop and premultiply all channels before filtering. Each stamp has isolated reduced resolutions with area averaging and interpolated filter levels. Out-of-bounds samples are transparent.

## Evidence

- 175 damage tests passed including nine card tests. Run Windows project Python with `-m unittest discover -s tests -p "test_damage_*.py"`. Covered reordered stages, repair, off-centre companions, physical dimensions, malformed inputs, hidden colours, feathering and adjacent stamps.
- Additional filter checks on 1×17, 7×5, 127×257 and 1024×1024 arrays preserved the channel averages at the coarsest level within 0.000001.
- Rebuilt a temporary damage_resources manifest from SFC-Remix-Return-Test and called roster_census.initialize_art plus check_damage_exterior.artwork before and after the optional reader returned None. The surface-packing-proof-20261212 profile used 1% and 7% feather thresholds. All nine original family/stage pairs, masks and three footprint hulls matched exactly. The 256×256×63 array hash was fc2b4dc42c34140c4b844ab09c930adb4df0864c04ce10b85d89027143b53b8d. Original footprint digest was 3735357beab9527bb9307c05d280bda4774450ef1715268585c65ae6f9933f47. All 18 file hashes and the profile hash stayed unchanged.
- This is offline source parity. 3B.2 still needs actual painted-area fitting and UE atlas trials with real artwork, missing inputs, repair and shading. No live run or GPU qualification claimed.
