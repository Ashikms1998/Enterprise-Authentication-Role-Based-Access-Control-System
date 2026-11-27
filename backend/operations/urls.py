from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    OrderViewSet,
    ProductViewSet,
    ReportExportView,
    ReportSummaryView,
    SystemSettingViewSet,
)

router = DefaultRouter()
router.register('products', ProductViewSet, basename='product')
router.register('orders', OrderViewSet, basename='order')
router.register('settings', SystemSettingViewSet, basename='setting')

urlpatterns = [
    path('reports/', ReportSummaryView.as_view(), name='report-summary'),
    path('reports/export/', ReportExportView.as_view(), name='report-export'),
    path('', include(router.urls)),
]