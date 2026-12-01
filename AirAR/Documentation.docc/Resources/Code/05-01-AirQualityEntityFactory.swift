import Metal
import RealityKit
import UIKit

/// Creates airborne dust and ultraviolet energy objects to visualize environmental readings.
/// 수치표 대신 공기 중 먼지와 자외선 에너지 오브젝트를 생성합니다.
final class AirQualityEntityFactory {
    private lazy var uvSurfaceShader: CustomMaterial.SurfaceShader? = {
        guard let device = MTLCreateSystemDefaultDevice(),
              let library = device.makeDefaultLibrary() else {
            return nil
        }
        return CustomMaterial.SurfaceShader(named: "uvBeamSurface", in: library)
    }()

    private lazy var sunCoronaSurfaceShader: CustomMaterial.SurfaceShader? = {
        guard let device = MTLCreateSystemDefaultDevice(),
              let library = device.makeDefaultLibrary() else {
            return nil
        }
        return CustomMaterial.SurfaceShader(named: "sunCoronaSurface", in: library)
    }()

    /// Creates the complete environmental visualization.
    /// 환경 데이터 전체 시각화를 만듭니다.
    func makeVisualization(from snapshot: AirQualitySnapshot) -> Entity {
        let root = Entity()
        root.name = "AirQualityRootEntity"
        rebuild(root: root, snapshot: snapshot)
        return root
    }

    /// Updates an existing root entity with new data.
    /// 기존 루트 엔티티를 새 데이터로 갱신합니다.
    func updateVisualization(root: Entity, with snapshot: AirQualitySnapshot) {
        root.children.forEach { $0.removeFromParent() }
        rebuild(root: root, snapshot: snapshot)
    }

    private func rebuild(root: Entity, snapshot: AirQualitySnapshot) {
        root.addChild(makeDustField(snapshot: snapshot))
        root.addChild(makeUVObject(snapshot: snapshot))
    }

    private func makeDustField(snapshot: AirQualitySnapshot) -> Entity {
        let emitterEntity = Entity()
        emitterEntity.name = "PM25ParticleEmitter"

        let radius = AirQualityVisualizationMapper.dustFieldRadius(forPM25: snapshot.pm25)
        let speed = AirQualityVisualizationMapper.visualWindSpeed(
            forMetersPerSecond: snapshot.windSpeed
        )
        // Configure the emission volume, movement, and particle appearance before attaching the component.
        // 컴포넌트를 연결하기 전에 방출 영역, 움직임, 파티클 모양을 설정합니다.
        var component = ParticleEmitterComponent()
        component.emitterShape = .sphere
        component.emitterShapeSize = [radius * 2, 1.6, radius * 2]
        component.birthLocation = .volume
        component.birthDirection = .world
        component.emissionDirection = AirQualityVisualizationMapper.emitterDirection(
            forMeteorologicalDegrees: snapshot.windDirection
        )
        component.speed = speed
        component.speedVariation = max(speed * 0.35, 0.02)
        component.timing = .repeating(
            emit: .init(duration: 1),
            idle: nil
        )

        component.mainEmitter.birthRate = AirQualityVisualizationMapper.particleBirthRate(
            forPM25: snapshot.pm25
        )
        component.mainEmitter.birthRateVariation = component.mainEmitter.birthRate * 0.12
        component.mainEmitter.lifeSpan = AirQualityVisualizationMapper.particleLifeSpan
        component.mainEmitter.lifeSpanVariation = 1.2
        component.mainEmitter.size = 0.05
        component.mainEmitter.sizeVariation = 0.012
        component.mainEmitter.billboardMode = .billboard
        component.mainEmitter.opacityCurve = .gradualFadeInOut
        component.mainEmitter.noiseStrength = 0.08
        component.mainEmitter.noiseScale = 0.65
        component.mainEmitter.noiseAnimationSpeed = 0.18
        component.mainEmitter.color = .constant(
            .single(UIColor(red: 0.76, green: 0.58, blue: 0.25, alpha: 0.42))
        )
        // Leaves image unset to use RealityKit's default circular particle texture.
        // image를 지정하지 않아 RealityKit의 기본 원형 파티클 텍스처를 사용합니다.
        emitterEntity.components.set(component)
        return emitterEntity
    }

    private func makeUVObject(snapshot: AirQualitySnapshot) -> Entity {
        let group = Entity()
        group.name = "SunlightGroup"
        let source = Entity()
        source.name = "SunSource"
        source.position = [0, 2.4, 0]
        group.addChild(source)
        return group
    }

    /// The Metal surface shader uses UV coordinates to create warm sunlight with soft edges.
    /// Metal surface shader가 UV 좌표만으로 따뜻한 햇빛과 부드러운 가장자리를 만듭니다.
    private func makeUVMaterial(normalizedUV: Float, opacity: Float) -> any Material {
        guard let uvSurfaceShader,
              var material = try? CustomMaterial(
                surfaceShader: uvSurfaceShader,
                lightingModel: .unlit
              ) else {
            var fallback = UnlitMaterial()
            fallback.color = .init(
                tint: UIColor(red: 1, green: 0.88, blue: 0.58, alpha: 1)
            )
            fallback.blending = .transparent(opacity: .init(floatLiteral: opacity))
            return fallback
        }

        material.custom.value = [normalizedUV, opacity, 0, 0]
        material.blending = .transparent(opacity: .init(floatLiteral: 1))
        material.faceCulling = .none
        return material
    }

    /// Draws a sun disk, golden halo, and pointed corona rays on one billboard plane.
    /// 태양 원반, 금빛 헤일로와 뾰족한 코로나 광선을 하나의 빌보드 평면에 그립니다.
    private func makeSunCoronaMaterial(normalizedUV: Float) -> (any Material)? {
        guard let sunCoronaSurfaceShader,
              var material = try? CustomMaterial(
                surfaceShader: sunCoronaSurfaceShader,
                lightingModel: .unlit
              ) else {
            return nil
        }

        material.custom.value = [normalizedUV, 0.88 + normalizedUV * 0.12, 0, 0]
        material.blending = .transparent(opacity: .init(floatLiteral: 1))
        material.faceCulling = .none
        return material
    }
}
