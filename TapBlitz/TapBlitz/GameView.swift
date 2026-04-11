import SwiftUI

struct GameView: View {
    @StateObject private var gameState = GameState()
    @State private var playAreaSize: CGSize = .zero

    var body: some View {
        GeometryReader { geo in
            ZStack {
                LinearGradient(
                    colors: [Color.purple.opacity(0.75), Color.blue.opacity(0.8)],
                    startPoint: .topLeading,
                    endPoint: .bottomTrailing
                )
                .ignoresSafeArea()
                .contentShape(Rectangle())
                .onTapGesture {
                    gameState.missTap()
                }

                VStack {
                    header
                    Spacer()
                }
                .padding(.horizontal, 20)
                .padding(.top, 12)

                if !gameState.gameOver {
                    targetButton(in: geo.size)
                } else {
                    endGameCard(in: geo.size)
                }
            }
            .onAppear {
                playAreaSize = geo.size
                gameState.startGame(in: geo.size)
            }
            .onChange(of: geo.size) { newSize in
                playAreaSize = newSize
            }
        }
    }

    private var header: some View {
        HStack {
            statBadge(title: "Score", value: "\(gameState.score)")
            Spacer()
            statBadge(title: "Misses", value: "\(gameState.misses)")
            Spacer()
            statBadge(title: "Time", value: "\(gameState.timeRemaining)s")
        }
    }

    private func statBadge(title: String, value: String) -> some View {
        VStack(spacing: 4) {
            Text(title)
                .font(.caption.bold())
                .foregroundStyle(.white.opacity(0.8))
            Text(value)
                .font(.headline.weight(.heavy))
                .foregroundStyle(.white)
        }
        .padding(.vertical, 8)
        .padding(.horizontal, 14)
        .background(Color.black.opacity(0.2))
        .clipShape(RoundedRectangle(cornerRadius: 12, style: .continuous))
    }

    private func targetButton(in size: CGSize) -> some View {
        Button {
            gameState.hitTarget(in: size)
        } label: {
            ZStack {
                Circle()
                    .fill(Color.red.opacity(0.9))
                    .frame(width: 84, height: 84)
                Circle()
                    .stroke(Color.white, lineWidth: 4)
                    .frame(width: 68, height: 68)
                Circle()
                    .fill(Color.white)
                    .frame(width: 18, height: 18)
            }
            .shadow(radius: 8)
        }
        .buttonStyle(.plain)
        .position(gameState.targetPosition)
    }

    private func endGameCard(in size: CGSize) -> some View {
        VStack(spacing: 16) {
            Text("Game Over")
                .font(.largeTitle.weight(.bold))
                .foregroundStyle(.white)

            VStack(spacing: 8) {
                Text("Final Score: \(gameState.score)")
                Text("Accuracy: \(gameState.accuracyText)")
            }
            .font(.title3.weight(.semibold))
            .foregroundStyle(.white)

            Button("Play Again") {
                gameState.startGame(in: size)
            }
            .font(.headline.weight(.bold))
            .padding(.horizontal, 22)
            .padding(.vertical, 12)
            .background(Color.white)
            .foregroundStyle(.blue)
            .clipShape(Capsule())
        }
        .padding(28)
        .background(Color.black.opacity(0.35))
        .clipShape(RoundedRectangle(cornerRadius: 18, style: .continuous))
        .padding(.horizontal, 28)
    }
}

#Preview {
    GameView()
}
