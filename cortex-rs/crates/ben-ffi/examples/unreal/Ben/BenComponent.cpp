#include "BenComponent.h"

static std::string Utf8(const FString &Text)
{
    return std::string(TCHAR_TO_UTF8(*Text));
}

bool UBenComponent::AddText(int64 Id, const FString &Text)
{
    return Brain && Brain.add(static_cast<uint64_t>(Id), Utf8(Text)) == BEN_OK;
}

TArray<int64> UBenComponent::Ask(const FString &Query, int32 Count)
{
    TArray<int64> Ids;
    if (!Brain || Count < 1) return Ids;
    Last = Brain.search(Utf8(Query), static_cast<size_t>(Count));
    for (const ben_hit &Hit : Last.hits) Ids.Add(static_cast<int64>(Hit.id));
    return Ids;
}

bool UBenComponent::Chosen(int64 Id)
{
    // Fails with one hit (nothing to compare) and when called twice; neither changes anything.
    return Brain.feedback(Last, {static_cast<uint64_t>(Id)}) >= 0;
}

TArray<uint8> UBenComponent::SaveState()
{
    const std::vector<uint8_t> State = Brain.save();
    return TArray<uint8>(State.data(), static_cast<int32>(State.size()));
}

bool UBenComponent::LoadState(const TArray<uint8> &State)
{
    return Brain.load(std::vector<uint8_t>(State.GetData(), State.GetData() + State.Num())) == BEN_OK;
}
