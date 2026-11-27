from django.core.exceptions import ValidationError
from django.db import transaction
from .models import Contract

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
            compensation_amount=gig.compensation_amount,
            currency=gig.currency,
            work_start_date=gig.work_start_date,
            submission_deadline=gig.submission_deadline,
            deliverables_snapshot=deliverables,
            terms_and_conditions=terms,
        )

        contract.full_clean()
        contract.save()

        return contract
