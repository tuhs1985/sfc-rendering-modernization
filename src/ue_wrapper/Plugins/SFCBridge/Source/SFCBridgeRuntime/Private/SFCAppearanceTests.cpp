#include "SFCAppearance.h"
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFCAppearanceValidation,"SFC.Appearance.ProfileValidation",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FSFCAppearanceValidation::RunTest(const FString& Parameters){
    const FString Json=TEXT("{\"schema_version\": 1, \"values\": {\"shading\": \"Lit\", \"light0_enabled\": true, \"light0_type\": \"Directional\", \"light0_intensity\": 3.0, \"light0_azimuth\": -45, \"light0_elevation\": 35, \"light0_x\": 0, \"light0_y\": 0, \"light0_z\": 50, \"light0_r\": 1, \"light0_g\": 1, \"light0_b\": 1, \"light0_source_angle\": 0.53, \"light0_source_radius\": 2, \"light0_attenuation\": 500, \"light0_inner_cone\": 20, \"light0_outer_cone\": 40, \"light0_width\": 10, \"light0_height\": 10, \"light0_shadows\": true, \"light0_specular\": 1, \"light0_diffuse\": 1, \"light1_enabled\": true, \"light1_type\": \"Directional\", \"light1_intensity\": 0.8, \"light1_azimuth\": 135, \"light1_elevation\": 15, \"light1_x\": 0, \"light1_y\": 0, \"light1_z\": 50, \"light1_r\": 1, \"light1_g\": 1, \"light1_b\": 1, \"light1_source_angle\": 0.53, \"light1_source_radius\": 2, \"light1_attenuation\": 500, \"light1_inner_cone\": 20, \"light1_outer_cone\": 40, \"light1_width\": 10, \"light1_height\": 10, \"light1_shadows\": false, \"light1_specular\": 1, \"light1_diffuse\": 1, \"roughness\": 0.6, \"specular\": 0.5, \"metallic\": 0, \"tint_r\": 1, \"tint_g\": 1, \"tint_b\": 1, \"base_multiplier\": 1, \"exposure\": 0, \"saturation\": 1, \"contrast\": 1, \"gamma\": 1, \"gain\": 1, \"offset\": 0, \"filter\": \"Bilinear\"}}");
    const auto P=SFCParseAppearance(Json);
    TestTrue(TEXT("Default profile valid and actually lit"),P.Valid&&P.Lit());
    TestTrue(TEXT("Legacy profile gets disabled Sky Light in memory"),P.Valid&&!P.Bool(TEXT("sky_enabled"))&&P.Number(TEXT("sky_intensity"))==1);
    TestTrue(TEXT("Legacy profile gets identity original-map emission in memory"),P.Valid&&P.Bool(TEXT("emissive_enabled"))&&P.Number(TEXT("emissive_strength"))==1&&!P.Bool(TEXT("emissive_diffuse_modulation")));
    if(P.Valid){TestEqual(TEXT("Scalar value"),P.Number(TEXT("roughness")),.6);TestTrue(TEXT("First light enabled"),P.Bool(TEXT("light0_enabled")));}
    if(P.Valid){
        TestEqual(TEXT("Legacy damage feather default"),P.Number(TEXT("damage_feather_percent")),5.0);
        TestEqual(TEXT("Legacy damage projection remains SFC-derived"),P.Choice(TEXT("damage_projection_mode")),FString(TEXT("SFC-derived")));
        TestEqual(TEXT("Legacy damage duration default"),P.Number(TEXT("damage_transition_seconds")),.15);
        TestEqual(TEXT("Legacy damage emission default"),P.Number(TEXT("damage_emissive_strength")),1.0);
    }
    TestFalse(TEXT("Legacy profile retains raster shadows"),P.RayTracedShadows());
    auto RT=P;RT.Values=MakeShared<FJsonObject>(*P.Values);RT.Values->SetBoolField(TEXT("light0_raytraced_shadows"),true);
    TestTrue(TEXT("Active shadowed RT light enables capture"),RT.RayTracedShadows());
    RT.Values->SetBoolField(TEXT("light0_shadows"),false);TestFalse(TEXT("No shadows disables RT capture"),RT.RayTracedShadows());
    RT.Values->SetBoolField(TEXT("light0_shadows"),true);RT.Values->SetBoolField(TEXT("light0_enabled"),false);
    TestFalse(TEXT("Disabled light disables RT capture"),RT.RayTracedShadows());
    TestFalse(TEXT("Missing fields rejected"),SFCParseAppearance(TEXT("{}" )).Valid);
    TestFalse(TEXT("Out of range rejected"),SFCParseAppearance(Json.Replace(TEXT("\"roughness\": 0.6"),TEXT("\"roughness\": 2.0"))).Valid);
    const auto Ref=SFCParseAppearance(Json.Replace(TEXT("\"shading\": \"Lit\""),TEXT("\"shading\": \"Reference\"")));
    TestTrue(TEXT("Reference valid but not lit"),Ref.Valid&&!Ref.Lit());
    TestTrue(TEXT("Elevation90 means rays down SFC-Z, UE+X"),SFCAppearanceDirection(0,90).Equals(FVector(1,0,0),1e-6));
    TestTrue(TEXT("Azimuth0 source on SFC+X"),SFCAppearanceDirection(0,0).Equals(FVector(0,-1,0),1e-6));
    TestTrue(TEXT("Azimuth90 source on SFC+Y"),SFCAppearanceDirection(90,0).Equals(FVector(0,0,-1),1e-6));
    return true;
}
#endif
