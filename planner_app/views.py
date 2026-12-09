from django.shortcuts import render

# Create your views here.
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from implementations.user_implementation import UserImplementation
from implementations.team_implementation import TeamImplementation
from implementations.board_implementation import BoardImplementation

users = UserImplementation()
teams = TeamImplementation()
boards = BoardImplementation()


def make_view(method, takes_request=True):
    """Wrap one implementation method as a Django view."""
    allowed = ["POST"] if takes_request else ["GET"]

    @csrf_exempt
    @require_http_methods(allowed)
    def view(request):
        try:
            if takes_request:
                result = method(request.body.decode("utf-8"))
            else:
                result = method()
        except ValueError as error:
            return JsonResponse({"error": str(error)}, status=400)
        return HttpResponse(result, content_type="application/json")

    return view