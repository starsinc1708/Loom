// swift-tools-version:5.9
import PackageDescription
let package = Package(name:"GateDemo", targets:[
    .executableTarget(name:"emit"),
    .plugin(name:"Generate",capability:.buildTool(),dependencies:["emit"]),
    .target(name:"Core", plugins:["Generate"]),
    .testTarget(name:"LoomUITests",dependencies:["Core"]),
    .testTarget(name:"LoomTests",dependencies:["Core"])])
