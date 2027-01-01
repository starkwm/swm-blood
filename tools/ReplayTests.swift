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

private struct Edit: Codable {
  let command: [String]
  var ok: Bool?
  var order: [CGWindowID]?
  var frames: [[Double]]?
}

private func ratioChange(_ value: String) throws -> LayoutRatioChange {
  let ratio = CGFloat(try #require(Double(value)))
  return value.hasPrefix("+") || value.hasPrefix("-") ? .relative(ratio) : .absolute(ratio)
}

/// Runs each command and records whether Swift accepted it, the window order and the frames.
@Test func bloodEditReplay() throws {
  let env = ProcessInfo.processInfo.environment
  let input = URL(fileURLWithPath: try #require(env["SWM_REPLAY"]))
  let output = URL(fileURLWithPath: try #require(env["SWM_RECORD"]))
  var steps = try JSONDecoder().decode([Edit].self, from: Data(contentsOf: input))
  var scenario = TilingScenario([])
  scenario.displays = ["display": CGRect(x: 0, y: 0, width: 1024, height: 768)]
  scenario.reconcileAndReflow()
  scenario.send(.setSplitDirectionPreservation(true, spaceID: 10))

  for index in steps.indices {
    let command = steps[index].command
    let value = command[1]
    let windowID = CGWindowID(value) ?? 0
    let argument = command.count > 2 ? command[2] : ""
    var result = TilingResult.done
    switch command[0] {
    case "layout":
      result = scenario.send(.setLayout(try #require(LayoutSelection(rawValue: value)), spaceID: 10))
    case "open":
      scenario.windows.append(window(id: windowID))
      scenario.reconcileAndReflow()
      scenario.send(.windowFocused(windowID))
    case "close":
      scenario.windows.removeAll { $0.id == windowID }
      scenario.reconcileAndReflow()
    case "minimize", "restore":
      scenario.windows = scenario.windows.map {
        $0.id == windowID ? window(id: windowID, isMinimized: command[0] == "minimize") : $0
      }
      scenario.reconcileAndReflow()
    case "focus":
      scenario.send(.windowFocused(windowID))
    case "float":
      let layout: WindowLayoutSelection = argument == "on" ? .float : .tile
      result = scenario.send(.setWindowLayout(layout, windowID))
    case "split-ratio":
      result = scenario.send(.changeDwindleSplitRatio(try ratioChange(argument), windowID))
    case "toggle-split":
      result = scenario.send(.toggleDwindleSplit(windowID))
    case "swap-split":
      result = scenario.send(.swapDwindleSplit(windowID))
    case "swap":
      if let direction = CardinalDirection(rawValue: argument) {
        result = scenario.send(.swapWindow(windowID, direction))
      } else if let direction = CycleDirection(rawValue: argument) {
        result = scenario.send(.swapWindowInOrder(windowID, direction))
      } else {
        result = scenario.send(.swapWindowWithMaster(windowID))
      }
    default:
      Issue.record("Unknown command \(command)")
    }
    let layoutID = TilingLayoutID(spaceID: 10, displayID: "display")
    steps[index].ok = result != .ignored
    steps[index].order = scenario.model.layouts[layoutID]?.tree?.windowIDs ?? []
    steps[index].frames = (scenario.plan(10) ?? [:]).sorted { $0.key < $1.key }.map {
      [Double($0.key), $0.value.minX, $0.value.minY, $0.value.width, $0.value.height]
    }
  }
  try JSONEncoder().encode(steps).write(to: output)
}
