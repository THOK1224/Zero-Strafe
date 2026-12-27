using UnrealBuildTool;

public class ZeroStrafe : ModuleRules
{
	public ZeroStrafe(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[] {
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			"EnhancedInput",
			"AIModule",
			"StateTreeModule",
			"GameplayStateTreeModule",
			"Niagara",
			"UMG",
			"Slate",
			"SlateCore",
			"AnimGraphRuntime",
			"KawaiiPhysics",
			"PoseSearch",
			"BlendStack",
			"AnimationWarpingRuntime",
			"AnimationLocomotionLibraryRuntime",
			"Chooser",
			"MotionWarping",
			"IKRig"
		});

		PrivateDependencyModuleNames.AddRange(new string[] {
			"NavigationSystem",
			"AnimationCore"
		});

		PublicIncludePaths.AddRange(new string[] {
			"ZeroStrafe"
		});
	}
}
