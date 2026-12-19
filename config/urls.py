
from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static


urlpatterns = [
    path("admin/", admin.site.urls),

    path("api/v1/", include("common.urls")),
    path("api/v1/auth/", include("accounts.urls")),
    path("api/v1/student/", include("students.urls")),
    path("api/v1/brand/", include("brands.urls")),
    path("api/v1/packages/", include("packages.urls")),
    path("api/v1/", include("gigs.urls")),
    path("api/v1/contracts/", include("contracts.urls")),
    path("api/v1/submissions/", include("submissions.urls")),
    path("api/v1/payments/", include("payments.urls")),
    path("api/v1/payouts/", include("payouts.urls")),
    path("api/v1/notifications/", include("notifications.urls")),
    path("api/v1/admin/commissions/", include("commissions.urls")),
    path("api/v1/wallet/", include("wallets.urls")),
]


if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
