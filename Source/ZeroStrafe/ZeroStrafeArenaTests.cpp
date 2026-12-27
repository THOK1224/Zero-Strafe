// PIE 集成检查：输入、油桶、失败重开和整局波次。伤害由测试直接施加。
#include "ZeroStrafeWaveManager.h"

#if WITH_DEV_AUTOMATION_TESTS
#include "ZeroStrafe.h"
#include "ZeroStrafeCharacter.h"
#include "ZeroStrafeBossBase.h"
#include "ZeroStrafeExplosiveBarrel.h"
#include "ZeroStrafeGaspDriverAnimInstance.h"
#include "ZeroStrafeHUD.h"
#include "ZeroStrafeLilyAnimInstance.h"
#include "ZeroStrafeStardustTracer.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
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
				if (auto* DriverMesh = Hero->GetLocomotionDriverMesh())
				{
					if (auto* DriverAnim = Cast<UZeroStrafeGaspDriverAnimInstance>(DriverMesh->GetAnimInstance()))
					{
						if (!DriverAnim->HasValidMatch() && Now < 2.5f) return false;
					}
				}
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
				WaitUntil = Now + .06f;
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
						const auto* Capsule = It->GetCapsuleComponent();
						if (bSlam && !bCheckedLift && Capsule->GetScaledCapsuleHalfHeight() > 180.f)
						{
							const auto* Body = Cast<UStaticMeshComponent>(It->GetDefaultSubobjectByName(TEXT("Body")));
							Test->TestTrue(TEXT("Airborne hitbox follows visible center and height"), Body &&
								Capsule->GetComponentLocation().Z > Hero->GetActorLocation().Z + 300 &&
								FMath::Abs(Body->Bounds.Origin.Z - Capsule->GetComponentLocation().Z) < 2 &&
								FMath::Abs(Body->Bounds.BoxExtent.Z - Capsule->GetScaledCapsuleHalfHeight()) < 2);
							bCheckedLift = true;
						}
						if (bSlam && bCheckedLift && Capsule->GetScaledCapsuleHalfHeight() <= 120.01f)
							bCheckedLanding = true;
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
				Test->TestTrue(TEXT("Slam capsule lifted and restored"), bCheckedLift && bCheckedLanding);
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
		bool bCheckedLift = false, bCheckedLanding = false;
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

namespace
{
	class FPolishAnimAndTracerRun : public IAutomationLatentCommand
	{
	public:
		explicit FPolishAnimAndTracerRun(FAutomationTestBase* InTest) : Test(InTest) {}

		bool Update() override
		{
			if (FPlatformTime::Seconds() - Start > 60.0)
			{
				Test->AddError(FString::Printf(TEXT("Polish test timeout at step %d"), Step));
				return true;
			}
			UWorld* World = AutomationCommon::GetAnyGameWorld();
			if (!World || !World->HasBegunPlay() || !World->GetMapName().Contains(TEXT("Lvl_MVPArena"))) return false;
			auto* Hero = Cast<AZeroStrafeCharacter>(UGameplayStatics::GetPlayerPawn(World, 0));
			auto* PC = UGameplayStatics::GetPlayerController(World, 0);
			if (!Hero || !PC || !PC->PlayerInput || !Hero->GetMesh()) return false;
			auto* Anim = Cast<UZeroStrafeLilyAnimInstance>(Hero->GetMesh()->GetAnimInstance());
			auto* Tracer = Hero->GetStardustTracer();
			if (!Anim || !Tracer)
			{
				Test->AddError(TEXT("Missing LilyAnimInstance or StardustTracer"));
				return true;
			}

			Hero->SetCanBeDamaged(false);
			Hero->GetMesh()->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
			auto CheckPose = [this, Mesh = Hero->GetMesh()](const TCHAR* State)
			{
				auto Bone = [Mesh](FName Name) { return Mesh->GetBoneTransform(Name, RTS_Component).GetLocation(); };
				const FVector Head = Bone(TEXT("頭")), Waist = Bone(TEXT("腰"));
				const FVector Left = Bone(TEXT("足首D_L")), Right = Bone(TEXT("足首D_R"));
				const FVector KneeL = Bone(TEXT("ひざD_L")), KneeR = Bone(TEXT("ひざD_R"));
				Test->TestTrue(FString::Printf(TEXT("%s knees bend forward"), State),
					KneeL.Y > (Bone(TEXT("足D_L")).Y + Left.Y) * .5 && KneeR.Y > (Bone(TEXT("足D_R")).Y + Right.Y) * .5);
				UE_LOG(LogZeroStrafe, Log, TEXT("Lily %s Head=%s Spine=%s Waist=%s Pelvis=%s Feet=(%s,%s) Hands=(%s,%s)"),
					State, *Head.ToString(), *Bone(TEXT("上半身1")).ToString(), *Waist.ToString(), *Bone(TEXT("下半身")).ToString(),
					*Left.ToString(), *Right.ToString(), *Bone(TEXT("手首_L")).ToString(), *Bone(TEXT("手首_R")).ToString());
				Test->TestTrue(FString::Printf(TEXT("%s upright"), State),
					FMath::IsWithinInclusive(Head.Z, 130., 155.) && FMath::IsWithinInclusive(Waist.Z, 80., 110.) &&
					FMath::IsWithinInclusive(Left.Z, 0., 30.) && FMath::IsWithinInclusive(Right.Z, 0., 30.) && Head.Z - Left.Z >= 110.);
				for (const FTransform& BoneTM : Mesh->GetComponentSpaceTransforms())
				{
					if (!BoneTM.GetScale3D().Equals(FVector::OneVector, 0.001))
					{
						Test->AddError(FString::Printf(TEXT("%s non-unit bone scale %s"), State, *BoneTM.GetScale3D().ToString()));
						break;
					}
				}
			};

			const float Now = World->GetTimeSeconds();
			auto Key = [PC](FKey Button, bool Press)
			{
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(Button, Press ? IE_Pressed : IE_Released, Press ? 1.f : 0.f));
			};
			auto MuzzleDirWorld = [Hero]() -> FVector
			{
				const FTransform SockTM = Hero->GetMesh()->GetSocketTransform(TEXT("WeaponSocket"), RTS_World);
				return SockTM.GetUnitAxis(EAxis::X).GetSafeNormal();
			};

			if (Step == 0)
			{
				if (Now < 0.25f || !Anim->IsGaspMotionMatchingActive()) return false;
				PC->SetControlRotation(FRotator(0.f, 0.f, 0.f));
				WaitUntil = Now + 0.6f;
				++Step;
				return false;
			}
			if (Step == 1)
			{
				if (Now < WaitUntil) return false;
				NeutralMuzzleZ = MuzzleDirWorld().Z;
				CheckPose(TEXT("Idle"));
				// 核查默认非战斗自由朝向与 GASP Motion Matching 激活状态
				UE_LOG(LogZeroStrafe, Log, TEXT("Polish GASP init: FreeOrient=%d GaspActive=%d Db=%s Anim=%s FootIK=(%.2f,%.2f)"),
					Hero->IsFreeOrientMode() ? 1 : 0,
					Anim->IsGaspMotionMatchingActive() ? 1 : 0,
					*Anim->GetActiveGaspDatabaseName().ToString(),
					*Anim->GetActiveGaspAnimName().ToString(),
					Anim->GetFootIKOffsetZ(true),
					Anim->GetFootIKOffsetZ(false));
				Test->TestTrue(TEXT("Default non-combat is FreeOrient mode"), Hero->IsFreeOrientMode());
				Test->TestTrue(TEXT("GASP Motion Matching active"), Anim->IsGaspMotionMatchingActive());
				Test->TestTrue(TEXT("GASP DB name non-empty"), !Anim->GetActiveGaspDatabaseName().IsNone());
				Test->TestTrue(TEXT("GASP Anim name non-empty"), !Anim->GetActiveGaspAnimName().IsNone());

				// 核查左手护木 IK 贴合距离（WeaponSocket 局部护木点 (25, -1.5, 1.5) vs 手首_L）
				const FTransform SockCS = Hero->GetMesh()->GetSocketTransform(TEXT("WeaponSocket"), RTS_Component);
				const FVector ForegripCS = SockCS.TransformPosition(FVector(25.0f, -1.5f, 1.5f));
				const FVector LeftHandCS = Hero->GetMesh()->GetBoneTransform(TEXT("手首_L"), RTS_Component).GetLocation();
				const float GripDist = FVector::Dist(ForegripCS, LeftHandCS);
				UE_LOG(LogZeroStrafe, Log, TEXT("Polish IK check: LeftHandIKAlpha=%.2f GripDist=%.2f cm NeutralMuzzleZ=%.3f"),
					Anim->GetLeftHandIKAlpha(), GripDist, NeutralMuzzleZ);
				Test->TestTrue(TEXT("LeftHandIK active in idle"), Anim->GetLeftHandIKAlpha() > 0.75f);
				Test->TestTrue(TEXT("Left hand reaches rifle foregrip (<= 4cm)"), GripDist <= 4.0f);

				// 抬头 +30 度并按住右键进入 CombatAim，检验切换战斗朝向与枪口实时上仰对准目标
				Key(EKeys::RightMouseButton, true);
				PC->SetControlRotation(FRotator(30.f, 0.f, 0.f));
				WaitUntil = Now + 0.30f;
				++Step;
				return false;
			}
			if (Step == 2)
			{
				if (Now < WaitUntil) return false;
				const float UpMuzzleZ = MuzzleDirWorld().Z;
				CheckPose(TEXT("CombatAim"));
				UE_LOG(LogZeroStrafe, Log, TEXT("Polish PitchUp: FreeOrient=%d AimPitch=%.1f CombatAim=%.2f UpMuzzleZ=%.3f (neutral=%.3f)"),
					Hero->IsFreeOrientMode() ? 1 : 0, Anim->GetAimPitchDeg(), Anim->GetCombatAimAlpha(), UpMuzzleZ, NeutralMuzzleZ);
				Test->TestFalse(TEXT("Aiming exits FreeOrient mode"), Hero->IsFreeOrientMode());
				Test->TestTrue(TEXT("AimPitch tracks +30 deg"), Anim->GetAimPitchDeg() > 22.f);
				Test->TestTrue(TEXT("CombatAim active when aiming"), Anim->GetCombatAimAlpha() > 0.75f);
				Test->TestTrue(TEXT("Muzzle pitches UP when looking up"), UpMuzzleZ > NeutralMuzzleZ + 0.25f);

				// 低头 -25 度
				PC->SetControlRotation(FRotator(-25.f, 0.f, 0.f));
				WaitUntil = Now + 0.30f;
				++Step;
				return false;
			}
			if (Step == 3)
			{
				if (Now < WaitUntil) return false;
				const float DownMuzzleZ = MuzzleDirWorld().Z;
				const FVector MuzzleWorld = Hero->GetMesh()->GetSocketTransform(TEXT("WeaponSocket"), RTS_World).TransformPosition(FVector(57.f, 0.f, 4.9f));
				const FVector ExpDir = (Hero->GetAimTargetWorld() - MuzzleWorld).GetSafeNormal();
				UE_LOG(LogZeroStrafe, Log, TEXT("Polish PitchDown: AimPitch=%.1f DownMuzzleZ=%.3f (neutral=%.3f ExpZ=%.3f Target=%s)"),
					Anim->GetAimPitchDeg(), DownMuzzleZ, NeutralMuzzleZ, ExpDir.Z, *Hero->GetAimTargetWorld().ToCompactString());
				Test->TestTrue(TEXT("AimPitch tracks -25 deg"), Anim->GetAimPitchDeg() < -18.f);
				Test->TestTrue(TEXT("Muzzle pitches DOWN when looking down"), DownMuzzleZ < NeutralMuzzleZ - 0.15f);
				Test->TestTrue(TEXT("Muzzle aligns closely with downward crosshair target"), FMath::Abs(DownMuzzleZ - ExpDir.Z) <= 0.08f);

				// 松开右键并归零俯仰，驱动自由朝向斜向疾跑，验证 ActorYaw 转向移动方向、GASP 命中与左手 IK
				Key(EKeys::RightMouseButton, false);
				PC->SetControlRotation(FRotator(0.f, 0.f, 0.f));
				PhaseBeforeMove = Anim->GetLocomotionPhase();
				MinFootY = 1e6f;
				MaxFootY = -1e6f;
				WaitUntil = Now + 0.65f;
				++Step;
				return false;
			}
			if (Step == 4)
			{
				Hero->DoMove(0.65f, 0.75f);
				PhaseDelta = FMath::Max(PhaseDelta, FMath::Abs(Anim->GetLocomotionPhase() - PhaseBeforeMove));
				const FVector FootLCS = Hero->GetMesh()->GetBoneTransform(TEXT("足首D_L"), RTS_Component).GetLocation();
				MinFootY = FMath::Min(MinFootY, FootLCS.Y);
				MaxFootY = FMath::Max(MaxFootY, FootLCS.Y);
				if (Now < WaitUntil) return false;
				if (!bStartedSprint)
				{
					CheckPose(TEXT("Run"));
					Key(EKeys::LeftShift, true);
					bStartedSprint = true;
					WaitUntil = Now + 0.65f;
					return false;
				}
				CheckPose(TEXT("Sprint"));
				Test->TestTrue(TEXT("Sprint input active"), Hero->IsSprinting());

				const float StrideSpanCm = MaxFootY - MinFootY;
				const float FreeYawDiff = FMath::Abs(FMath::FindDeltaAngleDegrees(0.f, Hero->GetActorRotation().Yaw));
				const FTransform SockCSRun = Hero->GetMesh()->GetSocketTransform(TEXT("WeaponSocket"), RTS_Component);
				const float RunGripDist = FVector::Dist(
					SockCSRun.TransformPosition(FVector(25.0f, -1.5f, 1.5f)),
					Hero->GetMesh()->GetBoneTransform(TEXT("手首_L"), RTS_Component).GetLocation());
				UE_LOG(LogZeroStrafe, Log, TEXT("Polish NormalRun: FreeOrient=%d FreeYawDiff=%.1f MoveW=%.2f CombatAim=%.2f IKAlpha=%.2f GripDist=%.2f StrideSpan=%.1f cm PhaseDelta=%.3f GaspDb=%s GaspAnim=%s"),
					Hero->IsFreeOrientMode() ? 1 : 0, FreeYawDiff,
					Anim->GetMoveWeight(), Anim->GetCombatAimAlpha(), Anim->GetLeftHandIKAlpha(), RunGripDist,
					StrideSpanCm, PhaseDelta,
					*Anim->GetActiveGaspDatabaseName().ToString(),
					*Anim->GetActiveGaspAnimName().ToString());
				Test->TestTrue(TEXT("FreeOrient active while sprinting"), Hero->IsFreeOrientMode());
				Test->TestTrue(TEXT("FreeOrient turns actor toward diagonal run (>= 15 deg)"), FreeYawDiff >= 15.f);
				Test->TestTrue(TEXT("MoveWeight ramps up while moving"), Anim->GetMoveWeight() > 0.85f);
				Test->TestTrue(TEXT("LocomotionPhase advances"), PhaseDelta > 0.05f);
				Test->TestTrue(TEXT("Leg D-bone stride active (>= 10 cm)"), StrideSpanCm >= 10.f);
				Test->TestTrue(TEXT("Normal run relaxes CombatAim"), Anim->GetCombatAimAlpha() < 0.25f);
				Test->TestTrue(TEXT("Normal run keeps left hand on foregrip"), Anim->GetLeftHandIKAlpha() > 0.75f);
				Test->TestTrue(TEXT("Run left hand reaches rifle foregrip (<= 4cm)"), RunGripDist <= 4.0f);

				// 松开移动键急停后校验速度衰减与左手 IK
				Key(EKeys::LeftShift, false);
				WaitUntil = Now + 0.35f;
				++Step;
				return false;
			}
			if (Step == 5)
			{
				if (Now < WaitUntil) return false;
				const float StopSpeed = Hero->GetVelocity().Size2D();
				CheckPose(TEXT("Stop"));
				const FTransform SockCSStop = Hero->GetMesh()->GetSocketTransform(TEXT("WeaponSocket"), RTS_Component);
				const float StopGripDist = FVector::Dist(
					SockCSStop.TransformPosition(FVector(25.0f, -1.5f, 1.5f)),
					Hero->GetMesh()->GetBoneTransform(TEXT("手首_L"), RTS_Component).GetLocation());
				UE_LOG(LogZeroStrafe, Log, TEXT("Polish StopCheck: StopSpeed=%.1f cm/s StopGripDist=%.2f cm"), StopSpeed, StopGripDist);
				Test->TestTrue(TEXT("Character decelerates after stop"), StopSpeed < 120.f);
				Test->TestTrue(TEXT("Stop keeps left hand on foregrip (<= 4cm)"), StopGripDist <= 4.0f);

				// 按下 G 开启无敌模式
				Key(EKeys::G, true);
				WaitUntil = Now + 0.04f;
				++Step;
				return false;
			}
			if (Step == 6)
			{
				if (Now < WaitUntil) return false;
				Key(EKeys::G, false);
				Hero->SetCanBeDamaged(true);
				const float HpBefore = Hero->GetHealth();
				UGameplayStatics::ApplyDamage(Hero, 50.f, PC, Hero, nullptr);
				Test->TestTrue(TEXT("G toggles GodMode ON"), Hero->IsGodMode());
				Test->TestEqual(TEXT("GodMode blocks damage"), Hero->GetHealth(), HpBefore);
				// 再次按 G 关闭无敌模式
				Key(EKeys::G, true);
				WaitUntil = Now + 0.04f;
				++Step;
				return false;
			}
			if (Step == 7)
			{
				if (Now < WaitUntil) return false;
				Key(EKeys::G, false);
				Test->TestFalse(TEXT("G toggles GodMode OFF"), Hero->IsGodMode());
				Hero->SetCanBeDamaged(false);

				// 开火验证：持续按住左键 0.25s 触发多发，验证战斗朝向回正到 ControllerYaw、枪口对准与星尘弹道池
				auto* Rifle = Cast<UStaticMeshComponent>(Hero->GetDefaultSubobjectByName(TEXT("Rifle")));
				RifleRest = Rifle ? Rifle->GetRelativeTransform() : FTransform::Identity;
				PeakRecoilKick = 0.f;
				Key(EKeys::LeftMouseButton, true);
				WaitUntil = Now + 0.25f;
				++Step;
				return false;
			}
			if (Step == 8)
			{
				PeakRecoilKick = FMath::Max(PeakRecoilKick, Anim->GetRecoilKickBackCm());
				if (Now < WaitUntil) return false;
				Key(EKeys::LeftMouseButton, false);
				auto* Rifle = Cast<UStaticMeshComponent>(Hero->GetDefaultSubobjectByName(TEXT("Rifle")));
				CheckPose(TEXT("Fire"));
				const FVector MuzzleDir = MuzzleDirWorld();
				const FVector MuzzleWorld = Hero->GetMesh()->GetSocketTransform(TEXT("WeaponSocket"), RTS_World).TransformPosition(FVector(57.f, 0.f, 4.9f));
				const FVector ExpectedDir = (Hero->GetAimTargetWorld() - MuzzleWorld).GetSafeNormal();
				const float AimAlignDot = FVector::DotProduct(MuzzleDir, ExpectedDir);
				const float CombatYawDiff = FMath::Abs(FMath::FindDeltaAngleDegrees(PC->GetControlRotation().Yaw, Hero->GetActorRotation().Yaw));
				UE_LOG(LogZeroStrafe, Log, TEXT("Polish Fire+Aim+Tracer: FreeOrient=%d CombatYawDiff=%.2f CombatAim=%.2f AimDot=%.3f Muzzle=(%.2f,%.2f,%.2f) Exp=(%.2f,%.2f,%.2f) PeakRecoil=%.2f cm Shots=%d ActiveBeams=%d ActiveStars=%d"),
					Hero->IsFreeOrientMode() ? 1 : 0, CombatYawDiff,
					Anim->GetCombatAimAlpha(), AimAlignDot, MuzzleDir.X, MuzzleDir.Y, MuzzleDir.Z, ExpectedDir.X, ExpectedDir.Y, ExpectedDir.Z,
					PeakRecoilKick, Tracer->GetTotalShotsSpawned(), Tracer->GetActiveTracerCount(), Tracer->GetActiveStarCount());
				Test->TestFalse(TEXT("Firing exits FreeOrient mode"), Hero->IsFreeOrientMode());
				Test->TestTrue(TEXT("Combat aim aligns actor yaw to controller (< 6 deg)"), CombatYawDiff < 6.f);
				Test->TestTrue(TEXT("Firing activates CombatAim"), Anim->GetCombatAimAlpha() > 0.70f);
				Test->TestTrue(TEXT("Muzzle aims closely at crosshair target (dot > 0.94)"), AimAlignDot > 0.94f);
				Test->TestTrue(TEXT("Recoil kickback triggered"), PeakRecoilKick > 0.5f);
				Test->TestTrue(TEXT("Rifle relative transform preserved on fire"), Rifle && Rifle->GetRelativeTransform().Equals(RifleRest));
				Test->TestTrue(TEXT("Stardust tracer spawned"), Tracer->GetTotalShotsSpawned() >= 1);
				Test->TestTrue(TEXT("Active beam in pool"), Tracer->GetActiveTracerCount() >= 1);
				Test->TestTrue(TEXT("Active micro-stars in pool"), Tracer->GetActiveStarCount() >= 4);
				Test->TestEqual(TEXT("Tracer pool capacity bounded"), Tracer->GetTracerPoolCapacity(), 12);
				Test->TestEqual(TEXT("Star pool capacity bounded"), Tracer->GetStarPoolCapacity(), 36);
				// 等待 > 0.85s 让弹道回收且战斗缓冲期退出恢复 FreeOrient
				WaitUntil = Now + 0.90f;
				++Step;
				return false;
			}
			if (Now < WaitUntil) return false;
			Test->TestTrue(TEXT("FreeOrient restored after combat buffer expires"), Hero->IsFreeOrientMode());
			Test->TestEqual(TEXT("All tracers expired"), Tracer->GetActiveTracerCount(), 0);
			Test->TestEqual(TEXT("All stars expired"), Tracer->GetActiveStarCount(), 0);
			Test->TestFalse(TEXT("Tracer component auto-sleeps when idle"), Tracer->IsComponentTickEnabled());
			return true;
		}

	private:
		FAutomationTestBase* Test;
		const double Start = FPlatformTime::Seconds();
		int32 Step = 0;
		float WaitUntil = 0.f;
		float NeutralMuzzleZ = 0.f;
		bool bStartedSprint = false;
		float PhaseBeforeMove = 0.f;
		float PhaseDelta = 0.f;
		float MinFootY = 0.f;
		float MaxFootY = 0.f;
		float PeakRecoilKick = 0.f;
		FTransform RifleRest;
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FZeroStrafePolishTest, "ZeroStrafe.Polish.AnimAndTracer",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ClientContext | EAutomationTestFlags::EngineFilter)

bool FZeroStrafePolishTest::RunTest(const FString& Parameters)
{
	if (!AutomationOpenMap(TEXT("/Game/ZeroStrafe/Maps/Lvl_MVPArena"), true)) return false;
	ADD_LATENT_AUTOMATION_COMMAND(FPolishAnimAndTracerRun(this));
	return true;
}
#endif
