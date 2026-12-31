import CoreGraphics
import Foundation
import Testing

@testable import SwmCore

private struct Step: Decodable {
  let windows: [CGWindowID]
  let focus: CGWindowID
  let minimized: Set<CGWindowID>
  let frames: [[Int]]
}

@Test func bloodLayoutReplay() throws {
  let path = try #require(ProcessInfo.processInfo.environment["SWM_REPLAY"])
  let url = URL(fileURLWithPath: path)
  let steps = try JSONDecoder().decode([Step].self, from: Data(contentsOf: url))
  var scenario = TilingScenario([])
  scenario.displays = ["display": CGRect(x: -1000, y: 20, width: 1000, height: 700)]
  scenario.reconcile()
  scenario.setLayout(.dwindle, for: 10)
  scenario.send(.setGap(8, spaceID: 10))
  for (index, step) in steps.enumerated() {
    scenario.windows = step.windows.map { window(id: $0, isMinimized: step.minimized.contains($0)) }
    scenario.reconcile()
    scenario.send(.windowFocused(step.focus))
    let expected = Dictionary(uniqueKeysWithValues: step.frames.map {
      (CGWindowID($0[0]), CGRect(x: $0[1], y: $0[2], width: $0[3], height: $0[4]))
    })
    #expect(scenario.plan(10) == expected, "Dwindle replay step \(index + 1)")
  }
}
