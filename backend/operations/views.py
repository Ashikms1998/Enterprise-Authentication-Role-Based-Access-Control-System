import csv
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from django.contrib.auth import get_user_model
from django.db.models import Count, Sum
from django.http import HttpResponse
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from rbac.models import Role
from rbac.permissions import HasModulePermission, is_super_admin
from .models import Order, Product, SystemSetting
from .serializers import OrderSerializer, ProductSerializer, SystemSettingSerializer

User = get_user_model()


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.select_related('created_by').all()
    serializer_class = ProductSerializer
    permission_classes = [HasModulePermission]
    module_code = 'products'
    filterset_fields = ['is_active']
    search_fields = ['name', 'sku', 'description']
    ordering_fields = ['id', 'name', 'price', 'stock', 'created_at']

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class OrderViewSet(viewsets.ModelViewSet):

    queryset = Order.objects.none()
    serializer_class = OrderSerializer
    permission_classes = [HasModulePermission]
    module_code = 'orders'
    action_permission_map = {'cancel': 'cancel'}
    filterset_fields = ['status']
    search_fields = ['product__name', 'customer__email', 'notes']
    ordering_fields = ['id', 'total_price', 'status', 'created_at']

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False) or not self.request.user.is_authenticated:
            return Order.objects.none()
        user = self.request.user
        qs = Order.objects.select_related('customer', 'product')

        # IDOR protection: Customers only see their own orders; internal staff see all
        has_staff_role = is_super_admin(user) or user.user_roles.filter(
            role__is_active=True
        ).exclude(role__code='customer').exists()

        if has_staff_role:
            return qs
        return qs.filter(customer=user)

    def perform_create(self, serializer):
        serializer.save(customer=self.request.user)

    @action(detail=True, methods=['post'], url_path='cancel')
    def cancel(self, request, pk=None):
        order = self.get_object()
        if order.status in ('cancelled', 'completed'):
         return Response(
             {'detail': f'Order cannot be cancelled because it is already {order.status}.'},
             status=status.HTTP_400_BAD_REQUEST,
         )
        order.status = 'cancelled'
        order.save(update_fields=['status'])
        return Response(self.get_serializer(order).data, status=status.HTTP_200_OK)


class SystemSettingViewSet(viewsets.ModelViewSet):
    queryset = SystemSetting.objects.select_related('updated_by').all()
    serializer_class = SystemSettingSerializer
    permission_classes = [HasModulePermission]
    module_code = 'settings'
    search_fields = ['key', 'description']

    def perform_create(self, serializer):
        serializer.save(updated_by=self.request.user)

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)


@extend_schema(responses={200: OpenApiTypes.OBJECT})
class ReportSummaryView(APIView):
    permission_classes = [HasModulePermission]
    module_code = 'reports'
    required_permission = 'view'

    def get(self, request):
        orders_by_status = list(
            Order.objects.values('status').annotate(count=Count('id')).order_by('status')
        )
        total_revenue = (
            Order.objects.exclude(status='cancelled').aggregate(total=Sum('total_price'))['total']
            or 0
        )
        return Response(
            {
                'total_users': User.objects.count(),
                'active_users': User.objects.filter(is_active=True).count(),
                'total_roles': Role.objects.filter(is_active=True).count(),
                'total_products': Product.objects.count(),
                'total_orders': Order.objects.count(),
                'total_revenue': float(total_revenue),
                'orders_by_status': orders_by_status,
            },
            status=status.HTTP_200_OK,
        )

@extend_schema(responses={200: OpenApiTypes.OBJECT})
class ReportExportView(APIView):
    permission_classes = [HasModulePermission]
    module_code = 'reports'
    required_permission = 'export'

    def get(self, request):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="orders_report.csv"'

        writer = csv.writer(response)
        writer.writerow(['Order ID', 'Customer Email', 'Product', 'Quantity', 'Total Price', 'Status', 'Created At'])

        for order in Order.objects.select_related('customer', 'product').all():
            writer.writerow([
                order.id,
                order.customer.email,
                order.product.name,
                order.quantity,
                order.total_price,
                order.status,
                order.created_at.isoformat(),
            ])

        return response