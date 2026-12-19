
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Max
from django.utils import timezone
from contracts.models import Contract
from .models import WorkSubmission, SubmissionAttachment
from notifications.services import NotificationService
from wallets.services import WalletService

class WorkSubmissionService:

    @staticmethod
    @transaction.atomic
    def create_submission(user, contract_id, description, files=None):

        # Find the contract and lock it during submission creation.
        contract = Contract.objects.select_for_update().filter(
            id=contract_id
        ).first()

        if not contract:
            raise ValidationError("Contract not found.")

        # Only the assigned student can submit work.
        if contract.student.user_id != user.id:
            raise ValidationError(
                "You are not authorized to submit work for this contract."
            )

        # Only active contracts accept submissions.
        if contract.status != "ACTIVE":
            raise ValidationError(
                "Submissions are allowed only for active contracts."
            )
        # Submissions are not allowed after the deadline.
        if timezone.localdate() > contract.submission_deadline:
            raise ValidationError(
                "Submission deadline has passed."
            )

        # Check whether the previous submission requires revision.
        latest_submission = (
            WorkSubmission.objects.filter(contract=contract)
            .order_by("-version_number")
            .first()
        )

        if latest_submission and latest_submission.status not in [
            "REVISION_REQUESTED"
        ]:
            raise ValidationError(
                "A new submission is not allowed at this stage."
            )

        # Generate the next version number.
        version_number = (
            WorkSubmission.objects.filter(contract=contract)
            .aggregate(max_version=Max("version_number"))["max_version"] or 0
        ) + 1

        submission = WorkSubmission.objects.create(
            contract=contract,
            submitted_by=user,
            version_number=version_number,
            description=description,
        )

        # Save uploaded attachments.
        for uploaded_file in files or []:
            SubmissionAttachment.objects.create(
                submission=submission,
                file=uploaded_file,
                file_name=uploaded_file.name,
            )

        NotificationService.create_notification(
            recipient=contract.brand.user,
            notification_type="SUBMISSION",
            title="New Work Submission",
            message=f"A student has submitted work for your GIG: {contract.title}.",
            related_object_type="WORK_SUBMISSION",
            related_object_id=submission.id,
        )

        return submission

    
    @staticmethod
    @transaction.atomic
    def review_submission(user, submission_id, decision, review_note=""):

        submission = (
            WorkSubmission.objects.select_for_update()
            .select_related("contract", "contract__brand")
            .filter(id=submission_id)
            .first()
        )

        if not submission:
            raise ValidationError("Submission not found.")

        contract = submission.contract

        # Only the assigned brand can review the submission.
        if contract.brand.user_id != user.id:
            raise ValidationError(
                "You are not authorized to review this submission."
            )

        if contract.status != "ACTIVE":
            raise ValidationError(
                "Only active contracts can be reviewed."
            )

        if submission.status != "SUBMITTED":
            raise ValidationError(
                "This submission has already been reviewed."
            )
        # Only one revision is allowed.
        if decision == "REQUEST_REVISION" and submission.version_number >= 2:
            raise ValidationError(
                "Revision is not allowed after the second submission."
            )

        if decision == "REQUEST_REVISION":

            if not review_note.strip():
                raise ValidationError(
                    "Review note is required when requesting revision."
                )

            submission.status = "REVISION_REQUESTED"

        elif decision == "APPROVE":

            submission.status = "APPROVED"

            contract.status = "COMPLETED"
            contract.completed_at = timezone.now()
            contract.save(
                update_fields=["status", "completed_at", "updated_at"]
            )

            if contract.net_amount is None or contract.net_amount <= 0:
                raise ValidationError(
                    "Contract net amount must be greater than zero."
                )

            WalletService.credit_pending_earning(
                student=contract.student,
                amount=contract.net_amount,
                reference=f"GIG-EARNING-CONTRACT-{contract.id}",
                description=f"GIG earning for contract #{contract.id}",
            )

        else:
            raise ValidationError(
                "Invalid review decision."
            )

        submission.review_note = review_note
        submission.reviewed_by = user
        submission.reviewed_at = timezone.now()

        submission.save(
            update_fields=[
                "status",
                "review_note",
                "reviewed_by",
                "reviewed_at",
                "updated_at",
            ]
        )

        if decision == "REQUEST_REVISION":
            NotificationService.create_notification(
                recipient=contract.student.user,
                notification_type="REVISION",
                title="Revision Requested",
                message=f"Your submission for '{contract.title}' requires revision. Review note: {review_note}",
                related_object_type="WORK_SUBMISSION",
                related_object_id=submission.id,
            )

        elif decision == "APPROVE":
            NotificationService.create_notification(
                recipient=contract.student.user,
                notification_type="APPROVAL",
                title="Work Submission Approved",
                message=f"Your work for '{contract.title}' has been approved. Your contract is now completed.",
                related_object_type="WORK_SUBMISSION",
                related_object_id=submission.id,
            )

            NotificationService.create_notification(
                recipient=contract.brand.user,
                notification_type="COMPLETION",
                title="Contract Completed",
                message=f"The contract for '{contract.title}' has been completed successfully.",
                related_object_type="CONTRACT",
                related_object_id=contract.id,
            )

        return submission

