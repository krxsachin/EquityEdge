from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Store
from .serializers import StoreSerializer


class PublicStoreListView(APIView):
    """
    Public store endpoint allowing unauthenticated registration clients
    to dynamically retrieve the list of operational stores.
    """
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        stores = Store.objects.filter(status=Store.Status.ACTIVE).order_by("store_id")
        if not stores.exists():
            stores = Store.objects.all().order_by("store_id")
        serializer = StoreSerializer(stores, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
