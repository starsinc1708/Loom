import PackagePlugin
@main struct Generate: BuildToolPlugin {
    func createBuildCommands(context: PluginContext, target: Target) throws -> [Command] {
        let o = context.pluginWorkDirectory.appending("Generated.swift")
        return [.buildCommand(displayName:"GateDemo real generator", executable: try context.tool(named:"emit").path, arguments:[o.string],outputFiles:[o])]
    }
}
