
from decimal import Decimal, ROUND_HALF_UP

from django.core.exceptions import ValidationError

from .models import CommissionSetting


class CommissionService:

    @staticmethod
    def calculate_gross_per_student(gig):
        amount = Decimal(str(gig.compensation_amount))

        if gig.compensation_type == "PER_STUDENT":
            gross_amount = amount

        elif gig.compensation_type == "TOTAL_BUDGET":
            if gig.required_students < 1:
                raise ValidationError(
                    "Required students must be at least 1."
                )

            gross_amount = (
                amount / Decimal(gig.required_students)
            ).quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP,
            )

        else:
            raise ValidationError(
                "Invalid GIG compensation type."
            )

        if gross_amount <= Decimal("0.00"):
            raise ValidationError(
                "Student gross compensation must be greater than zero."
            )

        return gross_amount

    @staticmethod
    def get_active_rate(gig):
        if gig is None:
            raise ValidationError(
                "A GIG is required to determine commission."
            )

        setting = CommissionSetting.objects.filter(
            gig=gig,
            is_active=True,
        ).first()

        if setting is None:
            raise ValidationError(
                "No active commission rate is configured for this GIG."
            )

        return setting

    @staticmethod
    def calculate_commission(gross_amount, gig):
        gross_amount = Decimal(str(gross_amount))

        if gross_amount <= Decimal("0.00"):
            raise ValidationError(
                "Gross earning must be greater than zero."
            )

        setting = CommissionService.get_active_rate(gig)

        commission_rate = setting.rate

        commission_amount = (
            gross_amount * commission_rate / Decimal("100")
        ).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

        net_amount = gross_amount - commission_amount

        return {
            "commission_setting": setting,
            "commission_rate": commission_rate,
            "gross_amount": gross_amount,
            "commission_amount": commission_amount,
            "net_amount": net_amount,
        }
