from decimal import Decimal, ROUND_HALF_UP

from django.core.exceptions import ValidationError
from django.db import transaction

from .models import Contract
from commissions.services import CommissionService
from notifications.services import NotificationService


class ContractService:
    @staticmethod
    @transaction.atomic
    def create_contract_for_application(application):

        # Only hired applications can have a contract.
        if application.status != "HIRED":
            raise ValidationError(
                "Contract can only be created for hired applications."
            )

        # Prevent duplicate contracts.
        if Contract.objects.filter(application=application).exists():
            raise ValidationError(
                "A contract already exists for this application."
            )

        gig = application.gig

        # Calculate student-level gross compensation.
        gross_amount = CommissionService.calculate_gross_per_student(
            gig
        )

        # Use the commission rate saved when the student applied.
        if application.commission_rate is None:
            raise ValidationError(
                "This application has no commission rate snapshot. "
                "A contract cannot be created."
            )

        commission_rate = application.commission_rate

        if commission_rate < Decimal("0.00") or commission_rate > Decimal("100.00"):
            raise ValidationError(
                "The application commission rate is invalid."
            )

        commission_amount = (
            gross_amount * commission_rate / Decimal("100")
        ).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

        net_amount = gross_amount - commission_amount

        # Snapshot GIG deliverables at contract creation time.
        deliverables = [
            {
                "title": item.title,
                "description": item.description,
                "quantity": item.quantity,
            }
            for item in gig.deliverables_list.all().order_by("sort_order")
        ]

        # Snapshot important contract terms.
        terms = "\n".join(
            value for value in [
                f"Payment Terms: {gig.payment_terms}" if gig.payment_terms else "",
                f"Revision Policy: {gig.revision_policy}" if gig.revision_policy else "",
                f"Cancellation Rules: {gig.cancellation_rules}" if gig.cancellation_rules else "",
            ]
            if value
        )

        contract = Contract(
            application=application,
            gig=gig,
            brand=gig.brand,
            student=application.student,
            title=gig.title,
            description=gig.description,
            compensation_amount=gross_amount,
            commission_rate=commission_rate,
            commission_amount=commission_amount,
            net_amount=net_amount,
            currency=gig.currency,
            work_start_date=gig.work_start_date,
            submission_deadline=gig.submission_deadline,
            deliverables_snapshot=deliverables,
            terms_and_conditions=terms,
        )

        contract.full_clean()
        contract.save()

        # Notify the student.
        NotificationService.create_notification(
            recipient=contract.student.user,
            notification_type="CONTRACT",
            title="Your Contract Is Ready",
            message=f"A contract has been created for your GIG: {contract.title}.",
            related_object_type="CONTRACT",
            related_object_id=contract.id,
        )

        # Notify the brand.
        NotificationService.create_notification(
            recipient=contract.brand.user,
            notification_type="CONTRACT",
            title="Contract Created Successfully",
            message=f"A contract has been created for your GIG: {contract.title}.",
            related_object_type="CONTRACT",
            related_object_id=contract.id,
        )

        return contract
