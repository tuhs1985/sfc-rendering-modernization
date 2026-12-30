# Development artifact retirement — December 29

The engine checkout fell from 96.57 to 52.99 GiB. Artifacts went from 91,067,104,734 to 44,281,954,892 logical bytes (84.81 to 41.24 GiB). Net logical reduction 43.57 GiB. C: free space rose from approximately 173.54 to 212.95 GiB during the operation. Volume free space also reflects filesystem allocation and other writes.

## Archived graphics experiments

Local archive location is `D:\Project\SFC Modernization\SFC-Modernize Engine\Archive\ArtifactRetirement-20261229`. Each ZIP has an adjacent .sha256.json mapping artifact-relative paths to original SHA-256 values. Each member and source was checked before removal, including the nested heat52 rollback and its 28 files. 9,487 archived files used 46,682,357,651 logical bytes. ZIPs use 11,534,843,068 bytes. To revisit a retired analysis, restore only needed members under artifacts at the indicated paths after checking space. Verify extracted SHA-256 values and never overwrite existing files. Some historical experiments require restoring binaries or inputs before rerunning. No runtime path depends on D:.

| ZIP | Files | Original bytes | ZIP bytes |
| --- | ---: | ---: | ---: |
| f3.zip | 283 | 2,420,407,356 | 706,173,381 |
| OlderTrials/ue-foundation.zip | 199 | 1,000,662,806 | 355,241,755 |
| rim29.zip | 627 | 11,801,331,672 | 1,555,178,995 |
| sr30.zip | 2866 | 9,183,167,002 | 2,826,208,978 |
| ue-aa-staging.zip | 1442 | 2,281,884,092 | 505,431,136 |
| ue-compare-aa.zip | 326 | 1,222,296,852 | 448,635,025 |
| ue-foundation.zip | 56 | 1,383,294,607 | 820,972,748 |
| ue-interior-build.zip | 1935 | 1,546,059,268 | 294,016,127 |
| ue-taa-audit.zip | 422 | 1,984,805,702 | 525,390,330 |
| ue32.zip | 53 | 4,420,981,328 | 1,105,971,705 |
| v3.zip | 1278 | 9,437,466,966 | 2,391,622,888 |

## Controls and validation

Development preflight uses a 50 GiB whole-tree ceiling alongside the unchanged 20 GB decimal evidence limit. The evidence subset used 18,250,890,474 bytes before the next test. Counts are logical, including hard-linked names. Links to other trees are excluded. These checks cover the participating producers, not arbitrary writes. No cleanup is performed in gameplay. See [offline experiment retention](../../tools/ue_wrapper/README.md#development-storage).

The original upscaler probe and repeat analysis of four compressed local captures both returned 79 calls, 16 matched frames, 5,561,660 exact owner/depth matches, identical RGB metrics and four cuts. Retirement saved 104,004,187 bytes. The pinned shared parser stayed unchanged. The old temporal trial was archived separately. Its full native replay was not rerun.

36 focused tests passed across storage, budgets, launcher, simulator, worker resources and pipeline modes. A byte-identical launcher copy passed 6,605 checks with a disposable root and 128 fields. The current installed Shipping executable matches the join03 receipt and ue44 manifest (bbdcad35 prefix, corrected in the BRK run note). Stage verification passed for 28 staged files, 37 rollback files and 96 protected files. All four native qualifications passed. Both untimed calibration and the timed 30-layout transfer52 preflight passed without launching gameplay. The KCL live test remains pending. No other project, portable test installation or saved appearance profile was changed.
