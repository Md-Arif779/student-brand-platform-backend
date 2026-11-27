from django.contrib import admin

# Register your models here.

from .models import Contract

@admin.register(Contract)
class ContractAdmin(admin.ModelAdmin):

    list_display = (
        "contract_number",
        "title",
        "brand",
        "student",
        "compensation_amount",
        "status",
        "created_at",
    )

    list_filter = (
        "status",
        "currency",
        "created_at",
    )

    search_fields = (
        "contract_number",
        "title",
        "brand__company_name",
        "student__full_name",
        "application__id",
    )

    readonly_fields = (
        "contract_number",
        "gig",
        "application",
        "brand",
        "student",
        "title",
        "description",
        "compensation_amount",
        "currency",
        "work_start_date",
        "submission_deadline",
        "deliverables_snapshot",
        "terms_and_conditions",
        "activated_at",
        "completed_at",
        "created_at",
        "updated_at",
    )

    def has_add_permission(self, request):
        return False
