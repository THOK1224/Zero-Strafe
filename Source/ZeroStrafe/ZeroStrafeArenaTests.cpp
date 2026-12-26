// PIE 集成检查：输入、油桶、失败重开和整局波次。伤害由测试直接施加。
#include "ZeroStrafeWaveManager.h"

#if WITH_DEV_AUTOMATION_TESTS
#include "ZeroStrafeCharacter.h"
#include "ZeroStrafeBossBase.h"
#include "ZeroStrafeExplosiveBarrel.h"
#include "ZeroStrafeHUD.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"

namespace
{
	class FArenaRun : public IAutomationLatentCommand
	{
	public:
		explicit FArenaRun(FAutomationTestBase* InTest) : Test(InTest) {}

		bool Update() override
		{
			if (FPlatformTime::Seconds() - Start > 120)
			{
				Test->AddError(FString::Printf(TEXT("Arena timeout at step %d"), Step));
				return true;
			}
			UWorld* World = AutomationCommon::GetAnyGameWorld();
			if (!World || !World->HasBegunPlay() || !World->GetMapName().Contains(TEXT("Lvl_MVPArena"))) return false;
			auto* Hero = Cast<AZeroStrafeCharacter>(UGameplayStatics::GetPlayerPawn(World, 0));
			auto* PC = UGameplayStatics::GetPlayerController(World, 0);
			auto* Waves = Cast<AZeroStrafeWaveManager>(UGameplayStatics::GetActorOfClass(World, AZeroStrafeWaveManager::StaticClass()));
			if (!Hero || !Waves || !PC || !PC->PlayerInput) return false;
			if (Waves->bSetupFailed)
			{
				Test->AddError(TEXT("Arena failed to load data"));
				return true;
			}
			const float Now = World->GetTimeSeconds();
			if (Now < WaitUntil) return false;
			auto Key = [PC](FKey Button, bool Press)
			{
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(Button, Press ? IE_Pressed : IE_Released, Press ? 1.f : 0.f));
			};
			auto Damage = [PC, Hero](AActor* Actor, float Amount)
			{
				UGameplayStatics::ApplyDamage(Actor, Amount, PC, Hero, nullptr);
			};
			TArray<AActor*> Drums;
			UGameplayStatics::GetAllActorsOfClass(World, AZeroStrafeExplosiveBarrel::StaticClass(), Drums);
			if (Step == 0)
			{
				if (Waves->AliveEnemies < 2 || Now < .35f) return false;
				if (!Test->TestEqual(TEXT("Eight barrels"), Drums.Num(), 8)) return true;
				Test->TestTrue(TEXT("MVP HUD"), PC->GetHUD() && PC->GetHUD()->IsA<AZeroStrafeHUD>());
				Test->TestEqual(TEXT("Loaded"), Hero->GetMagazine().Loaded, 32);
				for (TActorIterator<AZeroStrafeEnemyBase> It(World); It; ++It)
				{
					FHitResult Hit;
					Hit.ImpactPoint = It->GetActorLocation();
					Test->TestFalse(TEXT("Torso"), It->IsHeadHit(Hit));
					Hit.ImpactPoint.Z += 65;
					Test->TestTrue(TEXT("Head"), It->IsHeadHit(Hit));
					break;
				}
				Drums[0]->SetActorLocation(FVector(-4100, 3000, 60));
				Drums[1]->SetActorLocation(FVector(-4100, 3220, 60));
				Damage(Drums[0], 1);
				Key(EKeys::LeftShift, true);
				WaitUntil = Now + .1f;
			}
			else if (Step == 1)
			{
				Test->TestEqual(TEXT("Fuse pending"), Drums.Num(), 7);
				Test->TestEqual(TEXT("Sprint"), Hero->GetCharacterMovement()->MaxWalkSpeed, 850.f);
				Key(EKeys::RightMouseButton, true);
				WaitUntil = Now + 1.f;
			}
			else if (Step == 2)
			{
				Test->TestEqual(TEXT("Chain once"), Drums.Num(), 6);
				Test->TestEqual(TEXT("Aim cancels sprint"), Hero->GetCharacterMovement()->MaxWalkSpeed, 300.f);
				Test->TestTrue(TEXT("Aim"), FMath::IsNearlyEqual(Hero->GetFollowCamera()->FieldOfView, 62.f, .5f));
				Test->TestTrue(TEXT("Arm"), FMath::IsNearlyEqual(Hero->GetCameraBoom()->TargetArmLength, 155.f, .5f));
				Key(EKeys::LeftShift, false);
				Key(EKeys::RightMouseButton, false);
				Key(EKeys::LeftControl, true);
				WaitUntil = Now + .2f;
			}
			else if (Step == 3)
			{
				Key(EKeys::LeftControl, false);
				const float Before = Hero->GetHealth();
				Damage(Hero, 65);
				Test->TestEqual(TEXT("Roll immunity"), Hero->GetHealth(), Before);
				WaitUntil = Now + .22f;
			}
			else if (Step == 4)
			{
				const float Before = Hero->GetHealth();
				Damage(Hero, 65);
				Test->TestEqual(TEXT("Roll recovery"), Hero->GetHealth(), Before - 65.f);
				Damage(Hero, 1000);
				Test->TestTrue(TEXT("Defeat"), Hero->IsFinished());
				Previous = Hero;
				Key(EKeys::R, true);
				WaitUntil = 0;
			}
			else if (Step == 5)
			{
				if (Previous.Get() == Hero) return false;
				Key(EKeys::R, false);
				Test->TestEqual(TEXT("New barrels"), Drums.Num(), 8);
				Test->TestEqual(TEXT("New HP"), Hero->GetHealth(), 100.f);
				Test->TestEqual(TEXT("New wave"), Waves->WaveIndex, 1);
				Test->TestEqual(TEXT("New score"), Waves->Score, 0);
				// 后续测试保留敌人攻击，但隔离随机弹道对波次验收的影响。
				Hero->SetCanBeDamaged(false);
				Rifle = Cast<UStaticMeshComponent>(Hero->GetDefaultSubobjectByName(TEXT("Rifle")));
				if (!Test->TestNotNull(TEXT("Rifle component"), Rifle.Get())) return true;
				const FName Socket(TEXT("WeaponSocket"));
				const bool bSocket = Hero->GetMesh() && Hero->GetMesh()->DoesSocketExist(Socket);
				Test->TestTrue(TEXT("Rifle attachment"), bSocket ?
					(Rifle->GetAttachParent() == Hero->GetMesh() && Rifle->GetAttachSocketName() == Socket) :
					Rifle->GetAttachParent() == Hero->GetRootComponent());
				RifleRest = Rifle->GetRelativeTransform();
				Test->TestTrue(TEXT("Rifle rest pose"), RifleRest.GetRotation().IsIdentity() &&
					RifleRest.GetLocation().Equals(bSocket ? FVector::ZeroVector : FVector(56, 28, 37)));
				Key(EKeys::F, true);
				WaitUntil = Now + .1f;
			}
			else if (Step == 6)
			{
				Test->TestTrue(TEXT("Inspect"), Hero->IsInspecting());
				Key(EKeys::F, false);
				Key(EKeys::LeftMouseButton, true);
				WaitUntil = Now + .1f;
			}
			else
			{
				if (Step == 7)
				{
					Test->TestTrue(TEXT("Fire restores rifle pose"), Rifle.IsValid() && Rifle->GetRelativeTransform().Equals(RifleRest));
					++Step;
				}
				if (Hero->IsInspecting())
				{
					Test->AddError(TEXT("Firing did not interrupt inspection"));
					return true;
				}
				if (Hero->GetMagazine().ReloadUntil && !bReload)
				{
					bReload = true;
					Key(EKeys::LeftMouseButton, false);
				}
				if (Wave != Waves->WaveIndex)
				{
					Wave = Waves->WaveIndex;
					WaveStart = Now;
				}
				// 第二波留狙击手到最后，第三波优先清掉狙击手。
				AZeroStrafeEnemyBase* Sniper = nullptr;
				TArray<AZeroStrafeEnemyBase*> Others;
				for (TActorIterator<AZeroStrafeEnemyBase> It(World); It; ++It)
				{
					if (Wave == 1 && It->GetVelocity().Size2D() > 520) bRunning = true;
					if (Wave == 2 && !Niko.IsValid() && It->GetStats().WeaponRowName == TEXT("Enemy_NiKo_Deagle"))
					{
						Niko = *It;
					}
					if (It->IsA<AZeroStrafeBossBase>())
					{
						const bool bSlam = It->GetStats().WeaponRowName == TEXT("Enemy_Phoebe_Orb");
						if (It->GetActorLocation().X > 2000)
						{
							It->SetActorLocation(Hero->GetActorLocation() + (bSlam ? FVector(0, 400, 25) : FVector(-600, 0, 25)));
						}
						if (!bSlam && It->GetActorLocation().X < -4900) bEscaped = true;
					}
					if (It->GetStats().WeaponRowName == TEXT("Enemy_ZywOo_AWP")) Sniper = *It;
					else Others.Add(*It);
				}
				if (Wave == 2 && Niko.IsValid() && NikoStage < 3)
				{
					const FRotator Facing = (Hero->GetActorLocation() - Niko->GetActorLocation()).GetSafeNormal2D().Rotation();
					if (NikoStage == 0)
					{
						Niko->SetActorRotation(Facing + FRotator(0, 119.f, 0));
						Damage(Niko.Get(), 1);
						Test->TestEqual(TEXT("NiKo 119 deg no whiff"), Niko->GetPendingWhiffs(), 0);
						NikoStage = 1;
					}
					else if (NikoStage == 1)
					{
						Niko->SetActorRotation(Facing + FRotator(0, 121.f, 0));
						Damage(Niko.Get(), 1);
						const bool bTriggered = Niko->GetPendingWhiffs() == Niko->GetStats().BurstCount;
						Test->TestTrue(TEXT("NiKo 121 deg triggers whiff"), bTriggered);
						bBackHit = bTriggered;
						NikoStage = 2;
					}
					else if (NikoStage == 2 && Niko->IsWhiffStunned(Now))
					{
						Test->TestEqual(TEXT("NiKo whiff finished into stun"), Niko->GetPendingWhiffs(), 0);
						Niko->SetActorRotation(Facing + FRotator(0, 121.f, 0));
						Damage(Niko.Get(), 1);
						Test->TestEqual(TEXT("NiKo cooldown blocks re-whiff"), Niko->GetPendingWhiffs(), 0);
						Test->TestTrue(TEXT("NiKo cooldown active"), Niko->IsWhiffOnCooldown(Now));
						NikoStage = 3;
					}
				}
				if (Now - WaveStart < (Wave == 1 ? 1.f : Wave == 2 ? 3.4f : 5.2f)) return false;
				if (Wave == 2 && Niko.IsValid() && NikoStage < 3 && Now - WaveStart < 6.f) return false;
				if (Sniper && Waves->WaveIndex == 3)
				{
					Test->TestFalse(TEXT("First kill has no clutch"), Sniper->IsClutch());
					Damage(Sniper, 10000);
					++Killed;
					Sniper = nullptr;
				}
				for (auto* Enemy : Others)
				{
					if (Enemy->IsA<AZeroStrafeBossBase>()) ++Bosses;
					++Killed;
					Damage(Enemy, 10000);
				}
				if (Sniper)
				{
					Test->TestTrue(TEXT("Clutch enabled"), Sniper->IsClutch());
					Test->TestEqual(TEXT("Clutch speed"), Sniper->GetCharacterMovement()->MaxWalkSpeed, 600.f);
					Damage(Sniper, 10000);
					++Killed;
				}
				if (!Waves->bVictory) return false;
				Test->TestTrue(TEXT("Empty magazine reload"), bReload);
				Test->TestTrue(TEXT("Running fire"), bRunning);
				Test->TestTrue(TEXT("NiKo hit from behind"), bBackHit);
				Test->TestEqual(TEXT("NiKo state machine completed"), NikoStage, 3);
				Test->TestFalse(TEXT("Charge stayed in arena"), bEscaped);
				Test->TestEqual(TEXT("Refill"), Hero->GetMagazine().Loaded, 32);
				Test->TestEqual(TEXT("Reserve"), Hero->GetMagazine().Reserve, 224);
				Test->TestEqual(TEXT("Waves"), Waves->WaveIndex, 3);
				Test->TestEqual(TEXT("Enemies"), Killed, 24);
				Test->TestEqual(TEXT("Bosses"), Bosses, 2);
				Test->TestEqual(TEXT("Victory score"), Waves->Score, 5300);
				return true;
			}
			++Step;
			return false;
		}

	private:
		FAutomationTestBase* Test;
		const double Start = FPlatformTime::Seconds();
		TWeakObjectPtr<AZeroStrafeCharacter> Previous;
		TWeakObjectPtr<UStaticMeshComponent> Rifle;
		FTransform RifleRest;
		TWeakObjectPtr<AZeroStrafeEnemyBase> Niko;
		int32 NikoStage = 0;
		int32 Step = 0;
		int32 Killed = 0;
		int32 Bosses = 0;
		float WaitUntil = 0;
		bool bReload = false;
		bool bRunning = false;
		bool bBackHit = false;
		bool bEscaped = false;
		int32 Wave = 0;
		float WaveStart = 0;
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FZeroStrafeArenaTest, "ZeroStrafe.Arena.Playthrough",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ClientContext | EAutomationTestFlags::EngineFilter)

bool FZeroStrafeArenaTest::RunTest(const FString& Parameters)
{
	if (!AutomationOpenMap(TEXT("/Game/ZeroStrafe/Maps/Lvl_MVPArena"), true)) return false;
	ADD_LATENT_AUTOMATION_COMMAND(FArenaRun(this));
	return true;
}
#endif
