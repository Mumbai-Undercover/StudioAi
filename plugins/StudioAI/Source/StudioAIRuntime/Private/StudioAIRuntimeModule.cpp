#include "StudioAIRuntimeModule.h"

#define LOCTEXT_NAMESPACE "FStudioAIRuntimeModule"

void FStudioAIRuntimeModule::StartupModule()
{
	UE_LOG(LogTemp, Log, TEXT("StudioAI Runtime Module Started (Unreal Engine 5 Integration)"));
}

void FStudioAIRuntimeModule::ShutdownModule()
{
}

#undef LOCTEXT_NAMESPACE
	
IMPLEMENT_MODULE(FStudioAIRuntimeModule, StudioAIRuntime)
