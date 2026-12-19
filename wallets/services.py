
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import Wallet, WalletTransaction, WithdrawalRequest


class WalletService:

    @staticmethod
    @transaction.atomic
    def get_or_create_wallet(student):
        wallet, _ = Wallet.objects.get_or_create(
            student=student,
            defaults={"currency": "BDT"},
        )
        return wallet

    @staticmethod
    @transaction.atomic
    def adjust_wallet(
        student,
        amount,
        action,
        reference,
        reason,
    ):
        amount = Decimal(str(amount))

        if amount <= 0:
            raise ValidationError(
                "Amount must be greater than zero."
            )

        if action not in ["CREDIT", "DEBIT"]:
            raise ValidationError(
                "Action must be CREDIT or DEBIT."
            )

        if not isinstance(reference, str) or not reference.strip():
            raise ValidationError(
                "A valid reference is required."
            )

        reference = reference.strip()

        if len(reference) > 100:
            raise ValidationError(
                "Reference cannot exceed 100 characters."
            )

        if not isinstance(reason, str) or not reason.strip():
            raise ValidationError(
                "Adjustment reason is required."
            )

        wallet = Wallet.objects.select_for_update().filter(
            student=student
        ).first()

        if not wallet:
            raise ValidationError(
                "Student wallet not found."
            )

        if WalletTransaction.objects.filter(
            reference=reference
        ).exists():
            raise ValidationError(
                "This adjustment transaction already exists."
            )

        if action == "CREDIT":
            wallet.available_balance += amount

        else:
            if wallet.available_balance < amount:
                raise ValidationError(
                    "Insufficient available wallet balance."
                )

            wallet.available_balance -= amount

        wallet.save(
            update_fields=[
                "available_balance",
                "updated_at",
            ]
        )

        WalletTransaction.objects.create(
            wallet=wallet,
            transaction_type=action,
            source="ADJUSTMENT",
            balance_type="AVAILABLE",
            amount=amount,
            balance_after=wallet.available_balance,
            reference=reference,
            description=reason.strip(),
        )

        return wallet

    @staticmethod
    @transaction.atomic
    def credit_pending_earning(student, amount, reference, description=""):
        amount = Decimal(str(amount))

        if amount <= 0:
            raise ValidationError("Amount must be greater than zero.")

        if not isinstance(reference, str) or not reference.strip():
            raise ValidationError("A valid reference is required.")

        if len(reference) > 100:
            raise ValidationError("Reference cannot exceed 100 characters.")

        wallet = WalletService.get_or_create_wallet(student)

        wallet = Wallet.objects.select_for_update().get(pk=wallet.pk)

        if WalletTransaction.objects.filter(reference=reference).exists():
            raise ValidationError("This wallet transaction already exists.")

        wallet.pending_balance += amount
        wallet.total_earned += amount

        wallet.save(
            update_fields=[
                "pending_balance",
                "total_earned",
                "updated_at",
            ]
        )

        WalletTransaction.objects.create(
            wallet=wallet,
            transaction_type="CREDIT",
            source="GIG_EARNING",
            balance_type="PENDING",
            amount=amount,
            balance_after=wallet.pending_balance,
            reference=reference,
            description=description,
        )

        return wallet

    @staticmethod
    @transaction.atomic
    def debit_available_for_payout(
        student,
        amount,
        reference,
        description="",
    ):
        amount = Decimal(str(amount))

        if amount <= 0:
            raise ValidationError("Amount must be greater than zero.")

        if not isinstance(reference, str) or not reference.strip():
            raise ValidationError("A valid reference is required.")

        reference = reference.strip()

        if len(reference) > 100:
            raise ValidationError("Reference cannot exceed 100 characters.")

        wallet = (
            Wallet.objects
            .select_for_update()
            .filter(student=student)
            .first()
        )

        if not wallet:
            raise ValidationError("Student wallet not found.")

        if WalletTransaction.objects.filter(reference=reference).exists():
            raise ValidationError(
                "This payout transaction has already been recorded."
            )

        if wallet.available_balance < amount:
            raise ValidationError(
                "Insufficient available wallet balance."
            )

        wallet.available_balance -= amount
        wallet.total_withdrawn += amount

        wallet.save(
            update_fields=[
                "available_balance",
                "total_withdrawn",
                "updated_at",
            ]
        )

        WalletTransaction.objects.create(
            wallet=wallet,
            transaction_type="DEBIT",
            source="WITHDRAWAL",
            balance_type="AVAILABLE",
            amount=amount,
            balance_after=wallet.available_balance,
            reference=reference,
            description=description,
        )

        return wallet

    @staticmethod
    @transaction.atomic
    def release_pending_earning(
        student,
        amount,
        reference,
        description="",
    ):
        amount = Decimal(str(amount))

        if amount <= 0:
            raise ValidationError("Amount must be greater than zero.")

        if not isinstance(reference, str) or not reference.strip():
            raise ValidationError("A valid reference is required.")

        pending_reference = f"{reference}-PENDING"
        available_reference = f"{reference}-AVAILABLE"

        if len(pending_reference) > 100 or len(available_reference) > 100:
            raise ValidationError("Reference is too long.")

        wallet = Wallet.objects.select_for_update().filter(
            student=student
        ).first()

        if not wallet:
            raise ValidationError("Wallet not found.")

        if WalletTransaction.objects.filter(
            reference__in=[
                pending_reference,
                available_reference,
            ]
        ).exists():
            raise ValidationError("This release transaction already exists.")

        if wallet.pending_balance < amount:
            raise ValidationError("Insufficient pending balance.")

        wallet.pending_balance -= amount
        wallet.available_balance += amount

        wallet.save(
            update_fields=[
                "pending_balance",
                "available_balance",
                "updated_at",
            ]
        )

        WalletTransaction.objects.create(
            wallet=wallet,
            transaction_type="DEBIT",
            source="GIG_EARNING",
            balance_type="PENDING",
            amount=amount,
            balance_after=wallet.pending_balance,
            reference=pending_reference,
            description=description,
        )

        WalletTransaction.objects.create(
            wallet=wallet,
            transaction_type="CREDIT",
            source="GIG_EARNING",
            balance_type="AVAILABLE",
            amount=amount,
            balance_after=wallet.available_balance,
            reference=available_reference,
            description=description,
        )

        return wallet

class WithdrawalService:

    @staticmethod
    @transaction.atomic
    def create_request(
        student,
        amount,
        payment_method,
        account_reference,
    ):
        amount = Decimal(str(amount))

        if amount <= 0:
            raise ValidationError(
                "Withdrawal amount must be greater than zero."
            )

        if payment_method not in ["BKASH", "NAGAD", "BANK"]:
            raise ValidationError(
                "Invalid withdrawal payment method."
            )

        if not account_reference or not account_reference.strip():
            raise ValidationError(
                "Payment account details are required."
            )

        if len(account_reference.strip()) > 255:
            raise ValidationError(
                "Payment account details cannot exceed 255 characters."
            )

        wallet = Wallet.objects.select_for_update().filter(
            student=student
        ).first()

        if not wallet:
            raise ValidationError("Student wallet not found.")

        if wallet.available_balance < amount:
            raise ValidationError(
                "Insufficient available wallet balance."
            )

        wallet.available_balance -= amount
        wallet.withdrawal_reserved_balance += amount

        wallet.save(
            update_fields=[
                "available_balance",
                "withdrawal_reserved_balance",
                "updated_at",
            ]
        )

        withdrawal = WithdrawalRequest.objects.create(
            student=student,
            amount=amount,
            currency=wallet.currency,
            payment_method=payment_method,
            account_reference=account_reference.strip(),
            status="PENDING",
        )

        WalletTransaction.objects.create(
            wallet=wallet,
            transaction_type="DEBIT",
            source="WITHDRAWAL",
            balance_type="AVAILABLE",
            amount=amount,
            balance_after=wallet.available_balance,
            reference=f"WITHDRAWAL-{withdrawal.id}-REQUEST-AVAILABLE",
            description="Amount reserved for withdrawal request.",
        )

        WalletTransaction.objects.create(
            wallet=wallet,
            transaction_type="CREDIT",
            source="WITHDRAWAL",
            balance_type="RESERVED",
            amount=amount,
            balance_after=wallet.withdrawal_reserved_balance,
            reference=f"WITHDRAWAL-{withdrawal.id}-REQUEST-RESERVED",
            description="Amount reserved for withdrawal request.",
        )

        return withdrawal

    @staticmethod
    @transaction.atomic
    def approve_request(withdrawal_id, admin_user, admin_note=""):
        withdrawal = WithdrawalRequest.objects.select_for_update().get(
            pk=withdrawal_id
        )

        if withdrawal.status != "PENDING":
            raise ValidationError(
                "Only pending withdrawal requests can be approved."
            )

        withdrawal.status = "APPROVED"
        withdrawal.reviewed_by = admin_user
        withdrawal.reviewed_at = timezone.now()
        withdrawal.admin_note = admin_note

        withdrawal.save(
            update_fields=[
                "status",
                "reviewed_by",
                "reviewed_at",
                "admin_note",
                "updated_at",
            ]
        )

        return withdrawal

    @staticmethod
    @transaction.atomic
    def reject_request(withdrawal_id, admin_user, admin_note):
        withdrawal = WithdrawalRequest.objects.select_for_update().get(
            pk=withdrawal_id
        )

        if withdrawal.status != "PENDING":
            raise ValidationError(
                "Only pending withdrawal requests can be rejected."
            )

        if not admin_note or not admin_note.strip():
            raise ValidationError("Rejection reason is required.")

        WithdrawalService._release_reserved_balance(
            withdrawal,
            reference=f"WITHDRAWAL-{withdrawal.id}-REJECTED",
            description=f"Withdrawal rejected: {admin_note.strip()}",
        )

        withdrawal.status = "REJECTED"
        withdrawal.reviewed_by = admin_user
        withdrawal.reviewed_at = timezone.now()
        withdrawal.admin_note = admin_note.strip()

        withdrawal.save(
            update_fields=[
                "status",
                "reviewed_by",
                "reviewed_at",
                "admin_note",
                "updated_at",
            ]
        )

        return withdrawal

    @staticmethod
    @transaction.atomic
    def mark_processing(withdrawal_id):
        withdrawal = WithdrawalRequest.objects.select_for_update().get(
            pk=withdrawal_id
        )

        if withdrawal.status != "APPROVED":
            raise ValidationError(
                "Only approved withdrawal requests can be processed."
            )

        withdrawal.status = "PROCESSING"
        withdrawal.processed_at = timezone.now()

        withdrawal.save(
            update_fields=[
                "status",
                "processed_at",
                "updated_at",
            ]
        )

        return withdrawal

    @staticmethod
    @transaction.atomic
    def complete_request(withdrawal_id, transaction_reference):
        withdrawal = WithdrawalRequest.objects.select_for_update().get(
            pk=withdrawal_id
        )

        if withdrawal.status != "PROCESSING":
            raise ValidationError(
                "Only processing withdrawal requests can be completed."
            )

        if not isinstance(transaction_reference, str):
            raise ValidationError("Valid transaction reference is required.")

        transaction_reference = transaction_reference.strip()

        if not transaction_reference or len(transaction_reference) > 150:
            raise ValidationError("Invalid transaction reference.")

        if WithdrawalRequest.objects.filter(
            transaction_reference=transaction_reference
        ).exclude(pk=withdrawal.id).exists():
            raise ValidationError(
                "This transaction reference is already used."
            )

        wallet = Wallet.objects.select_for_update().get(
            student=withdrawal.student
        )

        if wallet.withdrawal_reserved_balance < withdrawal.amount:
            raise ValidationError(
                "Insufficient reserved withdrawal balance."
            )

        wallet.withdrawal_reserved_balance -= withdrawal.amount
        wallet.total_withdrawn += withdrawal.amount

        wallet.save(
            update_fields=[
                "withdrawal_reserved_balance",
                "total_withdrawn",
                "updated_at",
            ]
        )

        WalletTransaction.objects.create(
            wallet=wallet,
            transaction_type="DEBIT",
            source="WITHDRAWAL",
            balance_type="RESERVED",
            amount=withdrawal.amount,
            balance_after=wallet.withdrawal_reserved_balance,
            reference=f"WITHDRAWAL-{withdrawal.id}-COMPLETED",
            description=f"Withdrawal completed. Transaction: {transaction_reference}",
        )

        withdrawal.status = "COMPLETED"
        withdrawal.transaction_reference = transaction_reference
        withdrawal.completed_at = timezone.now()

        withdrawal.save(
            update_fields=[
                "status",
                "transaction_reference",
                "completed_at",
                "updated_at",
            ]
        )

        return withdrawal

    @staticmethod
    @transaction.atomic
    def fail_request(withdrawal_id, admin_note):
        withdrawal = WithdrawalRequest.objects.select_for_update().get(
            pk=withdrawal_id
        )

        if withdrawal.status != "PROCESSING":
            raise ValidationError(
                "Only processing withdrawal requests can be marked failed."
            )

        if not admin_note or not admin_note.strip():
            raise ValidationError("Failure reason is required.")

        WithdrawalService._release_reserved_balance(
            withdrawal,
            reference=f"WITHDRAWAL-{withdrawal.id}-FAILED",
            description=f"Withdrawal failed: {admin_note.strip()}",
        )

        withdrawal.status = "FAILED"
        withdrawal.admin_note = admin_note.strip()

        withdrawal.save(
            update_fields=[
                "status",
                "admin_note",
                "updated_at",
            ]
        )

        return withdrawal

    @staticmethod
    def _release_reserved_balance(withdrawal, reference, description):
        wallet = Wallet.objects.select_for_update().get(
            student=withdrawal.student
        )

        if wallet.withdrawal_reserved_balance < withdrawal.amount:
            raise ValidationError(
                "Insufficient reserved withdrawal balance."
            )

        reserved_reference = f"{reference}-RESERVED"
        available_reference = f"{reference}-AVAILABLE"

        if len(reserved_reference) > 100 or len(available_reference) > 100:
            raise ValidationError("Transaction reference is too long.")

        wallet.withdrawal_reserved_balance -= withdrawal.amount
        wallet.available_balance += withdrawal.amount

        wallet.save(
            update_fields=[
                "withdrawal_reserved_balance",
                "available_balance",
                "updated_at",
            ]
        )

        WalletTransaction.objects.create(
            wallet=wallet,
            transaction_type="DEBIT",
            source="WITHDRAWAL",
            balance_type="RESERVED",
            amount=withdrawal.amount,
            balance_after=wallet.withdrawal_reserved_balance,
            reference=reserved_reference,
            description=description,
        )

        WalletTransaction.objects.create(
            wallet=wallet,
            transaction_type="CREDIT",
            source="WITHDRAWAL",
            balance_type="AVAILABLE",
            amount=withdrawal.amount,
            balance_after=wallet.available_balance,
            reference=available_reference,
            description=description,
        )