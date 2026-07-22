using UnrealBuildTool;

public class StudioAIRuntime : ModuleRules
{
	public StudioAIRuntime(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = ModuleRules.PCHUsageMode.UseExplicitOrSharedPCHs;
		
		PublicDependencyModuleNames.AddRange(
			new string[]
			{
				"Core",
				"CoreUObject",
				"Engine",
				"AIModule",
				"HTTP",
				"Json"
			}
		);
	}
}
