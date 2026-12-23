// Unreal module. Expects ben_ocdb.h and ben.hpp in Public/ and the libraries in ThirdParty/<platform>/.
using System.IO;
using UnrealBuildTool;

public class Ben : ModuleRules
{
    public Ben(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine" });

        string Lib = Path.Combine(ModuleDirectory, "ThirdParty", Target.Platform.ToString());
        if (Target.Platform == UnrealTargetPlatform.Win64)
        {
            // Build the library with the MSVC target, see README.md.
            PublicAdditionalLibraries.Add(Path.Combine(Lib, "ben_ocdb.dll.lib"));
            PublicDelayLoadDLLs.Add("ben_ocdb.dll");
            RuntimeDependencies.Add("$(BinaryOutputDir)/ben_ocdb.dll", Path.Combine(Lib, "ben_ocdb.dll"));
        }
        else
        {
            PublicAdditionalLibraries.Add(Path.Combine(Lib, "libben_ocdb.a"));
        }
    }
}
