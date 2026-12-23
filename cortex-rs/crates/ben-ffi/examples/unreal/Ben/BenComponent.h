// Unreal: ranks texts for Blueprints and C++ and learns from what the player picks.
#pragma once

#include "Components/ActorComponent.h"
#include "CoreMinimal.h"
#include "ben.hpp"

#include "BenComponent.generated.h"

UCLASS(ClassGroup = (AI), meta = (BlueprintSpawnableComponent))
class BEN_API UBenComponent : public UActorComponent
{
    GENERATED_BODY()

public:
    /** Adds a text or replaces the one with this id. */
    UFUNCTION(BlueprintCallable, Category = "Ben")
    bool AddText(int64 Id, const FString &Text);

    /** Ids of the texts that fit best, best first. */
    UFUNCTION(BlueprintCallable, Category = "Ben")
    TArray<int64> Ask(const FString &Query, int32 Count = 3);

    /** The player picked this id from the last Ask. Counts once per Ask. */
    UFUNCTION(BlueprintCallable, Category = "Ben")
    bool Chosen(int64 Id);

    /** What was learned, for your USaveGame. */
    UFUNCTION(BlueprintCallable, Category = "Ben")
    TArray<uint8> SaveState();

    UFUNCTION(BlueprintCallable, Category = "Ben")
    bool LoadState(const TArray<uint8> &State);

private:
    ben::Ben Brain;
    ben::Ranking Last;
};
