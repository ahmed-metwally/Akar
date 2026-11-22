from django.http import JsonResponse
from django.urls import path
from _shared.db_identity import current_db_identity

def whoami(request):
    user_id, service = current_db_identity()
    return JsonResponse({"user_id": user_id, "service": service})

urlpatterns = [path("whoami", whoami)]
