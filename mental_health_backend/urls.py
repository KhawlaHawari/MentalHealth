from django.contrib import admin
from django.urls import include, path
from rest_framework.schemas import get_schema_view
from drf_yasg import openapi
from drf_yasg.views import get_schema_view as get_yasg_schema_view
from rest_framework import permissions
from api.views import root_view


yasg_schema_view = get_yasg_schema_view(
    openapi.Info(
        title="Mental Health API",
        default_version="v1",
        description="Swagger UI for mental health, burnout, and recovery prediction endpoints",
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
)

urlpatterns = [
    path("", root_view, name="root"),
    path("admin/", admin.site.urls),
    path("api/", include("api.urls")),
    path("api/schema/", get_schema_view(title="Mental Health API", version="1.0.0"), name="openapi-schema"),
    path("swagger/", yasg_schema_view.with_ui("swagger", cache_timeout=0), name="schema-swagger-ui"),
    path("redoc/", yasg_schema_view.with_ui("redoc", cache_timeout=0), name="schema-redoc"),
]
