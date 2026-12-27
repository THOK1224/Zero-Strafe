// HUD 从当前关卡读取状态，重开后不保留旧角色引用。
#include "ZeroStrafeHUD.h"
#include "ZeroStrafeCharacter.h"
#include "ZeroStrafeEnemyBase.h"
#include "ZeroStrafeWaveManager.h"
#include "ZeroStrafeHubManager.h"
#include "Engine/Canvas.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"

void AZeroStrafeHUD::DrawHUD()
{
	Super::DrawHUD();
	if (!Canvas || !PlayerOwner) return;
	const auto* Hero = Cast<AZeroStrafeCharacter>(PlayerOwner->GetPawn());
	if (!Hero) return;
	if (!Waves.IsValid())
	{
		for (TActorIterator<AZeroStrafeWaveManager> It(GetWorld()); It; ++It)
		{
			Waves = *It;
			break;
		}
	}
	if (!Waves.IsValid()) return;
	const float X = Canvas->SizeX * .5f, Y = Canvas->SizeY * .5f;
	const FLinearColor White = FLinearColor::White, Gold(1,.65f,.08f), Blue(.08f,.8f,1), Dark(.01f,.02f,.04f,.85f);
	if (Waves->bSetupFailed)
	{
		DrawText(TEXT("Arena setup failed - see LogZeroStrafe"), Gold, 30, 30, nullptr, 1.5f);
		return;
	}
	DrawRect(Dark, 20, 20, 245, 68);
	const auto* Hub = Cast<AZeroStrafeHubManager>(Waves.Get());
	DrawText(Hub ? FString::Printf(TEXT("BEACONS  %d / 3"), Hub->GetBeaconCount()) :
		FString::Printf(TEXT("WAVE %d    ALIVE %d"), Waves->WaveIndex, Waves->AliveEnemies), White, 34, 27, nullptr, 1.5f);
	DrawText(FString::Printf(TEXT("SCORE %d     %.1fs"), Waves->Score, Waves->Elapsed), Blue, 34, 55, nullptr, 1.2f);
	if (Hero->IsFinished())
	{
		DrawRect(Dark, X - 205, Y - 60, 410, 120);
		DrawText(Waves->bVictory ? TEXT("VICTORY") : TEXT("DEFEAT"), Gold, X - 85, Y - 50, nullptr, 2.2f);
		DrawText(FString::Printf(TEXT("%d pts   %.1fs     [R] Restart"), Waves->Score, Waves->Elapsed),
			White, X - 154, Y + 5, nullptr, 1.5f);
		return;
	}

	const auto& Ammo = Hero->GetMagazine();
	if (Hub)
	{
		DrawText(Hub->GetPrompt(), Blue, 32, 99, nullptr, 1.15f);
		const float Boost = Hero->GetBoostUntil() - GetWorld()->GetTimeSeconds();
		if (Boost > 0) DrawText(FString::Printf(TEXT("+25%% damage  %.1fs"), Boost), Gold, 32, 125, nullptr, 1.2f);
	}
	DrawRect(Dark, 20, 2 * Y - 92, 380, 68);
	const FString HpLine = Hero->IsGodMode()
		? FString::Printf(TEXT("HP %.0f [GOD]  %02d / %d"), Hero->GetHealth(), Ammo.Loaded, Ammo.Reserve)
		: FString::Printf(TEXT("HP %.0f    %02d / %d"), Hero->GetHealth(), Ammo.Loaded, Ammo.Reserve);
	DrawText(HpLine, Hero->IsGodMode() ? Blue : White, 34, 2 * Y - 85, nullptr, 1.65f);
	const FString Status = Ammo.ReloadUntil ? FString::Printf(TEXT("Reloading  %.1fs"), Ammo.ReloadUntil - GetWorld()->GetTimeSeconds()) :
		!Ammo.Reserve ? TEXT("No reserve ammo") : Hero->IsGodMode() ? TEXT("GOD MODE ON   [G] Toggle") :
		Hero->IsInvulnerable() ? TEXT("Dodge") : Hero->IsInspecting() ? TEXT("Inspect") :
		Hub ? TEXT("Ctrl Dodge   R Reload   F Use/Inspect   G God") :
		TEXT("Ctrl Dodge   R Reload   F Inspect   G God");
	DrawText(Status, Hero->IsGodMode() ? Blue : Gold, 34, 2 * Y - 55, nullptr, 1.1f);
	if (Waves->Countdown >= 0)
	{
		DrawText(FString::Printf(TEXT("Wave clear  %.1fs"), Waves->Countdown), White, X - 100, Y - 90, nullptr, 1.6f);
	}
	for (const float Sign : {-1.f, 1.f})
	{
		DrawLine(X + Sign * 4, Y, X + Sign * 12, Y, White, 2);
		DrawLine(X, Y + Sign * 4, X, Y + Sign * 12, White, 2);
		if (GetWorld()->GetTimeSeconds() - Hero->GetLastHitTime() < .13f)
		{
			for (const float Other : {-1.f, 1.f})
				DrawLine(X + Sign * 6, Y + Other * 6, X + Sign * 14, Y + Other * 14, Gold, 2);
		}
	}
	for (TActorIterator<AZeroStrafeEnemyBase> It(GetWorld()); It; ++It)
	{
		const auto& Row = It->GetStats();
		if (It->GetHealth() <= 0) continue;
		if (Row.RoleType == EZeroStrafeRole::Boss)
		{
			const bool bFirst = Row.WeaponRowName == TEXT("Enemy_Phoebe_Orb");
			const float Top = bFirst ? 22 : 64;
			DrawRect(Dark, X - 180, Top, 360, 37);
			DrawRect(bFirst ? Gold : FLinearColor(.65f,.25f,1), X - 175, Top + 26, 350 * It->GetHealth() / Row.MaxHealth, 7);
			DrawText(FString::Printf(TEXT("%s   %.0f"), bFirst ? TEXT("Phoebe") : TEXT("Phrolova"), It->GetHealth()),
				White, X - 172, Top + 2, nullptr, 1.2f);
		}
		else if (It->IsClutch())
		{
			const FVector Top = Project(It->GetActorLocation() + FVector(0,0,100));
			const FVector Bottom = Project(It->GetActorLocation() - FVector(0,0,100));
			const float Radius = (Bottom.Y - Top.Y) * .21f;
			if (Radius <= 0 || Top.Z <= 0 || Bottom.Z <= 0) continue;
			DrawText(TEXT("CLUTCH"), Gold, Top.X - 30, Top.Y - 24);
			// 白模地图没有描边后处理，按胶囊轮廓画金边。
			for (const float Sign : {-1.f, 1.f})
			{
				DrawLine(Top.X + Sign * Radius, Top.Y + Radius, Bottom.X + Sign * Radius, Bottom.Y - Radius, Gold, 2.f);
				const FVector End = Sign > 0 ? Bottom : Top;
				for (int32 Index = 0; Index < 12; ++Index)
				{
					const float A = Index * PI / 12, B = (Index + 1) * PI / 12;
					DrawLine(End.X + Radius * FMath::Cos(A), End.Y + Sign * Radius * (FMath::Sin(A) - 1),
						End.X + Radius * FMath::Cos(B), End.Y + Sign * Radius * (FMath::Sin(B) - 1), Gold, 2.f);
				}
			}
		}
	}
}
