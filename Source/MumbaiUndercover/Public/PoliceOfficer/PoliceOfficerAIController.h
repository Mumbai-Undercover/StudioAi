// Fill out your copyright notice in the Description page of Project Settings.
#pragma once

#include "CoreMinimal.h"
#include "AIController.h"
#include "PoliceOfficerAIController.generated.h"

UCLASS()
class MUMBAIUNDERCOVER_API APoliceOfficerAIController : public AAIController
{
    GENERATED_BODY()
public:
    APoliceOfficerAIController();
protected:
    virtual void BeginPlay() override;
};
