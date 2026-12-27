// PIE 回归。用真实 F 输入交互，战斗伤害由测试直接施加。
#include "ZeroStrafeHubManager.h"

#if WITH_DEV_AUTOMATION_TESTS
#include "ZeroStrafeBossBase.h"
#include "ZeroStrafeCharacter.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/TargetPoint.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/AutomationTest.h"
#include "NavigationPath.h"
#include "NavigationSystem.h"
#include "Tests/AutomationCommon.h"

namespace
{
	// 实际驱动胶囊穿过地板、坡道、二层接缝和两段天桥。
	class FKitWalk : public IAutomationLatentCommand
	{
	public:
		explicit FKitWalk(FAutomationTestBase* InTest) : Test(InTest) {}

		bool Update() override
		{
			auto* World = AutomationCommon::GetAnyGameWorld();
			if (FPlatformTime::Seconds() - Start > 55)
			{
				Test->AddError(FString::Printf(TEXT("Kit walk timeout on leg %d"), Leg));
				return true;
			}
			if (!World || !World->HasBegunPlay() || !World->GetMapName().Contains(TEXT("Lvl_CyberKit_Test"))) return false;
			auto* Hero = Cast<AZeroStrafeCharacter>(UGameplayStatics::GetPlayerPawn(World, 0));
			if (!Hero || World->GetTimeSeconds() < .5f) return false;
			const FVector P = Hero->GetActorLocation();
			const FVector Goals[] = {{1150,-400,600}, {1150,400,600}, {-1200,400,600}};
			if (!bChecked)
			{
				auto* Route = UNavigationSystemV1::FindPathToLocationSynchronously(World, P, Goals[2], Hero);
				Test->TestTrue(TEXT("Kit test route to upper platform"), Route && Route->IsValid() && !Route->IsPartial());
				bChecked = true;
			}
			if (FVector::Dist2D(P, Goals[Leg]) < 35)
			{
				const auto* Movement = Hero->GetCharacterMovement();
				const double FloorZ = Movement->CurrentFloor.HitResult.ImpactPoint.Z;
				Test->TestTrue(TEXT("Walking at upper floor"), Movement->IsMovingOnGround() &&
					Movement->CurrentFloor.IsWalkableFloor() && FMath::Abs(FloorZ - Goals[Leg].Z) < 1);
				Test->AddInfo(FString::Printf(TEXT("Kit leg %d: %s floor=%.2f"), Leg+1, *P.ToString(), FloorZ));
				if (++Leg == 3) return true;
			}
			Hero->AddMovementInput((Goals[Leg]-P).GetSafeNormal2D());
			return false;
		}
	private:
		FAutomationTestBase* Test;
		double Start = FPlatformTime::Seconds();
		int32 Leg = 0;
		bool bChecked = false;
	};

	class FHubRun : public IAutomationLatentCommand
	{
	public:
		FHubRun(FAutomationTestBase* InTest, bool bInSummit) : Test(InTest), bSummit(bInSummit) {}

		bool Update() override
		{
			if (FPlatformTime::Seconds() - Start > 100)
			{
				Test->AddError(FString::Printf(TEXT("Hub timeout, step %d"), Step));
				return true;
			}
			auto* World = AutomationCommon::GetAnyGameWorld();
			if (!World || !World->HasBegunPlay() || !World->GetMapName().Contains(TEXT("Lvl_CyberHub_S01"))) return false;
			auto* PC = UGameplayStatics::GetPlayerController(World, 0);
			auto* Hero = Cast<AZeroStrafeCharacter>(UGameplayStatics::GetPlayerPawn(World, 0));
			auto* Hub = Cast<AZeroStrafeHubManager>(UGameplayStatics::GetActorOfClass(World, AZeroStrafeHubManager::StaticClass()));
			if (!Hero || !Hub || !PC || !PC->PlayerInput || World->GetTimeSeconds() < .4f) return false;
			if (Hub->bSetupFailed)
			{
				Test->AddError(TEXT("Invalid hub setup"));
				return true;
			}
			const float Now = World->GetTimeSeconds();
			if (Now < WaitUntil) return false;
			auto Key = [PC](FKey KeyName, bool Press)
			{
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(KeyName, Press ? IE_Pressed : IE_Released, Press ? 1.f : 0.f));
			};
			if (Step == -1)
			{
				Test->TestEqual(TEXT("Local VO loaded"), Hub->Voices.Num(), 50);
				if (bSummit) Hub->Voices.Reset(); // 仅清空 PIE 副本，验证缺少本地语音仍能通关。
				FullMagazine = Hero->GetMagazine().Loaded;
				Key(EKeys::LeftMouseButton, true);
			}
			else if (Step == 0)
			{
				Key(EKeys::LeftMouseButton, false);
				Test->TestTrue(TEXT("Ammo spent"), Hero->GetMagazine().Loaded < FullMagazine);
				Test->TestEqual(TEXT("Free exploration"), Hub->AliveEnemies, 0);
				int32 Routes = 0;
				for (TActorIterator<ATargetPoint> It(World); It; ++It)
				{
					if (It->Tags.Num() != 2) continue;
					const FVector P = It->GetActorLocation();
					if (It->ActorHasTag("Beacon")) Beacons.Add(P);
					if (It->ActorHasTag("Shortcut")) Gates.Add(P);
					if (It->ActorHasTag("Supply")) Supply = P;
					if (It->ActorHasTag("Summit")) Summit = P;
					auto* Route = UNavigationSystemV1::FindPathToLocationSynchronously(World,
						Hero->GetActorLocation(), P, Hero);
					Test->TestTrue(*FString::Printf(TEXT("Nav %s %s %s"), *It->Tags[0].ToString(),
						*It->Tags[1].ToString(), *P.ToString()), Route && Route->IsValid() && !Route->IsPartial());
					if (Route && Route->IsValid() && !Route->IsPartial()) ++Routes;
				}
				Test->TestEqual(TEXT("Reachable points including all spawn groups"), Routes, 23);
				Test->AddInfo(FString::Printf(TEXT("Sector routes: %d"), Routes));
				if (Beacons.Num()!=3 || Gates.Num()!=2 || Supply.IsZero() || Summit.IsZero())
				{
					Test->AddError(TEXT("Missing hub points"));
					return true;
				}
				int32 Shields = 0;
				for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
				{
					if (!It->ActorHasTag("Shield")) continue;
					++Shields;
					Hub->SetGateLocked(It->Tags[1], false);
					Test->TestFalse(TEXT("Unlocked"), It->GetActorEnableCollision());
					Hub->SetGateLocked(It->Tags[1], true);
					Test->TestTrue(TEXT("Locked"), It->GetActorEnableCollision());
				}
				Test->TestEqual(TEXT("Expansion gates"), Shields, 5);
				UGameplayStatics::ApplyDamage(Hero, 40.f, PC, Hero, nullptr);
				Test->TestEqual(TEXT("Health before supply"), Hero->GetHealth(), 60.f);
				Hero->SetCanBeDamaged(false);
				Test->TestTrue(TEXT("Supply available"), Hero->TeleportTo(Supply, FRotator::ZeroRotator));
				Key(EKeys::F, true);
			}
			else if (Step <= 3)
			{
				Key(EKeys::F, false);
				if (Step == 1)
				{
					Test->TestEqual(TEXT("Health restored"), Hero->GetHealth(), 100.f);
					Test->TestEqual(TEXT("Ammo restored"), Hero->GetMagazine().Loaded, FullMagazine);
					Test->TestTrue(TEXT("Boost"), Hero->GetBoostUntil() > Now);
					Test->TestFalse(TEXT("F consumed"), Hero->IsInspecting());
				}
				else Test->TestTrue(TEXT("One way return"), FVector::Dist(Hero->GetActorLocation(), Gates[Step-2]) > 600);
				if (Step <= 2)
				{
					Test->TestTrue(TEXT("Shortcut"), Hero->TeleportTo(Gates[Step-1], FRotator::ZeroRotator));
					Key(EKeys::F, true);
				}
				else if (bSummit) Test->TestTrue(TEXT("Summit"), Hero->TeleportTo(Summit, FRotator::ZeroRotator));
			}
			else
			{
				Key(EKeys::F, false);
				if (Hub->bVictory)
				{
					Test->TestTrue(TEXT("Match complete"), Hero->IsFinished());
					Test->TestEqual(TEXT("Captured"), Hub->GetBeaconCount(), bSummit ? 0 : 3);
					Test->TestEqual(TEXT("Both bosses"), Bosses, 2);
					Test->TestEqual(TEXT("Local enemies"), Guards, bSummit ? 0 : 9);
					return true;
				}
				if (!bSummit && Sent < 3 && Sent == Hub->GetBeaconCount())
				{
					Test->TestTrue(TEXT("Beacon"), Hero->TeleportTo(Beacons[Sent++], FRotator::ZeroRotator));
					Key(EKeys::F, true);
				}
				for (TActorIterator<AZeroStrafeEnemyBase> It(World); It; ++It)
				{
					if (It->IsA<AZeroStrafeBossBase>()) ++Bosses;
					else ++Guards;
					UGameplayStatics::ApplyDamage(*It, 10000, PC, Hero, nullptr);
				}
			}
			WaitUntil = Now + .16f;
			++Step;
			return false;
		}

	private:
		FAutomationTestBase* Test;
		bool bSummit;
		double Start = FPlatformTime::Seconds();
		TArray<FVector> Gates, Beacons;
		FVector Supply = FVector::ZeroVector, Summit = FVector::ZeroVector;
		float WaitUntil = 0;
		int32 Step = -1, FullMagazine = 0, Sent = 0, Guards = 0, Bosses = 0;
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FKitWalkTest, "ZeroStrafe.Hub.KitWalk",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FKitWalkTest::RunTest(const FString&)
{
	if (!AutomationOpenMap(TEXT("/Game/ZeroStrafe/Maps/Lvl_CyberKit_Test"), true)) return false;
	ADD_LATENT_AUTOMATION_COMMAND(FKitWalk(this));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHubBeaconTest, "ZeroStrafe.Hub.Beacons",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FHubBeaconTest::RunTest(const FString&)
{
	if (!AutomationOpenMap(TEXT("/Game/ZeroStrafe/Maps/Lvl_CyberHub_S01"), true)) return false;
	ADD_LATENT_AUTOMATION_COMMAND(FHubRun(this, false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHubSummitTest, "ZeroStrafe.Hub.Summit",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FHubSummitTest::RunTest(const FString&)
{
	if (!AutomationOpenMap(TEXT("/Game/ZeroStrafe/Maps/Lvl_CyberHub_S01"), true)) return false;
	ADD_LATENT_AUTOMATION_COMMAND(FHubRun(this, true));
	return true;
}
#endif
