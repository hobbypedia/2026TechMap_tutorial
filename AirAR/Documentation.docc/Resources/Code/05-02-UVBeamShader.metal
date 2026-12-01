#include <metal_stdlib>
#include <RealityKit/RealityKit.h>

using namespace metal;

/// Creates warm sunlight beams and opacity variations from UV coordinates without images.
/// 이미지 없이 UV 좌표만으로 따뜻한 햇빛 빔과 투명도 변화를 만듭니다.
[[visible]]
void uvBeamSurface(realitykit::surface_parameters params) {
    float2 uv = params.geometry().uv0();
    float strength = saturate(params.uniforms().custom_parameter()[0]);
    float baseOpacity = saturate(params.uniforms().custom_parameter()[1]);

    // Widen the beam away from its source and soften its horizontal edges.
    // 광원에서 멀어질수록 빔을 넓히고 좌우 가장자리를 부드럽게 만듭니다.
    float distanceFromSource = 1.0 - uv.y;
    float halfWidth = mix(0.028, 0.50, distanceFromSource);
    float horizontalDistance = abs(uv.x - 0.5);
    float edgeSoftness = mix(0.014, 0.085, distanceFromSource);
    float beamMask = 1.0 - smoothstep(
        max(halfWidth - edgeSoftness, 0.0),
        halfWidth,
        horizontalDistance
    );

    float sourceFade = smoothstep(0.0, 0.045, distanceFromSource);
    float tailFade = 1.0 - smoothstep(0.54, 1.0, distanceFromSource);
    float shimmer = 0.92
        + 0.08 * sin(params.uniforms().time() * 1.35 + distanceFromSource * 8.0);
    float opacity = beamMask * sourceFade * tailFade * shimmer * baseOpacity;

    float centerRatio = 1.0 - saturate(horizontalDistance / max(halfWidth, 0.001));
    half3 warmEdge = half3(1.0, 0.70, 0.30);
    half3 whiteCore = half3(1.25, 1.18, 0.92);
    half3 sunlight = mix(warmEdge, whiteCore, half(smoothstep(0.0, 0.82, centerRatio)));
    params.surface().set_base_color(sunlight * half(mix(0.86, 1.18, strength)));
    params.surface().set_opacity(opacity);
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
