# TapBlitz (iPhone Game Starter)

TapBlitz is a simple iPhone game built with SwiftUI.
Your goal is to tap the moving target as many times as possible before the timer runs out.

## Gameplay

- 30-second round timer
- Moving tap target
- Score + miss tracking
- Accuracy calculation at end of round
- One-tap "Play Again" restart flow

## Project structure

- `TapBlitz/TapBlitz.xcodeproj` - Xcode project
- `TapBlitz/TapBlitz/TapBlitzApp.swift` - app entry point
- `TapBlitz/TapBlitz/GameView.swift` - SwiftUI game screen and UI
- `TapBlitz/TapBlitz/GameState.swift` - game logic/state

## Run on iPhone simulator

1. Open `TapBlitz/TapBlitz.xcodeproj` in Xcode.
2. Select an iPhone simulator (for example, iPhone 15).
3. Press **Run**.

## Build settings

- Swift 5
- iOS deployment target: 17.0

## Customize

- Change round length in `GameState.timeRemaining`.
- Adjust target size and movement area in `GameView` and `GameState`.
- Update bundle identifier in Xcode target settings.
