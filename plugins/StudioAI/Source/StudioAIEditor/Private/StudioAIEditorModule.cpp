#include "StudioAIEditorModule.h"

#define LOCTEXT_NAMESPACE "FStudioAIEditorModule"

void FStudioAIEditorModule::StartupModule()
{
	UE_LOG(LogTemp, Log, TEXT("StudioAI Editor Integration Module Initialized (Unreal Engine 5 Editor)"));
}

void FStudioAIEditorModule::ShutdownModule()
{
}

#undef LOCTEXT_NAMESPACE
	
IMPLEMENT_MODULE(FStudioAIEditorModule, StudioAIEditor)
