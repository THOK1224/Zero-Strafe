// 同一组边界用例支持 UE Automation 和本机 C++ 独立检查。
#include "ZeroStrafeCombat.h"

#if defined(ZEROSTRAFE_STANDALONE_TEST)
#include <cassert>
#include <cstdio>
#define ZS_CHECK(Expr) assert(Expr)
int main()
#elif WITH_DEV_AUTOMATION_TESTS
#include "ZeroStrafeCharacter.h"
#include "ZeroStrafeEnemyBase.h"
#include "ZeroStrafeGameMode.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"

namespace
{
	class FNikoRun : public IAutomationLatentCommand
	{
	public:
		explicit FNikoRun(FAutomationTestBase* InTest) : Test(InTest) {}
		bool Update() override
		{
			if (FPlatformTime::Seconds() - Start > 40.)
			{
				Test->AddError(TEXT("NiKo test timeout"));
				return true;
			}
			auto* World = AutomationCommon::GetAnyGameWorld();
			if (!World || !World->HasBegunPlay() || !World->GetMapName().Contains(TEXT("Lvl_MVPArena"))) return false;
			auto* Hero = Cast<AZeroStrafeCharacter>(UGameplayStatics::GetPlayerPawn(World, 0));
			if (!Hero || World->GetTimeSeconds() < .5f) return false;
			const float Now = World->GetTimeSeconds();
			auto HitAt = [&](float Degrees)
			{
				const FVector Aim = (Hero->GetActorLocation() - Niko->GetActorLocation()).GetSafeNormal2D();
				Niko->SetActorRotation(Aim.Rotation() + FRotator(0, Degrees, 0));
				UGameplayStatics::ApplyDamage(Niko.Get(), 1, nullptr, Hero, nullptr);
			};
			if (!Niko.IsValid())
			{
				Hero->SetCanBeDamaged(false);
				auto* Mode = World->GetAuthGameMode<AZeroStrafeGameMode>();
				const auto* Row = Mode && Mode->Enemies ? Mode->Enemies->FindRow<FZeroStrafeEnemyStatsRow>("NiKo", TEXT("Combat")) : nullptr;
				const auto* Gun = Row && Mode->Weapons ? Mode->Weapons->FindRow<FZeroStrafeWeaponStatsRow>(Row->WeaponRowName, TEXT("Combat")) : nullptr;
				if (!Test->TestNotNull(TEXT("NiKo weapon"), Gun)) return true;
				Niko = World->SpawnActor<AZeroStrafeEnemyBase>(Hero->GetActorLocation() + FVector(500,0,40), FRotator::ZeroRotator);
				if (!Test->TestTrue(TEXT("Spawn NiKo"), Niko.IsValid())) return true;
				Niko->InitializeEnemy("NiKo", *Row, *Gun, nullptr, Hero);
				HitAt(119);
				Test->TestEqual(TEXT("119 degrees"), Niko->GetPendingWhiffs(), 0);
				HitAt(121);
				Test->TestEqual(TEXT("121 degrees"), Niko->GetPendingWhiffs(), 3);
				return false;
			}
			if (Shots < 3)
			{
				if (Niko->GetPendingWhiffs() == 3 - Shots) return false;
				const auto Aim = (Hero->GetActorLocation() - Niko->GetActorLocation()).Rotation();
				const float Offset = FMath::FindDeltaAngleDegrees(Aim.Yaw, Niko->LastMissDirection.Rotation().Yaw);
				Test->TestTrue(TEXT("Alternating missed shot"), FMath::IsNearlyEqual(Offset, Shots == 1 ? -30.f : 30.f, 1.f));
				if (++Shots < 3) return false;
				LastShot = Now;
				Test->TestTrue(TEXT("Two second stun"), Niko->IsWhiffStunned(Now+1.95f) && !Niko->IsWhiffStunned(Now+2.05f));
			}
			if (Now < LastShot + 2.1f) return false;
			if (!bCheckedCooldown)
			{
				HitAt(121);
				Test->TestTrue(TEXT("Post-stun cooldown"), !Niko->IsWhiffStunned(Now) && Niko->IsWhiffOnCooldown(Now) && !Niko->GetPendingWhiffs());
				bCheckedCooldown = true;
			}
			if (Now < LastShot + 6.1f) return false;
			HitAt(121);
			Test->TestEqual(TEXT("Whiff rearmed"), Niko->GetPendingWhiffs(), 3);
			return true;
		}
	private:
		FAutomationTestBase* Test;
		TWeakObjectPtr<AZeroStrafeEnemyBase> Niko;
		double Start = FPlatformTime::Seconds();
		int32 Shots = 0;
		float LastShot = 0;
		bool bCheckedCooldown = false;
	};
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FZeroStrafeCombatTest, "ZeroStrafe.Combat.Rules",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
#define ZS_CHECK(Expr) TestTrue(TEXT(#Expr), !!(Expr))
bool FZeroStrafeCombatTest::RunTest(const FString& Parameters)
#endif

#if defined(ZEROSTRAFE_STANDALONE_TEST) || WITH_DEV_AUTOMATION_TESTS
{
	using namespace ZeroStrafe;
	ZS_CHECK(WalkingSpeed(true, false) > WalkingSpeed(false, false));
	ZS_CHECK(WalkingSpeed(true, true) == WalkingSpeed(false, true));
	ZS_CHECK(!Invulnerable(-.01f) && !Invulnerable(.049f));
	ZS_CHECK(Invulnerable(.05f) && Invulnerable(.2f) && Invulnerable(.35f));
	ZS_CHECK(!Invulnerable(.351f) && !Invulnerable(.4f) && RollDuration == .55f);

	FMagazine Rifle{32, 256};
	int LastFrame = 0;
	for (int Frame = 0; Frame < 200; ++Frame)
	{
		if (Rifle.Shoot(Frame / 60., 630, 1. / 60.)) LastFrame = Frame;
	}
	ZS_CHECK(LastFrame == 178 && !Rifle.Loaded);
	ZS_CHECK(Rifle.Reload(3.5, 32, 1.85f));
	ZS_CHECK(!Rifle.Reload(3.6, 32, 1.85f));
	Rifle.Update(5.349, 32);
	ZS_CHECK(!Rifle.Shoot(5.349, 630));
	Rifle.Update(Rifle.ReloadUntil, 32);
	ZS_CHECK(Rifle.Loaded == 32 && Rifle.Reserve == 224);
	Rifle = {15, 256};
	ZS_CHECK(Rifle.Reload(0, 32, 1.85f));
	ZS_CHECK(!Rifle.Shoot(.8, 630));
	Rifle.Update(1.85f, 32);
	ZS_CHECK(Rifle.Loaded == 32 && Rifle.Reserve == 239);
	Rifle = {1, 0};
	ZS_CHECK(Rifle.Shoot(0, 630) && !Rifle.Reload(0, 32, 1.85f));
	ZS_CHECK(!Rifle.Shoot(2, 630) && !Rifle.ReloadUntil);
	Rifle = {2, 5};
	ZS_CHECK(Rifle.Reload(1, 32, 1.85f));
	Rifle.Update(3, 32);
	ZS_CHECK(Rifle.Loaded == 7 && !Rifle.Reserve);

	ZS_CHECK(std::abs(BlastFraction(100) - .8f) < .0001f);
	ZS_CHECK(std::abs(BlastFraction(350) - .3f) < .0001f);
	ZS_CHECK(BlastFraction(500) == 0 && BlastFraction(700) == 0);
	ZS_CHECK(ChainDelay >= .15f && ChainDelay <= .25f);
	ZS_CHECK(!BackHit(-.48480962, 120) && !BackHit(-.5, 120) && BackHit(-.51503807, 120));
	ZS_CHECK(SniperPhase(1.199f, 1.2f, .2f) == ESniperPhase::Red);
	ZS_CHECK(SniperPhase(1.2f, 1.2f, .2f) == ESniperPhase::Flash);
	ZS_CHECK(SniperPhase(1.399f, 1.2f, .2f) == ESniperPhase::Flash);
	ZS_CHECK(SniperPhase(1.401f, 1.2f, .2f) == ESniperPhase::Shoot);
	ZS_CHECK(AttackInterval(33, true) * 2 == AttackInterval(33, false));
	ZS_CHECK(InShockwave(400, 650, 0) && !InShockwave(400, 650, 95) && !InShockwave(651, 650, 0));
#if defined(ZEROSTRAFE_STANDALONE_TEST)
	std::puts("ZeroStrafe.Combat.Rules PASS");
	return 0;
#else
	if (!AutomationOpenMap(TEXT("/Game/ZeroStrafe/Maps/Lvl_MVPArena"), true)) return false;
	ADD_LATENT_AUTOMATION_COMMAND(FNikoRun(this));
	return true;
#endif
}
#undef ZS_CHECK
#endif
