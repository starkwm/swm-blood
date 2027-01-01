import Foundation
import SwmCore
import Testing

@testable import SwmLib

/// Sends each recorded request to a real Swift daemon on a fake desktop and records its reply.
@MainActor @Test func bloodReplyReplay() async throws {
  let env = ProcessInfo.processInfo.environment
  let input = URL(fileURLWithPath: try #require(env["SWM_REPLAY"]))
  let output = URL(fileURLWithPath: try #require(env["SWM_RECORD"]))
  var steps = try #require(
    JSONSerialization.jsonObject(with: Data(contentsOf: input)) as? [[String: Any]])

  let topology = SpaceTopology(
    spacesByID: [
      10: SpaceTopologyDescriptor(id: 10, displayID: "Main", type: .normal),
      20: SpaceTopologyDescriptor(id: 20, displayID: "Main", type: .normal),
    ],
    visibleSpaceIDByDisplayID: ["Main": 10],
    spaceIDsByWindowID: [:],
    displaysByID: [
      "Main": SpaceTopologyDisplay(visibleFrame: CGRect(x: 0, y: 0, width: 1024, height: 768))
    ]
  )
  let tiling = Tiling(
    platform: FakePlatform(
      snapshot: { TilingReconciliationSnapshot(windows: [], topology: topology) },
      activeSpaceID: 10,
      ruleDisplayIDs: { ["Main"] },
      ruleSpaceIDs: { [10, 20] }
    ).platform()
  )
  tiling.initialize()
  let dispatcher = IPCCommandDispatcher(
    windows: Windows(workspace: Workspace(events: IgnoredEvents()), focusedWindowID: nil),
    displays: Displays(events: IgnoredEvents()),
    tiling: tiling
  )
  let endpoint = try TestEndpoint()
  defer { endpoint.remove() }
  let daemon = Daemon(path: endpoint.path, dispatch: dispatcher.dispatch)
  try daemon.run()
  defer { daemon.shutdown() }

  let path = endpoint.path
  for index in steps.indices {
    let request = try JSONSerialization.data(withJSONObject: try #require(steps[index]["request"]))
    let reply = try await runBlocking {
      try legacyExchange(path: path, input: request + Data("\n".utf8))
    }
    steps[index]["response"] = try JSONSerialization.jsonObject(with: reply)
  }
  try JSONSerialization.data(withJSONObject: steps).write(to: output)
}
