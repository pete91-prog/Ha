import Foundation
import SwiftUI

final class GameState: ObservableObject {
    @Published var score: Int = 0
    @Published var misses: Int = 0
    @Published var timeRemaining: Int = 30
    @Published var targetPosition: CGPoint = CGPoint(x: 200, y: 300)
    @Published var gameOver: Bool = false

    private var timer: Timer?
    private let playAreaInset: CGFloat = 60
    func startGame(in size: CGSize) {
        stopTimer()
        score = 0
        misses = 0
        timeRemaining = 30
        gameOver = false
        moveTarget(in: size)

        timer = Timer.scheduledTimer(withTimeInterval: 1.0, repeats: true) { [weak self] _ in
            guard let self else { return }
            if self.timeRemaining > 0 {
                self.timeRemaining -= 1
            } else {
                self.gameOver = true
                self.stopTimer()
            }
        }
    }

    func stopTimer() {
        timer?.invalidate()
        timer = nil
    }

    func hitTarget(in size: CGSize) {
        guard !gameOver else { return }
        score += 1
        moveTarget(in: size)
    }

    func missTap() {
        guard !gameOver else { return }
        misses += 1
    }

    var accuracyText: String {
        let total = score + misses
        guard total > 0 else { return "100%" }
        let value = Double(score) / Double(total) * 100
        return "\(Int(value.rounded()))%"
    }

    private func moveTarget(in size: CGSize) {
        let minX = playAreaInset
        let maxX = max(playAreaInset, size.width - playAreaInset)
        let minY = playAreaInset + 80
        let maxY = max(minY, size.height - playAreaInset)

        let x = CGFloat.random(in: minX...maxX)
        let y = CGFloat.random(in: minY...maxY)
        targetPosition = CGPoint(x: x, y: y)
    }
}
