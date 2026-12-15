# RTX Remix archive

[Back to the project](../README.md) · [Alpha release notes](releases/v0.1.0-alpha.1.md)

Remix integration work established much of the capture and native-return foundation reused by UE. **Further Remix development is retired.** Its source, documentation, demonstrations and existing release are retained for reference.

**v0.1.0-alpha.1 remains available as a GitHub prerelease ZIP.** It includes supported ship replacement, weapon lights, reversible damage textures and supported break models. ExtraFrame synchronization is standard and normal play is untimed.

1. Make a separate copy of your supported SFC installation. The game is not included.
2. Download `SFCRemix-v0.1.0-alpha.1.zip` from the [release assets](https://github.com/tuhs1985/sfc-rendering-modernization/releases/tag/v0.1.0-alpha.1). GitHub's automatic source archives are not the playable package.
3. Extract beside `StarFleetOP.exe`, then double-click **SFCRemix-Launch.cmd**.
4. Approve elevation when requested and review any proposed reversible graphics-file setup in that copy. Exit SFC normally and let cleanup finish.

The package bundles its application runtimes. Testers do not need to install Python, Toolkit, Unreal Engine or build tools. It adds a launcher and `SFCRemix/` directory; no driver installation or system-wide graphics-setting changes are performed.

| Requirement | Released alpha baseline |
| --- | --- |
| Game | Supported Community Edition 2.5.6.4 executable; other revisions are unsupported |
| OS | 64-bit Windows; Windows 11 is the successfully tested OS |
| GPU / driver | Compatible NVIDIA RTX hardware and **driver 616.92 or newer**, required by the pinned Remix 1.6.1 runtime |
| Graphics path | Qualified hardware D3D11 / 8x multisampling profile, with SFC and Remix on the same GPU; setup checks the game copy |
| Tested machine | RTX 4070 Ti 12 GB, i7-13700KF, 32 GB RAM, driver 621.01 |

**Successful gameplay testing is limited to the author's machine.** The listed machine is the tested configuration, not a requirement for that exact CPU or GPU. Other-PC compatibility and universal model coverage are not established.

Normal alpha play defaults to diagnostic recording off. Optional troubleshooting, settings, working-cache storage, restoration and known limitations are explained in the [release notes](releases/v0.1.0-alpha.1.md). Allow working/cache space in addition to the roughly 1 GB extracted package. Native sizes up to 1920x1080 have qualified coverage; native 1440p/4K and supersampling are not qualified by this release.

## Videos — earlier RTX Remix tests

[![SFC Rendering Modernization — Live RTX Remix Rendering Test](https://img.youtube.com/vi/NCYvT6ypXLY/hqdefault.jpg)](https://youtu.be/NCYvT6ypXLY)

Click the preview to watch on YouTube. The test shows the original FCA alongside its live Remix-rendered copy, with a 360-degree camera pan to demonstrate the lighting response. This is the additive integration proof, not original-ship replacement.

[![SFC Rendering Modernization — Video 2](https://img.youtube.com/vi/O-hdw14ai0E/hqdefault.jpg)](https://youtu.be/O-hdw14ai0E)

**Video 2:** the next SFC rendering modernization demonstration.

[![SFC Rendering Modernization — RTX Remix Weapon Light Test](https://img.youtube.com/vi/0iGcIH7QHTo/hqdefault.jpg)](https://www.youtube.com/watch?v=0iGcIH7QHTo)

**Weapon light test:** SFC's live weapon-light state drives lights in RTX Remix,
illuminating the replacement ships inside the game. This demonstrates functional
weapon lighting; brightness and source size remain adjustable for further tuning.

These videos document the Remix path and its development history; they are not demonstrations of the current UE build.

## Development references

For historical Remix development reference, see the [native insertion launcher](../tools/native_insertion/start_native_multiship_session.ps1) and [Remix configuration reference](../tools/remix_runtime/config/README.md). Historical additive/offset and late-composition launchers remain diagnostic comparisons, not the current replacement baseline.
