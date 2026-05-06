
from django.utils.deprecation import MiddlewareMixin
from django.db import connections
from django.http import JsonResponse, HttpResponse
import django.conf as conf
import threading
#from .utils import tenant_db_from_request


THREAD_LOCAL = threading.local()

class DatabaseSelectorMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.path.startswith("/cartera_propia/"):
            # Database selector is only for cartera propia
            return self.get_response(request)
        db = request.POST.get("cartera")
        #db = "miosv2_falabella_2021"
        setattr(get_thread(), "DB", db)
        response = self.get_response(request)
        return response

def get_current_db_name():
    return getattr(get_thread(), "DB", None)


def set_db_for_router(db):
    setattr(get_thread(), "DB", db)

def get_thread():
    running_threads = threading.enumerate()

    # Set default threat of cartera if exists
    for thread in running_threads:
        if thread.name.startswith("cartera_propia"):
            return thread

    return THREAD_LOCAL
