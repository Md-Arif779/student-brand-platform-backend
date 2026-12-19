
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone
from wallets.services import WalletService
from contracts.models import Contract
from submissions.models import WorkSubmission

from .models import Payout


class PayoutService:

    @staticmethod
    @transaction.atomic
    def create_payout(contract_id):
        try:
            contract = (
                Contract.objects
                .select_for_update()
                .select_related("student", "brand", "gig")
                .get(id=contract_id)
            )
        except Contract.DoesNotExist:
            raise ValidationError("Contract not found.")

        if contract.status != "COMPLETED":
            raise ValidationError(
                "Payout can only be created for completed contracts."
            )

        latest_submission = (
            WorkSubmission.objects
            .filter(contract=contract)
            .order_by("-version_number")
            .first()
        )

        if not latest_submission:
            raise ValidationError("No submission found for this contract.")

        if latest_submission.status != "APPROVED":
            raise ValidationError(
                "The latest submission must be approved before payout creation."
            )

        if contract.compensation_amount <= Decimal("0.00"):
            raise ValidationError(
                "Contract compensation must be greater than zero."
            )

        if Payout.objects.filter(contract=contract).exists():
            raise ValidationError(
                "A payout already exists for this contract."
            )

        try:
            # Nested atomic block allows handling a database uniqueness conflict.
            with transaction.atomic():
                payout = Payout.objects.create(
                    contract=contract,
                    student=contract.student,
                    gross_amount=contract.compensation_amount,
                    commission_rate=contract.commission_rate,
                    commission_amount=contract.commission_amount,
                    net_amount=contract.net_amount,
                    currency=contract.currency,
                    status="PENDING",
                )
        except IntegrityError:
            raise ValidationError(
                "A payout already exists for this contract."
            )

        return payout

    @staticmethod
    @transaction.atomic
    def approve_payout(payout_id, admin_user, admin_note=""):
        payout = Payout.objects.select_for_update().select_related(
            "student"
        ).get(id=payout_id)

        if payout.status != "PENDING":
            raise ValidationError(
                "Only pending payouts can be approved."
            )

        if payout.net_amount is None or payout.net_amount <= Decimal("0.00"):
            raise ValidationError(
                "Payout net amount must be greater than zero."
            )

        # Move student earning from pending to available balance.
        WalletService.release_pending_earning(
            student=payout.student,
            amount=payout.net_amount,
            reference=f"PAYOUT-{payout.id}",
            description=f"Approved payout #{payout.id}",
        )

        payout.status = "APPROVED"
        payout.reviewed_by = admin_user
        payout.reviewed_at = timezone.now()
        payout.admin_note = admin_note

        payout.save(
            update_fields=[
                "status",
                "reviewed_by",
                "reviewed_at",
                "admin_note",
                "updated_at",
            ]
        )

        return payout

    @staticmethod
    @transaction.atomic
    def reject_payout(payout_id, admin_user, admin_note):
        payout = Payout.objects.select_for_update().get(id=payout_id)

        if payout.status != "PENDING":
            raise ValidationError(
                "Only pending payouts can be rejected."
            )

        if not isinstance(admin_note, str) or not admin_note.strip():
            raise ValidationError("A rejection reason is required.")

        payout.status = "REJECTED"
        payout.reviewed_by = admin_user
        payout.reviewed_at = timezone.now()
        payout.admin_note = admin_note.strip()

        payout.save(
            update_fields=[
                "status",
                "reviewed_by",
                "reviewed_at",
                "admin_note",
                "updated_at",
            ]
        )

        return payout

    @staticmethod
    @transaction.atomic
    def mark_processing(payout_id):
        payout = Payout.objects.select_for_update().get(id=payout_id)

        if payout.status != "APPROVED":
            raise ValidationError(
                "Only approved payouts can enter processing."
            )

        payout.status = "PROCESSING"
        payout.processed_at = timezone.now()

        payout.save(
            update_fields=[
                "status",
                "processed_at",
                "updated_at",
            ]
        )

        return payout

    @staticmethod
    @transaction.atomic
    def complete_payout(
        payout_id,
        transaction_reference,
        payment_method,
        account_reference="",
    ):
        payout = (
            Payout.objects
            .select_for_update()
            .select_related("student")
            .get(id=payout_id)
        )

        if payout.status != "PROCESSING":
            raise ValidationError(
                "Only processing payouts can be completed."
            )

        if (
            not isinstance(transaction_reference, str)
            or not transaction_reference.strip()
        ):
            raise ValidationError(
                "A valid transaction reference is required."
            )

        transaction_reference = transaction_reference.strip()

        if len(transaction_reference) > 150:
            raise ValidationError(
                "Transaction reference cannot exceed 150 characters."
            )

        if payment_method not in dict(Payout.PAYMENT_METHOD_CHOICES):
            raise ValidationError("A valid payment method is required.")

        if not isinstance(account_reference, str):
            raise ValidationError("Account reference must be text.")

        account_reference = account_reference.strip()

        if len(account_reference) > 255:
            raise ValidationError(
                "Account reference cannot exceed 255 characters."
            )

        if Payout.objects.filter(
            transaction_reference=transaction_reference
        ).exclude(id=payout.id).exists():
            raise ValidationError(
                "This transaction reference is already in use."
            )

        if payout.net_amount is None or payout.net_amount <= Decimal("0.00"):
            raise ValidationError(
                "Payout net amount must be greater than zero."
            )

        WalletService.debit_available_for_payout(
            student=payout.student,
            amount=payout.net_amount,
            reference=f"PAYOUT-{payout.id}-COMPLETED",
            description=f"Completed payout #{payout.id}",
        )

        payout.status = "COMPLETED"
        payout.transaction_reference = transaction_reference
        payout.payment_method = payment_method
        payout.account_reference = account_reference
        payout.completed_at = timezone.now()

        payout.save(
            update_fields=[
                "status",
                "transaction_reference",
                "payment_method",
                "account_reference",
                "completed_at",
                "updated_at",
            ]
        )

        return payout

    @staticmethod
    @transaction.atomic
    def fail_payout(payout_id, admin_note=""):
        payout = Payout.objects.select_for_update().get(id=payout_id)

        if payout.status != "PROCESSING":
            raise ValidationError(
                "Only processing payouts can be marked as failed."
            )

        payout.status = "FAILED"
        payout.admin_note = admin_note.strip() if isinstance(admin_note, str) else ""

        payout.save(
            update_fields=[
                "status",
                "admin_note",
                "updated_at",
            ]
        )

        return payout
