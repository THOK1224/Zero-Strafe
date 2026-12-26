// 无 UMG 依赖的白模战斗 HUD。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "ZeroStrafeHUD.generated.h"

UCLASS()
class AZeroStrafeHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;

private:
	TWeakObjectPtr<class AZeroStrafeWaveManager> Waves;
};
