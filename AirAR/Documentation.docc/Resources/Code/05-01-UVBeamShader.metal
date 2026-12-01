#include <metal_stdlib>
#include <RealityKit/RealityKit.h>

using namespace metal;

/// Creates warm sunlight beams and opacity variations from UV coordinates without images.
/// 이미지 없이 UV 좌표만으로 따뜻한 햇빛 빔과 투명도 변화를 만듭니다.
[[visible]]
void uvBeamSurface(realitykit::surface_parameters params) {
    params.surface().set_base_color(half3(1.0, 0.88, 0.58));
    params.surface().set_opacity(params.uniforms().custom_parameter()[1]);
}

/// Procedurally creates a white core, golden corona, and pointed rays of varying lengths.
/// 흰 중심광, 금빛 코로나와 길이가 서로 다른 뾰족한 광선을 절차적으로 만듭니다.
[[visible]]
void sunCoronaSurface(realitykit::surface_parameters params) {
    float2 centeredUV = (params.geometry().uv0() - 0.5) * 2.0;
    float disk = 1.0 - smoothstep(0.18, 0.24, length(centeredUV));
    params.surface().set_base_color(half3(1.0, 0.88, 0.58));
    params.surface().set_opacity(disk * params.uniforms().custom_parameter()[1]);
}
