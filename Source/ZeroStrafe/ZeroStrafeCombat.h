// 战斗计时均以游戏秒计。纯数值规则可脱离 World 做边界测试。
#pragma once

#include <cmath>

namespace ZeroStrafe
{
	constexpr float RollDuration = .55f;
	constexpr float ChainDelay = .2f;
	constexpr float BlastRadius = 500.f;

	inline bool Invulnerable(float RollAge)
	{
		return RollAge >= .05f && RollAge <= .35f;
	}

	inline float WalkingSpeed(bool Sprint, bool Aim)
	{
		return Aim ? 300.f : Sprint ? 850.f : 500.f;
	}

	inline float BlastFraction(float Distance)
	{
		return Distance < BlastRadius ? 1.f - Distance / BlastRadius : 0.f;
	}

	inline bool BackHit(double Dot, float Angle)
	{
		return Dot < std::cos(Angle * 0.017453292519943295) - 1.e-7;
	}

	inline float AttackInterval(float RPM, bool Clutch)
	{
		return (Clutch ? 30.f : 60.f) / RPM;
	}

	inline bool InShockwave(float Distance, float Front, float FootHeight)
	{
		return Distance <= Front && std::abs(FootHeight) < 55.f;
	}

	enum class ESniperPhase { Red, Flash, Shoot };

	inline ESniperPhase SniperPhase(float Age, float Warning, float Flash)
	{
		if (Age < Warning) return ESniperPhase::Red;
		return Age < Warning + Flash ? ESniperPhase::Flash : ESniperPhase::Shoot;
	}

	struct FMagazine
	{
		int Loaded = 0;
		int Reserve = 0;
		double ReadyAt = 0;
		double ReloadUntil = 0;

		bool Reload(double Now, int Size, float Duration)
		{
			if (ReloadUntil || Loaded == Size || !Reserve) return false;
			ReloadUntil = Now + Duration;
			return true;
		}

		void Update(double Now, int Size)
		{
			if (!ReloadUntil || Now < ReloadUntil) return;
			const int Transfer = Reserve < Size - Loaded ? Reserve : Size - Loaded;
			Loaded += Transfer;
			Reserve -= Transfer;
			ReloadUntil = 0;
		}

		bool Shoot(double Now, float RPM, double FrameSeconds = 0)
		{
			if (ReloadUntil || Now < ReadyAt || !Loaded) return false;
			--Loaded;
			// 持续开火只补偿本帧误差，不能积攒停火期间的射速。
			const double Start = ReadyAt > 0 && Now - ReadyAt <= FrameSeconds ? ReadyAt : Now;
			ReadyAt = Start + 60.0 / RPM;
			return true;
		}
	};
}
