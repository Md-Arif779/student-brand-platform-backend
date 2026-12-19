from decimal import Decimal, InvalidOperation
import hashlib
import hmac
from datetime import timedelta
import requests
from django.conf import settings
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from packages.models import Subscription
from packages.services import SubscriptionService
from gigs.services import GigService
from gigs.models import Gig, GigModerationHistory
from .models import Payment, Refund
from django.db.models import Sum
class PaymentService:
    # ---------------------------------------------------------
    # 1. Create Membership Payment
    # ---------------------------------------------------------
    @staticmethod
    @transaction.atomic
    def create_membership_payment(subscription, brand):

        subscription = (
            Subscription.objects
            .select_for_update()
            .select_related("package", "brand")
            .get(pk=subscription.pk)
        )

        if subscription.brand_id != brand.id:
            raise ValidationError(
                "You cannot pay for another brand's subscription."
            )

        if subscription.status != "PENDING":
            raise ValidationError(
                "Only pending subscriptions can be paid."
            )

        if Payment.objects.filter(
            subscription=subscription,
            status="SUCCESS",
        ).exists():
            raise ValidationError(
                "This subscription has already been paid."
            )

        existing_payment = Payment.objects.filter(
            subscription=subscription,
            status="PENDING",
        ).first()

        if existing_payment:
            return existing_payment

        amount = subscription.package.price

        if amount <= 0:
            raise ValidationError(
                "Invalid membership payment amount."
            )

        return Payment.objects.create(
            payment_type="MEMBERSHIP",
            subscription=subscription,
            amount=amount,
            currency="BDT",
        )


    @staticmethod
    def verify_sslcommerz_ipn_signature(ipn_data):

        verify_sign = ipn_data.get("verify_sign")
        verify_key = ipn_data.get("verify_key")

        if not verify_sign or not verify_key:
            return False

        keys = [
            key.strip()
            for key in verify_key.split(",")
        ]

        if not keys or len(keys) != len(set(keys)):
            return False

        if "store_passwd" in keys:
            return False

        data = {}

        for key in keys:

            value = ipn_data.get(key)

            if value is None:
                return False

            data[key] = str(value)

        store_password_hash = hashlib.md5(
            settings.SSLCOMMERZ_STORE_PASSWORD.encode()
        ).hexdigest()

        data["store_passwd"] = store_password_hash

        hash_string = "&".join(
            f"{key}={data[key]}"
            for key in sorted(data.keys())
        )

        calculated_signature = hashlib.md5(
            hash_string.encode()
        ).hexdigest()

        return hmac.compare_digest(
            calculated_signature,
            str(verify_sign),
        )

    # ---------------------------------------------------------
    # 2. Create GIG Funding Payment
    # ---------------------------------------------------------
    @staticmethod
    @transaction.atomic
    def create_gig_funding_payment(gig, brand):

        gig = (
            Gig.objects
            .select_for_update()
            .get(pk=gig.pk)
        )

        if gig.brand_id != brand.id:
            raise ValidationError(
                "You cannot fund another brand's GIG."
            )

        if gig.status != "DRAFT":
            raise ValidationError(
                "Only draft GIGs can be funded."
            )

        if Payment.objects.filter(
            gig=gig,
            status="SUCCESS",
        ).exists():
            raise ValidationError(
                "This GIG has already been funded."
            )

        existing_payment = Payment.objects.filter(
            gig=gig,
            status="PENDING",
        ).first()

        if existing_payment:
            return existing_payment

        if gig.compensation_type == "PER_STUDENT":

            amount = (
                gig.compensation_amount * gig.required_students
            )

        elif gig.compensation_type == "TOTAL_BUDGET":

            amount = gig.compensation_amount

        else:
            raise ValidationError(
                "Invalid GIG compensation type."
            )

        if amount <= 0:
            raise ValidationError(
                "Invalid GIG funding amount."
            )

        return Payment.objects.create(
            payment_type="GIG_FUNDING",
            gig=gig,
            amount=amount,
            currency=gig.currency or "BDT",
        )


    # ---------------------------------------------------------
    # 3. Create SSLCommerz Checkout Session
    # ---------------------------------------------------------

    
    @staticmethod
    def create_gateway_session(payment):

        payment = (
            Payment.objects
            .select_related(
                "subscription__brand__user",
                "gig__brand__user",
            )
            .get(pk=payment.pk)
        )

        if payment.status != "PENDING":
            raise ValidationError(
                "Only pending payments can start checkout."
            )

        timeout_minutes = settings.SSLCOMMERZ_SESSION_TIMEOUT_MINUTES

        if timeout_minutes <= 0:
            raise ValidationError(
                "SSLCommerz session timeout must be greater than zero."
            )

        # Reuse only a session that has not expired.
        if (
            payment.gateway_page_url
            and payment.session_key
            and payment.session_expires_at
            and payment.session_expires_at > timezone.now()
        ):
            return payment

        if payment.currency != "BDT":
            raise ValidationError(
                "Only BDT payments are currently supported."
            )

        if (
            payment.amount < Decimal("10.00")
            or payment.amount > Decimal("500000.00")
        ):
            raise ValidationError(
                "Payment amount must be between 10 and 500000 BDT."
            )

        backend_url = settings.BACKEND_PUBLIC_URL.rstrip("/")

        if not backend_url.startswith("https://"):
            raise ValidationError(
                "A public HTTPS backend URL is required for payment callbacks."
            )

        if settings.SSLCOMMERZ_IS_SANDBOX:
            api_url = (
                "https://sandbox.sslcommerz.com/"
                "gwprocess/v4/api.php"
            )
        else:
            api_url = (
                "https://securepay.sslcommerz.com/"
                "gwprocess/v4/api.php"
            )

        if payment.subscription_id:
            brand = payment.subscription.brand
        else:
            brand = payment.gig.brand

        callback_base = (
            f"{backend_url}/api/v1/payments/callback"
        )

        payload = {
            "store_id": settings.SSLCOMMERZ_STORE_ID,
            "store_passwd": settings.SSLCOMMERZ_STORE_PASSWORD,
            "total_amount": str(payment.amount),
            "currency": payment.currency,
            "tran_id": payment.tran_id,
            "product_category": "Digital Service",

            "success_url": f"{callback_base}/success/",
            "fail_url": f"{callback_base}/fail/",
            "cancel_url": f"{callback_base}/cancel/",
            "ipn_url": f"{callback_base}/ipn/",

            "cus_name": brand.company_name,
            "cus_email": brand.user.email,
            "cus_phone": brand.user.phone,
            "shipping_method": "NO",
            "product_name": payment.gig.title if payment.gig else "Membership Subscription",
            "product_profile": "non-physical-goods",
            "cus_add1": "Dhaka",
            "cus_city": "Dhaka",
            "cus_country": "Bangladesh",
        }

        # Call SSLCommerz outside database transaction.
        try:
            response = requests.post(
                api_url,
                data=payload,
                timeout=30,
            )

            response.raise_for_status()
            gateway_data = response.json()

        except requests.RequestException:
            raise ValidationError(
                "Could not connect to SSLCommerz."
            )

        except ValueError:
            raise ValidationError(
                "Invalid response received from SSLCommerz."
            )

        gateway_page_url = gateway_data.get("GatewayPageURL")
        session_key = gateway_data.get("sessionkey")

        if (
            gateway_data.get("status") != "SUCCESS"
            or not gateway_page_url
            or not session_key
        ):
            raise ValidationError(
                gateway_data.get(
                    "failedreason",
                    "SSLCommerz session creation failed.",
                )
            )

        with transaction.atomic():

            locked_payment = (
                Payment.objects
                .select_for_update()
                .get(pk=payment.pk)
            )

            if locked_payment.status != "PENDING":
                raise ValidationError(
                    "Payment status changed while creating checkout."
                )

            # Reuse a valid session saved by another request.
            if (
                locked_payment.gateway_page_url
                and locked_payment.session_key
                and locked_payment.session_expires_at
                and locked_payment.session_expires_at > timezone.now()
            ):
                return locked_payment

            locked_payment.gateway_page_url = gateway_page_url
            locked_payment.session_key = session_key
            locked_payment.session_expires_at = (
                timezone.now()
                + timedelta(minutes=timeout_minutes)
            )

            locked_payment.save(
                update_fields=[
                    "gateway_page_url",
                    "session_key",
                    "session_expires_at",
                    "updated_at",
                ]
            )

            return locked_payment


    # ---------------------------------------------------------
    # Query Transaction Status by Transaction ID
    # ---------------------------------------------------------

    
    @staticmethod
    def fetch_gateway_transaction_status(tran_id):

        if not tran_id:
            raise ValidationError(
                "Transaction ID is required."
            )

        if settings.SSLCOMMERZ_IS_SANDBOX:
            query_url = (
                "https://sandbox.sslcommerz.com/"
                "validator/api/merchantTransIDvalidationAPI.php"
            )
        else:
            query_url = (
                "https://securepay.sslcommerz.com/"
                "validator/api/merchantTransIDvalidationAPI.php"
            )

        params = {
            "tran_id": tran_id,
            "store_id": settings.SSLCOMMERZ_STORE_ID,
            "store_passwd": settings.SSLCOMMERZ_STORE_PASSWORD,
            "v": "1",
            "format": "json",
        }

        try:
            response = requests.get(
                query_url,
                params=params,
                timeout=30,
            )

            response.raise_for_status()
            gateway_data = response.json()

        except requests.RequestException:
            raise ValidationError(
                "Could not connect to SSLCommerz transaction query API."
            )

        except ValueError:
            raise ValidationError(
                "Invalid response from SSLCommerz transaction query API."
            )

        if gateway_data.get("APIConnect") != "DONE":
            raise ValidationError(
                "SSLCommerz transaction query authentication failed."
            )

        transactions = gateway_data.get("element", [])

        if not isinstance(transactions, list):
            raise ValidationError(
                "Invalid transaction data received from SSLCommerz."
            )

        matching_transactions = [
            item for item in transactions
            if isinstance(item, dict)
            and item.get("tran_id") == tran_id
        ]

        if not matching_transactions:
            raise ValidationError(
                "No matching transaction found at SSLCommerz."
            )

        return matching_transactions

    
    # ---------------------------------------------------------
    # Find and Validate a Transaction Query Result
    # ---------------------------------------------------------

    
    
    @staticmethod
    def get_matching_gateway_transaction(payment, transactions):

        if not isinstance(transactions, list):
            raise ValidationError(
                "Invalid SSLCommerz transaction list."
            )

        matching_transactions = [
            item for item in transactions
            if isinstance(item, dict)
            and item.get("tran_id") == payment.tran_id
        ]

        if not matching_transactions:
            raise ValidationError(
                "No matching transaction found."
            )

        # Prefer a verified successful transaction.
        successful = [
            item for item in matching_transactions
            if str(item.get("status", "")).upper()
            in ["VALID", "VALIDATED"]
        ]

        pending = [
            item for item in matching_transactions
            if str(item.get("status", "")).upper() == "PENDING"
        ]

        failed = [
            item for item in matching_transactions
            if str(item.get("status", "")).upper() == "FAILED"
        ]

        # Successful result takes priority.
        if successful:
            candidates = successful

        elif pending:
            candidates = pending

        elif failed:
            candidates = failed

        else:
            raise ValidationError(
                "No recognized transaction status found."
            )

        item = candidates[0]

        try:
            gateway_amount = Decimal(
                str(item.get("amount"))
            )
        except (InvalidOperation, TypeError, ValueError):
            raise ValidationError(
                "Invalid amount in transaction query."
            )

        if not gateway_amount.is_finite():
            raise ValidationError(
                "Invalid transaction amount."
            )

        if gateway_amount != Decimal(str(payment.amount)):
            raise ValidationError(
                "Transaction amount mismatch."
            )

        if item.get("currency_type") != payment.currency:
            raise ValidationError(
                "Transaction currency mismatch."
            )

        return item



    # ---------------------------------------------------------
    # Reconcile Failed / Pending / Successful Transactions
    # ---------------------------------------------------------
    @staticmethod
    def reconcile_gateway_callback(payment_id):

        payment = Payment.objects.get(pk=payment_id)

        # Already successful: never process again.
        if payment.status == "SUCCESS":
            return payment

        # Only these statuses can be reconciled.
        if payment.status not in [
            "PENDING",
            "FAILED",
            "CANCELLED",
        ]:
            return payment

        transactions = (
            PaymentService.fetch_gateway_transaction_status(
                payment.tran_id
            )
        )

        gateway_transaction = (
            PaymentService.get_matching_gateway_transaction(
                payment,
                transactions,
            )
        )

        gateway_status = str(
            gateway_transaction.get("status", "")
        ).upper()

        # Successful transaction:
        # Verify again using SSLCommerz Validation API.
        if gateway_status in ["VALID", "VALIDATED"]:

            val_id = gateway_transaction.get("val_id")

            if not val_id:
                raise ValidationError(
                    "Validation ID is missing from transaction query."
                )

            verified_data = (
                PaymentService.fetch_verified_gateway_data(
                    val_id
                )
            )

            return PaymentService.process_verified_payment(
                payment_id=payment.id,
                gateway_data=verified_data,
            )

        # Failed transaction.
        if gateway_status == "FAILED":

            with transaction.atomic():

                locked_payment = (
                    Payment.objects
                    .select_for_update()
                    .get(pk=payment.id)
                )

                # Never downgrade SUCCESS or overwrite
                # an already recorded terminal status.
                if locked_payment.status != "PENDING":
                    return locked_payment

                locked_payment.status = "FAILED"
                locked_payment.gateway_response = {
                    "transaction_query": gateway_transaction
                }

                locked_payment.save(
                    update_fields=[
                        "status",
                        "gateway_response",
                        "updated_at",
                    ]
                )

                return locked_payment

        if gateway_status == "PENDING":
            return payment

        raise ValidationError(
            f"Unrecognized SSLCommerz transaction status: {gateway_status}"
        )
    
    # ---------------------------------------------------------
    # 4. Fetch Verified Data from SSLCommerz
    # ---------------------------------------------------------

    @staticmethod
    def fetch_verified_gateway_data(val_id):

        if not val_id:
            raise ValidationError(
                "SSLCommerz validation ID is missing."
            )

        if settings.SSLCOMMERZ_IS_SANDBOX:

            validation_url = (
                "https://sandbox.sslcommerz.com/"
                "validator/api/validationserverAPI.php"
            )

        else:

            validation_url = (
                "https://securepay.sslcommerz.com/"
                "validator/api/validationserverAPI.php"
            )

        params = {
            "val_id": val_id,
            "store_id": settings.SSLCOMMERZ_STORE_ID,
            "store_passwd": settings.SSLCOMMERZ_STORE_PASSWORD,
            "format": "json",
        }

        try:

            response = requests.get(
                validation_url,
                params=params,
                timeout=30,
            )

            response.raise_for_status()
            gateway_data = response.json()

        except requests.RequestException:

            raise ValidationError(
                "Could not connect to SSLCommerz validation API."
            )

        except ValueError:

            raise ValidationError(
                "Invalid response from SSLCommerz validation API."
            )

        if gateway_data.get("APIConnect") != "DONE":
            raise ValidationError(
                "SSLCommerz validation API authentication failed."
            )

        if gateway_data.get("status") not in [
            "VALID",
            "VALIDATED",
        ]:
            raise ValidationError(
                "SSLCommerz transaction validation failed."
            )

        if gateway_data.get("val_id") != val_id:
            raise ValidationError(
                "SSLCommerz validation ID mismatch."
            )

        return gateway_data

    @staticmethod
    def validate_sslcommerz_ipn_payment(payment, ipn_data):

        if not hasattr(ipn_data, 'get'):
            raise ValidationError("Invalid IPN data.")

        if ipn_data.get("tran_id") != payment.tran_id:
            raise ValidationError("IPN transaction ID mismatch.")

        if ipn_data.get("currency_type") != payment.currency:
            raise ValidationError("IPN currency type mismatch.")

        try:
            currency_amount = Decimal(
                str(ipn_data.get("currency_amount"))
            )

            gateway_amount = Decimal(
                str(ipn_data.get("amount"))
            )

            expected_amount = Decimal(
                str(payment.amount)
            )

        except (InvalidOperation, TypeError, ValueError):
            raise ValidationError("Invalid IPN payment amount.")

        if not currency_amount.is_finite() or not gateway_amount.is_finite():
            raise ValidationError("Invalid IPN payment amount.")

        if currency_amount != expected_amount:
            raise ValidationError("IPN currency amount mismatch.")

        if gateway_amount != expected_amount:
            raise ValidationError("IPN gateway amount mismatch.")

        return True

    # ---------------------------------------------------------
    # 5. Validate Gateway Payment Data
    # ---------------------------------------------------------

    @staticmethod
    def validate_gateway_payment(payment, gateway_data):

        if not isinstance(gateway_data, dict):
            raise ValidationError(
                "Invalid gateway response."
            )

        if gateway_data.get("status") not in [
            "VALID",
            "VALIDATED",
        ]:
            raise ValidationError(
                "Gateway payment is not valid."
            )

        risk_level = str(gateway_data.get("risk_level", "0"))

        if risk_level == "1":
            raise ValidationError(
                "Payment is flagged as risky and requires manual verification."
            )

        if gateway_data.get("tran_id") != payment.tran_id:
            raise ValidationError(
                "Transaction ID mismatch."
            )

        try:

            gateway_amount = Decimal(
                str(gateway_data.get("amount"))
            )

            expected_amount = Decimal(
                str(payment.amount)
            )

        except (
            InvalidOperation,
            TypeError,
            ValueError,
        ):

            raise ValidationError(
                "Invalid payment amount."
            )

        if not gateway_amount.is_finite():
            raise ValidationError(
                "Invalid payment amount."
            )

        if gateway_amount != expected_amount:
            raise ValidationError(
                "Payment amount mismatch."
            )

        if gateway_data.get("currency") != payment.currency:
            raise ValidationError(
                "Payment currency mismatch."
            )

        bank_tran_id = gateway_data.get("bank_tran_id")

        if not bank_tran_id:
            raise ValidationError(
                "Gateway transaction ID is missing."
            )

        # Prevent duplicate gateway transaction ID.
        duplicate_transaction = Payment.objects.filter(
            gateway_transaction_id=bank_tran_id
        ).exclude(
            id=payment.id
        ).exists()

        if duplicate_transaction:
            raise ValidationError(
                "This gateway transaction has already been used."
            )

        # Prevent duplicate validation ID.
        validation_id = gateway_data.get("val_id")

        if validation_id:

            duplicate_validation = Payment.objects.filter(
                validation_id=validation_id
            ).exclude(
                id=payment.id
            ).exists()

            if duplicate_validation:
                raise ValidationError(
                    "This validation ID has already been used."
                )

        return True

    # ---------------------------------------------------------
    # 6. Process Verified Payment
    # ---------------------------------------------------------

    @staticmethod
    @transaction.atomic
    def process_verified_payment(payment_id, gateway_data):

        payment = (
            Payment.objects
            .select_for_update()
            .get(id=payment_id)
        )

        # Prevent duplicate callback processing.
        if payment.status == "SUCCESS":
            return payment

        if payment.status not in [
            "PENDING",
            "FAILED",
            "CANCELLED",
        ]:
            raise ValidationError(
                "This payment cannot be processed."
            )

        PaymentService.validate_gateway_payment(
            payment,
            gateway_data,
        )
        # Prevent recovery if another payment for the
        # same subscription or GIG is already successful.

        if payment.payment_type == "MEMBERSHIP":

            already_paid = Payment.objects.filter(
                subscription_id=payment.subscription_id,
                status="SUCCESS",
            ).exclude(
                id=payment.id
            ).exists()

            if already_paid:
                raise ValidationError(
                    "Another payment has already activated this subscription."
                )

        elif payment.payment_type == "GIG_FUNDING":

            already_paid = Payment.objects.filter(
                gig_id=payment.gig_id,
                status="SUCCESS",
            ).exclude(
                id=payment.id
            ).exists()

            if already_paid:
                raise ValidationError(
                    "This GIG has already been funded by another payment."
                )
        # -----------------------------------------------------
        # Membership Payment
        # -----------------------------------------------------

        if payment.payment_type == "MEMBERSHIP":

            subscription = (
                Subscription.objects
                .select_for_update()
                .select_related("package")
                .get(id=payment.subscription_id)
            )

            if subscription.status != "PENDING":
                raise ValidationError(
                    "Subscription is not pending."
                )

            SubscriptionService.activate_after_verified_payment(
                subscription
            )

        # -----------------------------------------------------
        # GIG Funding Payment
        # -----------------------------------------------------

        elif payment.payment_type == "GIG_FUNDING":

            gig = (
                Gig.objects
                .select_for_update()
                .get(id=payment.gig_id)
            )

            if gig.status != "DRAFT":
                raise ValidationError(
                    "Only draft GIGs can be published after payment."
                )

            if gig.gig_type == "MEMBERSHIP":

                if not gig.subscription_id:
                    raise ValidationError(
                        "Membership GIG has no subscription."
                    )

                subscription = (
                    Subscription.objects
                    .select_for_update()
                    .get(id=gig.subscription_id)
                )

                if subscription.brand_id != gig.brand_id:
                    raise ValidationError(
                        "GIG subscription does not belong to this brand."
                    )

                GigService.validate_gig_quota(
                    subscription
                )

                subscription.gigs_used += 1

                subscription.save(
                    update_fields=[
                        "gigs_used",
                        "updated_at",
                    ]
                )

            gig.status = "PUBLISHED"

            gig.save(
                update_fields=[
                    "status",
                    "updated_at",
                ]
            )

            GigModerationHistory.objects.create(
                gig=gig,
                action="PUBLISHED",
                performed_by=None,
                note=(
                    "Automatically published after "
                    "verified payment."
                ),
            )

        else:

            raise ValidationError(
                "Invalid payment type."
            )

        # -----------------------------------------------------
        # Update Payment Status
        # -----------------------------------------------------

        now = timezone.now()

        payment.status = "SUCCESS"
        payment.verified_at = now
        payment.paid_at = now
        payment.gateway_response = gateway_data

        payment.gateway_transaction_id = gateway_data.get(
            "bank_tran_id"
        )

        payment.validation_id = gateway_data.get(
            "val_id"
        ) or None

        payment.bank_transaction_id = gateway_data.get(
            "bank_tran_id"
        )

        payment.save(
            update_fields=[
                "status",
                "verified_at",
                "paid_at",
                "gateway_response",
                "gateway_transaction_id",
                "validation_id",
                "bank_transaction_id",
                "updated_at",
            ]
        )

        return payment


class RefundService:

    ACTIVE_REFUND_STATUSES = [
        "PENDING",
        "APPROVED",
        "PROCESSING",
        "COMPLETED",
    ]

    @staticmethod
    @transaction.atomic
    def create_refund_request(payment, brand, requested_by, amount, reason):

        payment = (
            Payment.objects
            .select_for_update()
            .select_related(
                "subscription__brand",
                "gig__brand",
            )
            .get(pk=payment.pk)
        )

        if payment.status != "SUCCESS":
            raise ValidationError(
                "Only successful payments can be refunded."
            )

        if payment.subscription_id:
            payment_brand = payment.subscription.brand
        else:
            payment_brand = payment.gig.brand

        if payment_brand.id != brand.id:
            raise ValidationError(
                "You cannot request a refund for another brand's payment."
            )

        if payment_brand.user_id != requested_by.id:
            raise ValidationError(
                "Only the brand owner can request a refund."
            )

        try:
            refund_amount = Decimal(str(amount))
        except (InvalidOperation, TypeError, ValueError):
            raise ValidationError("Invalid refund amount.")

        if not refund_amount.is_finite() or refund_amount <= 0:
            raise ValidationError(
                "Refund amount must be greater than zero."
            )

        if not isinstance(reason, str) or not reason.strip():
            raise ValidationError(
                "Refund reason is required."
            )

        existing_total = (
            Refund.objects
            .filter(
                payment=payment,
                status__in=RefundService.ACTIVE_REFUND_STATUSES,
            )
            .aggregate(total=Sum("amount"))["total"]
            or Decimal("0.00")
        )

        remaining_amount = payment.amount - existing_total

        if refund_amount > remaining_amount:
            raise ValidationError(
                f"Refund amount exceeds the remaining refundable amount: "
                f"{remaining_amount}."
            )

        return Refund.objects.create(
            payment=payment,
            requested_by=requested_by,
            amount=refund_amount,
            reason=reason.strip(),
        )

    @staticmethod
    @transaction.atomic
    def approve_refund(refund_id, admin_user, admin_note=""):

        refund = (
            Refund.objects
            .select_for_update()
            .select_related("payment")
            .get(pk=refund_id)
        )

        if refund.status != "PENDING":
            raise ValidationError(
                "Only pending refund requests can be approved."
            )

        refund.status = "APPROVED"
        refund.reviewed_by = admin_user
        refund.admin_note = admin_note

        refund.save(
            update_fields=[
                "status",
                "reviewed_by",
                "admin_note",
                "updated_at",
            ]
        )

        return refund

    @staticmethod
    @transaction.atomic
    def reject_refund(refund_id, admin_user, admin_note):

        refund = (
            Refund.objects
            .select_for_update()
            .get(pk=refund_id)
        )

        if refund.status != "PENDING":
            raise ValidationError(
                "Only pending refund requests can be rejected."
            )

        if not admin_note or not admin_note.strip():
            raise ValidationError(
                "A rejection reason is required."
            )

        refund.status = "REJECTED"
        refund.reviewed_by = admin_user
        refund.admin_note = admin_note.strip()

        refund.save(
            update_fields=[
                "status",
                "reviewed_by",
                "admin_note",
                "updated_at",
            ]
        )

        return refund

    @staticmethod
    @transaction.atomic
    def mark_refund_processing(refund_id):

        refund = (
            Refund.objects
            .select_for_update()
            .get(pk=refund_id)
        )

        if refund.status != "APPROVED":
            raise ValidationError(
                "Only approved refunds can be processed."
            )

        refund.status = "PROCESSING"
        refund.processed_at = timezone.now()

        refund.save(
            update_fields=[
                "status",
                "processed_at",
                "updated_at",
            ]
        )

        return refund

    @staticmethod
    @transaction.atomic
    def complete_refund(
        refund_id,
        gateway_refund_id=None,
        gateway_response=None,
    ):

        refund = (
            Refund.objects
            .select_for_update()
            .select_related("payment")
            .get(pk=refund_id)
        )

        if refund.status == "COMPLETED":
            return refund

        if refund.status != "PROCESSING":
            raise ValidationError(
                "Only processing refunds can be completed."
            )

        payment = (
            Payment.objects
            .select_for_update()
            .get(pk=refund.payment_id)
        )

        refund.status = "COMPLETED"
        refund.completed_at = timezone.now()
        refund.gateway_refund_id = gateway_refund_id
        refund.gateway_response = gateway_response or {}

        refund.save(
            update_fields=[
                "status",
                "completed_at",
                "gateway_refund_id",
                "gateway_response",
                "updated_at",
            ]
        )

        completed_total = (
            Refund.objects
            .filter(
                payment=payment,
                status="COMPLETED",
            )
            .aggregate(total=Sum("amount"))["total"]
            or Decimal("0.00")
        )

        if completed_total >= payment.amount:
            payment.status = "REFUNDED"
            payment.save(
                update_fields=["status", "updated_at"]
            )

        return refund

    @staticmethod
    @transaction.atomic
    def fail_refund(refund_id, admin_note=""):

        refund = (
            Refund.objects
            .select_for_update()
            .get(pk=refund_id)
        )

        if refund.status != "PROCESSING":
            raise ValidationError(
                "Only processing refunds can be marked as failed."
            )

        refund.status = "FAILED"
        refund.admin_note = admin_note

        refund.save(
            update_fields=[
                "status",
                "admin_note",
                "updated_at",
            ]
        )

        return refund
