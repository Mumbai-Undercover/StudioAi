using UnrealBuildTool;

public class StudioAIEditor : ModuleRules
{
	public StudioAIEditor(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = ModuleRules.PCHUsageMode.UseExplicitOrSharedPCHs;
		
		PublicDependencyModuleNames.AddRange(
			new string[]
			{
				"Core",
				"CoreUObject",
				"Engine",
				"UnrealEd",
				"StudioAIRuntime",
				"Slate",
				"SlateCore"
			}
		);
	}
}
