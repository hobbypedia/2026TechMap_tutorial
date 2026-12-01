import RealityKit
import UIKit

/// Step 4 checkpoint: creates PM2.5 particles around the user.
/// 4단계 체크포인트: 사용자 주변에 PM2.5 파티클을 만듭니다.
final class AirQualityEntityFactory {
    func makeVisualization(from snapshot: AirQualitySnapshot) -> Entity {
        let root = Entity()
        root.name = "AirQualityRootEntity"
        rebuild(root: root, snapshot: snapshot)
        return root
    }

    func updateVisualization(root: Entity, with snapshot: AirQualitySnapshot) {
        root.children.forEach { $0.removeFromParent() }
        rebuild(root: root, snapshot: snapshot)
    }

    private func rebuild(root: Entity, snapshot: AirQualitySnapshot) {
        root.addChild(makeDustField(snapshot: snapshot))
    }

    private func makeDustField(snapshot: AirQualitySnapshot) -> Entity {
        return Entity()
    }
}
