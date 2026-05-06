from rest_framework import viewsets
from django.shortcuts import render
from rest_framework.decorators import action
from rest_framework.response import Response
from django.http import JsonResponse, HttpResponse
from cartera_directv.models import Uploads
from miosv2_etl.PendingLoad import PendingLoad
from .classes.LoadFactory import LoadFactory
# from cartera_propia.classes.OracleEtl import OracleEtl
import os
import threading

# Create your views here.
# Create your views here.
class CargueViewSet(viewsets.ViewSet):


    @action(detail=False, methods=['POST'], name='Pagos' , url_path=r'cargue', )
    def cargue( self , request ):

        try:
            upload_type = request.POST.get("upload_type")
            load = LoadFactory().get_loader(upload_type , request )
            #x    =  threading.Thread(target=load.load)
            #x.start()
            load.run_thread(load)
            return Response("Process has been inicializated")
        except Exception as ex:
            return JsonResponse({
                    'status': '402',
                    'error': str(ex)
                }, status = 402)




    @action(detail=False, methods=['GET'], name='Estrategias' , url_path=r'download_error/(?P<id>\w+)', )
    def download_error( self , request ,id):
        try:
            upload = Uploads.objects.get(id = id)
            if upload.file_errors is None:
                return JsonResponse({
                    'status': '400',
                    'error': "File error not found"
                }, status = 400)

            with open(upload.file_errors) as myfile:
                response = HttpResponse(myfile, content_type='text/csv')
                filename = os.path.basename(upload.file_errors)
                response['Content-Disposition'] = 'attachment; filename={}'.format(filename)
                return response
        except Exception as ex:
            return JsonResponse({
                    'status': '400',
                    'error': str(ex)
                }, status = 400)

    @action(detail=False, methods=['GET'], name='Estrategias' , url_path=r'downlaod_file/(?P<id>\w+)', )
    def downlaod_file( self , request ,id):
        try:
            upload = Uploads.objects.get(id = id)
            if upload.file is None:
                return JsonResponse({
                    'status': '400',
                    'error': "File"
                }, status = 400)

            with open( upload.file , 'rb') as f:
                filename = os.path.basename(upload.file)
                response = HttpResponse(f.read(), content_type="application/ms-excel")
                response['Content-Disposition'] = 'attachment; filename={}'.format(filename)
                return response
        except Exception as ex:
            return JsonResponse({
                    'status': '400',
                    'error': str(ex)
                }, status = 400)


    @action(detail=False, methods=['GET'], name='pending_process' , url_path=r'pending_process', )
    def pending_process( self , request):
        #Check pending process in database
        load = PendingLoad(Uploads , __package__.rsplit('.', 1)[-1])
        pending = load.check_pending_loads()
        return Response(pending)

    @action(detail=False, methods=['GET'], name='etl_oracle' , url_path=r'etl_oracle', )
    def etl_oracle(self, request):
        etl = OracleEtl()
        etl.import_phones()
        etl.import_address()
        etl.import_email()

        return Response("set")
