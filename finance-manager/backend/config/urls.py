from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/v1/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/v1/auth/", include("apps.users.urls")),
    path("api/v1/banking/", include("apps.banking.urls")),
    path("api/v1/accounts/", include("apps.accounts.urls")),
    path("api/v1/transactions/", include("apps.transactions.urls")),
    path("api/v1/investments/", include("apps.investments.urls")),
]
