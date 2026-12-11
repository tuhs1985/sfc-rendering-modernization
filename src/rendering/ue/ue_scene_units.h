#pragma once
// UE adapter convention, not an asserted physical unit in the SFC source ABI.
// Sponsor's complete FCA is the Enterprise-A reference. Never scale per model.
namespace sfc_ue_units {
inline constexpr double ReferenceLengthSource=15.897722721099854;
inline constexpr double ReferenceLengthCm=30500.0;
inline constexpr double CentimetersPerSource=ReferenceLengthCm/ReferenceLengthSource;
inline constexpr double Length(double source){return source*CentimetersPerSource;}
inline constexpr double SourceLength(double centimeters){return centimeters/CentimetersPerSource;}
// Preserve existing calibration values for local inverse-square lights while
// converting their distance/area units. Directional lux and Sky are unchanged.
inline constexpr double LocalLightFlux(double source){return source*CentimetersPerSource*CentimetersPerSource;}
// Native output retains the source projection. Raw private UE depth is in cm.
inline constexpr double DepthNumerator(double sourceP23){return Length(sourceP23);}
}
