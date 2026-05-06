from rest_framework import viewsets
from django.shortcuts import render
from cartera_aire.models import Uploads
from rest_framework.decorators import action
from cartera_aire.Asignacion import Asignacion
from cartera_aire.Gestion import Gestion
from cartera_aire.Demografico import Demografico
from cartera_aire.Estrategia import Estrategia
from cartera_aire.Pagos import Pagos
from .LoadFactory import LoadFactory
from django.http import JsonResponse, HttpResponse
from rest_framework.response import Response
from miosv2_etl.PendingLoad import PendingLoad
import threading
from django.core.files.storage import FileSystemStorage
from django.utils import timezone
import os



# Create your views here.
class AsignacionViewSet(viewsets.ViewSet):
    
    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.upload = Uploads()

    
    @action(detail=False, methods=['POST'], name='Pagos' , url_path=r'pagos', )
    def pagos( self , request ):
        try:
            return self.process_file( request , 2, "cartera_aire/pagos_files" ,Pagos())
        except Exception as ex:
            return self.bad_response(str(ex))


    @action(detail=False, methods=['POST'], name='Asignacion' , url_path=r'asignacion', )
    def asignacion( self , request ):
        try:
            load = LoadFactory().get_loader("1" , request )
            load.run_thread(load)
            return Response("Process has been inicializated")
        except Exception as ex:
            return JsonResponse({
                    'status': '402', 
                    'error': str(ex)
                }, status = 402)


    @action(detail=False, methods=['POST'], name='Gestion' , url_path=r'gestion', )
    def gestion( self , request ):
        try:
            return self.process_file( request , request.POST.get("upload_type"), "cartera_aire/gestion_files" ,Gestion())
        except Exception as ex:
            return self.bad_response(str(ex))


    @action(detail=False, methods=['POST'], name='Gestion' , url_path=r'demograficos', )
    def demograficos( self , request ):
        try:
            return self.process_file( request , 8, "cartera_aire/demografico_files" ,Demografico())
        except Exception as ex:
            return self.bad_response(str(ex))


    @action(detail=False, methods=['POST'], name='Estrategias' , url_path=r'estrategias', )
    def estrategias( self , request ):
        try:
            return self.process_file( request , 9, "cartera_aire/estrategia_files" ,Estrategia())
        except Exception as ex:
            return self.bad_response(str(ex))

    @action(detail=False, methods=['GET'], name='Estrategias' , url_path=r'downlaod_error/(?P<id>\w+)', )
    def downlaod_error( self , request ,id):
        try:
            upload = Uploads.objects.get(id = id)
            if upload.file_errors is None:
                return JsonResponse({
                    'status': '400', 
                    'error': "File error not found"
                }, status = 400)    
            
            with open('cartera_aire/error_files/{}'.format(upload.file_errors)) as myfile:
                response = HttpResponse(myfile, content_type='text/csv')
                response['Content-Disposition'] = 'attachment; filename={}'.format(upload.file_errors)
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
                print(filename)
                response = HttpResponse(f.read(), content_type="application/ms-excel")
                response['Content-Disposition'] = 'attachment; filename={}'.format(filename)
                return response
        except Exception as ex:
            return JsonResponse({
                    'status': '400', 
                    'error': str(ex)
                }, status = 400)
        



    def process_file(self ,request , type , input_folder , cargue ):
        #check if there is a running process
        running_procees = Uploads.objects.filter(state="en_proceso" , upload_type = type ).count()
        if running_procees > 0:
            return JsonResponse({
                'status': '402', 
                'error': "Se encontraron cargues en proceso"
            }, status = 402)

        self.upload.state          = "en_proceso"
        self.upload.upload_type_id = type
        self.upload.visibility     = True
        self.upload.type           = 1
        self.upload.user           = request.POST.get("user")
        self.upload.observations   = request.POST.get("observations")
        self.upload.fecha_vigencia = request.POST.get("fecha_vigencia")
        self.upload.created_at     = timezone.now()
        self.upload.updated_at     = timezone.now()
        self.upload.save()

        

        if not "file" in request.FILES:
            self.bad_response("Can't find file")

        if not request.FILES["file"].name.endswith(".xlsx"):
            self.bad_response("File extension is not valid")

        
        
        fs = FileSystemStorage()
        file_name = "{}/{}_{}".format( input_folder, self.upload.id , request.FILES["file"].name )
        filename = fs.save(file_name , request.FILES["file"])
        self.upload.file = filename
        self.upload.save()
        

        thread_name = "{}_{}".format(self.__module__.split('.')[0] , self.upload.id )
        x = threading.Thread(target=cargue.cargue,name=thread_name, args=(  request.POST.dict() , self.upload ))
        x.start()

        return Response("Process has been inicializated")

    
        
    def bad_response(self,error):
        self.upload.observations = str(error)
        self.upload.visibility_error = True
        self.upload.state = "finalizado"
        self.upload.save()
        return JsonResponse({
                    'status': '400', 
                    'error': str(error)
                }, status = 400)
    
    @action(detail=False, methods=['GET'], name='pending_process' , url_path=r'pending_process', )
    def pending_process( self , request):
        #Check pending process in database
        load = PendingLoad(Uploads , __package__.rsplit('.', 1)[-1])
        pending = load.check_pending_loads()
        return Response(pending)






