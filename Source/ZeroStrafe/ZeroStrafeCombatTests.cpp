// 同一组边界用例支持 UE Automation 和本机 C++ 独立检查。
#include "ZeroStrafeCombat.h"

#if defined(ZEROSTRAFE_STANDALONE_TEST)
#include <cassert>
#include <cstdio>
#define ZS_CHECK(Expr) assert(Expr)
int main()
#elif WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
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
	return true;
#endif
}
#undef ZS_CHECK
#endif
