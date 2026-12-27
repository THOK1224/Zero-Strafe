/**
 *******************************************************************************
 * @file  ZeroStrafeInertializer.h
 * @brief 原生 C++ 五次多项式惯性混合器（David Bollo / UE5 Inertialization 数学模型）：
 *        无需 AnimBlueprint NodeData 即可在 FAnimInstanceProxy 中实现位置/旋转与速度连续的
 *        零过冲平滑过渡，支持瞬移自动清除。
 *******************************************************************************
 */
#pragma once

#include "CoreMinimal.h"
#include "BonePose.h"

struct FZeroStrafePoseInertializer
{
	void Request(float InDuration)
	{
		if (InDuration <= KINDA_SMALL_NUMBER || CurrPose.IsEmpty())
		{
			return;
		}
		if (bPending)
		{
			PendingDuration = FMath::Min(PendingDuration, InDuration);
		}
		else
		{
			bPending = true;
			PendingDuration = InDuration;
		}
	}

	void Reset()
	{
		bPending = false;
		bActive = false;
		Elapsed = 0.f;
		Duration = 0.f;
		PrevPose.Reset();
		CurrPose.Reset();
		BoneDiffs.Reset();
	}

	bool IsActive() const { return bActive; }

	void Apply(FCompactPose& InOutPose, float DeltaSeconds)
	{
		const int32 NumBones = InOutPose.GetNumBones();
		if (NumBones <= 0)
		{
			return;
		}

		if (CurrPose.Num() != NumBones)
		{
			Reset();
		}

		if (bPending)
		{
			bPending = false;
			if (CurrPose.Num() == NumBones)
			{
				InitDiffs(InOutPose, CurrPose, PrevPose.Num() == NumBones ? PrevPose : CurrPose, PrevDeltaTime);
				Duration = FMath::Max(PendingDuration, 0.02f);
				Elapsed = 0.f;
				bActive = true;
			}
		}

		if (bActive)
		{
			Elapsed += FMath::Max(DeltaSeconds, 0.f);
			if (Elapsed >= Duration || BoneDiffs.Num() != NumBones)
			{
				bActive = false;
			}
			else
			{
				for (int32 i = 0; i < NumBones; ++i)
				{
					const FBoneDiff& D = BoneDiffs[i];
					FTransform& TM = InOutPose[FCompactPoseBoneIndex(i)];
					if (D.TransMag > UE_KINDA_SMALL_NUMBER)
					{
						const float TVal = CalcInertialFloat(D.TransMag, D.TransSpeed, Elapsed, Duration);
						TM.AddToTranslation(D.TransDir * TVal);
					}
					if (D.RotAngle > UE_KINDA_SMALL_NUMBER)
					{
						const float RVal = CalcInertialFloat(D.RotAngle, D.RotSpeed, Elapsed, Duration);
						const FQuat OffsetQ(D.RotAxis, RVal);
						TM.SetRotation((OffsetQ * TM.GetRotation()).GetNormalized());
					}
				}
			}
		}

		if (CurrPose.Num() == NumBones)
		{
			Swap(PrevPose, CurrPose);
		}
		CurrPose.SetNumUninitialized(NumBones);
		for (int32 i = 0; i < NumBones; ++i)
		{
			CurrPose[i] = InOutPose[FCompactPoseBoneIndex(i)];
		}
		PrevDeltaTime = FMath::Clamp(DeltaSeconds, 0.f, 0.1f);
	}

private:
	struct FBoneDiff
	{
		FVector TransDir = FVector::ZeroVector;
		float TransMag = 0.f;
		float TransSpeed = 0.f;
		FVector RotAxis = FVector::UpVector;
		float RotAngle = 0.f;
		float RotSpeed = 0.f;
	};

	static float CalcInertialFloat(float x0, float v0, float t, float t1)
	{
		if (t < 0.f) t = 0.f;
		if (t >= t1 - 1.0e-5f) return 0.f;

		float Sign = 1.f;
		if (x0 < 0.f)
		{
			x0 = -x0;
			v0 = -v0;
			Sign = -1.f;
		}
		if (v0 > 0.f) v0 = 0.f;
		if (v0 < -UE_KINDA_SMALL_NUMBER)
		{
			t1 = FMath::Min(t1, -5.0f * x0 / v0);
		}
		if (t >= t1 - 1.0e-5f) return 0.f;

		const float t1_2 = t1 * t1;
		const float t1_3 = t1 * t1_2;
		const float t1_4 = t1 * t1_3;
		const float t1_5 = t1 * t1_4;

		const float a0 = (-8.0f * v0 * t1 - 20.0f * x0) / t1_2;
		const float A = -(a0 * t1_2 + 6.0f * v0 * t1 + 12.0f * x0) / (2.0f * t1_5);
		const float B = (3.0f * a0 * t1_2 + 16.0f * v0 * t1 + 30.0f * x0) / (2.0f * t1_4);
		const float C = -(3.0f * a0 * t1_2 + 12.0f * v0 * t1 + 20.0f * x0) / (2.0f * t1_3);

		const float t2 = t * t;
		const float t3 = t * t2;
		const float t4 = t * t3;
		const float t5 = t * t4;
		return Sign * (A * t5 + B * t4 + C * t3 + 0.5f * a0 * t2 + v0 * t + x0);
	}

	void InitDiffs(const FCompactPose& TargetPose, const TArray<FTransform>& P1, const TArray<FTransform>& P2, float Dt)
	{
		const int32 NumBones = TargetPose.GetNumBones();
		BoneDiffs.SetNum(NumBones);
		const bool bHasVel = Dt > UE_KINDA_SMALL_NUMBER;
		for (int32 i = 0; i < NumBones; ++i)
		{
			FBoneDiff& D = BoneDiffs[i];
			const FTransform& Dest = TargetPose[FCompactPoseBoneIndex(i)];
			const FTransform& Prev1 = P1[i];
			const FTransform& Prev2 = P2[i];

			const FVector T = Prev1.GetTranslation() - Dest.GetTranslation();
			D.TransMag = T.Size();
			if (D.TransMag > UE_KINDA_SMALL_NUMBER)
			{
				D.TransDir = T / D.TransMag;
				if (bHasVel)
				{
					const float PrevMag = FVector::DotProduct(Prev2.GetTranslation() - Dest.GetTranslation(), D.TransDir);
					D.TransSpeed = FMath::Clamp((D.TransMag - PrevMag) / Dt, -400.f, 400.f);
				}
				else
				{
					D.TransSpeed = 0.f;
				}
			}
			else
			{
				D.TransDir = FVector::ZeroVector;
				D.TransSpeed = 0.f;
			}

			const FQuat Q = (Prev1.GetRotation() * Dest.GetRotation().Inverse()).GetNormalized();
			Q.ToAxisAndAngle(D.RotAxis, D.RotAngle);
			D.RotAngle = FMath::UnwindRadians(D.RotAngle);
			if (D.RotAngle < 0.f)
			{
				D.RotAxis = -D.RotAxis;
				D.RotAngle = -D.RotAngle;
			}
			if (bHasVel && D.RotAngle > UE_KINDA_SMALL_NUMBER)
			{
				const FQuat PrevQ = (Prev2.GetRotation() * Dest.GetRotation().Inverse()).GetNormalized();
				const float PrevAngle = PrevQ.GetTwistAngle(D.RotAxis);
				D.RotSpeed = FMath::Clamp(FMath::UnwindRadians(D.RotAngle - PrevAngle) / Dt, -15.f, 15.f);
			}
			else
			{
				D.RotSpeed = 0.f;
			}
		}
	}

	bool bPending = false;
	bool bActive = false;
	float PendingDuration = 0.16f;
	float Elapsed = 0.f;
	float Duration = 0.16f;
	float PrevDeltaTime = 0.f;
	TArray<FTransform> PrevPose;
	TArray<FTransform> CurrPose;
	TArray<FBoneDiff> BoneDiffs;
};
