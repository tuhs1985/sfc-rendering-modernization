# Spec Delta

## Purpose

Evaluate optional translation providers against the [existing renderer deliverables](../../../../../docs/requirements/README.md) and the [paired visual references](../../../evaluate-ue-engine-pairing/design.md#visual-references-for-phase-51).

## ADDED Requirements

### Requirement: Isolated provider selection and recovery

The proof SHALL leave ordinary gameplay, calibrated profiles, the accepted installation and ongoing phase 5.1 evidence unchanged. It SHALL report the active backend and support verified recovery.

#### Scenario: Provider is missing or incompatible

- **WHEN** the requested provider lacks a required capability, uses an unknown contract version or fails its identity check
- **THEN** enhanced operation is refused with a reason and the normal control remains available

#### Scenario: Interrupted trial

- **WHEN** the test process exits after a fault
- **THEN** recovery restores the verified test configuration and checks the protected baseline and normal launcher before further trials

### Requirement: Portable and bounded delivery

The evaluation SHALL demonstrate a common frame and ownership contract across providers and preserve colour, depth and visibility across the real process boundary without changing the established deadlines or quality.

#### Scenario: Moving foreground at a viewport change

- **WHEN** the packaged consumer receives a moving occluder and thin edges across a resize
- **THEN** the image, depth, sample coverage and foreground align with independent references for the same camera and frame
- **AND** the test records resource readiness and delivery cost without a blocking pixel readback in the player path

#### Scenario: Late or retired input

- **WHEN** a contribution is late, stale, from a previous mission or device, incomplete or out of slots
- **THEN** the presenter uses the complete matching native image or records a miss if it is unavailable
- **AND** it never extends the 50 ms first-second or 33.33 ms steady budget, repeats an old frame as a success or grants new startup time on resize

### Requirement: Dual rendering with reliable ownership

The optional provider SHALL preserve the complete original frame and supply a separate scene omitting only fully attributed selected ship contributions. It SHALL preserve all required foreground ordering and destination-dependent operations.

#### Scenario: Two owners share geometry

- **WHEN** selected and retained owners share a model, texture or draw packet and the batch flushes inside a polygon list
- **THEN** the alternate matches an independent omission reference with the retained ship intact and the original colour and depth remain unchanged across alternate work

#### Scenario: Uncertain contribution

- **WHEN** a list return is missing, a draw fails, a texture version is lost or an operation cannot be reproduced
- **THEN** the alternate is rejected and no original game draw is suppressed

#### Scenario: Transparent effects and interface overlap a ship

- **WHEN** weapons, shields, grid, pause text or the fleet panel overlap an enhanced ship
- **THEN** the player sees each hull once with correct occlusion, transparency, readable UI and no retained cursor or menu artefacts

### Requirement: Comparative decision before adoption

The evaluation SHALL compare the candidate with unmodified DxWrapper and the existing route under matched workloads, report untested cases, and require a separate adoption decision.

#### Scenario: Better timing with reduced quality

- **WHEN** a candidate improves reported frame rate but loses detail, alters calibrated appearance, increases visible fallback or relies on stale output
- **THEN** that improvement cannot qualify the candidate
- **AND** the report separates measured performance, visual evidence, lifecycle failures and maintenance obligations
