"""The Gateway's client-facing views.

The client talks only to this surface and never learns how many services are
behind it: splitting a service later must not reach the app (issue #71).
"""
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.authentication import SessionTokenAuthentication
from api.serializers import AccountSerializer


class MeView(APIView):
    """The account behind the current session."""

    authentication_classes = [SessionTokenAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = AccountSerializer

    @extend_schema(
        operation_id="getCurrentAccount",
        summary="The account behind the current session",
        responses={
            200: AccountSerializer,
            401: OpenApiResponse(
                description="No token, an altered token, or an expired one. "
                            "A new access token must be obtained before "
                            "retrying; this contract does not yet carry the "
                            "endpoint that issues one."
            ),
            403: OpenApiResponse(
                description="The account is blocked. Signing in again does "
                            "not change this."
            ),
            503: OpenApiResponse(
                description="A service behind the Gateway could not be "
                            "reached, so the request could not be authorised. "
                            "Nobody is let through."
            ),
        },
    )
    def get(self, request):
        payload = AccountSerializer({"account_id": request.user.account_id})
        return Response(payload.data)
