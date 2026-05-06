from abc import ABC, abstractmethod
from django.utils import timezone
from django.core.files.storage import FileSystemStorage
from rest_framework.request import Request
from pandas import DataFrame
from django.db import models
import numpy as np
import threading

class Load(ABC):

    #def __init__(self, request:Request , uploads):
    def __init__(self,  *args):
        """_summary_

        Args:
            request (Request): request params for django

        Raises:
            Exception: exception if any requirement param is missing
        """
        self.limit_updates = 2000

        if len(args) == 0:
            return

        request = args[0]
        uploads = args[1]

        self.request = request


        #Requirements
        list_post = list( request.POST.keys() )

        req_columns = ["upload_type" , "user" , "observations"]
        diff_req = set(req_columns) - set( list_post )
        if len(diff_req) > 0:
            raise Exception( "Missing required params {}".format( ",".join(list(diff_req)) ) )

        if not "file" in self.request.FILES:
            raise Exception( "Can't find file" )

        if not self.request.FILES["file"].name.endswith(".csv") and \
            not self.request.FILES["file"].name.endswith(".xlsx") and \
            not self.request.FILES["file"].name.endswith(".txt"):
            raise Exception( "File extension is not valid" )

        self.uploads = uploads
        self.upload = uploads()
        self.upload.upload_type_id = request.POST.get("upload_type")

        #Crea en uploads
        self.input_folder = "{}/cargues_files".format(request.resolver_match.app_name)
        self.initialize()

    def initialize(self):
        #check if there is a running process
        running_procees = self.uploads.objects.filter(state="en_proceso" , upload_type = self.upload.upload_type ).count()
        if running_procees > 0:
            raise Exception("Se encontraron cargues en proceso")

        self.upload.state          = "en_proceso"
        self.upload.visibility     = True
        self.upload.type           = 1 if self.request.POST.get("type") is None else self.request.POST.get("type")
        self.upload.user           = self.request.POST.get("user")
        self.upload.observations   = self.request.POST.get("observations")
        self.upload.created_at     = timezone.now()
        self.upload.updated_at     = timezone.now()
        self.upload.save()

        fs = FileSystemStorage()
        file_name = "{}/{}_{}".format( self.input_folder, self.upload.id , self.request.FILES["file"].name )
        filename = fs.save(file_name , self.request.FILES["file"])
        self.upload.file = filename
        self.upload.save()


    def bulk_update( self , df : DataFrame , model:models , fields_update:list, field_model_name: str ):
        """ Make a masive update in the database
        Args:
            df (DataFrame): dataframe with info to update
            model (models): Model to update
            fields_update (_type_): fields to update
            field_model_name (str): name of columns witch contains the column name
        """

        cant = round((len(df) / self.limit_updates) +0.5)
        if cant < 1:
            print("Nothing to update")
            return
        divide_df = np.array_split(df, cant)
        for new_df in divide_df:
            print("Stating update: {} rows".format(len(new_df)))
            model.objects.bulk_update(new_df[field_model_name].to_numpy() , fields_update)
            print("Ending update")

    def bulk_create( self , df : DataFrame , model:models , fields_table:list):
        """Massive insert in database

        Args:
            df (DataFrame): dataframe witch contains data to insert
            model (models): django model
            fields_table (list): Table fields names (Its must to match with df columns)
        """

        if len(df) == 0:
            return
        cant = round((len(df) / self.limit_updates) +0.5)
        divide_df = np.array_split(df, cant)
        for new_df in divide_df:
            print("insert")
            new_objs = [model(**{ fields_table[list(m.keys()).index(k)]:v for k,v in m.items()})
                            for index,m in new_df.iterrows()]
            inserts = model.objects.bulk_create(new_objs)




    def save_error_log(self , df:DataFrame  ):
        """Exporta un dataframe con registros marcados como errores en un archivo

        Args:
            df (DataFrame): dataframe de registros
        """
        if len(df) < 1:
            self.upload.visibility_error = 0
            self.upload.save()
            return
        self.upload.visibility_error = 1
        self.upload.file_errors = "{}/{}_result_{}.csv".format(self.input_folder, self.request.POST.get("cartera"), self.upload.id)
        df.to_csv(self.upload.file_errors )
        self.upload.save()

    def run_thread(self , load ):
        """Start an a proces thread

        Args:
            load (Load): Load interface instance
        """
        thread_name = "{}_{}".format(self.__module__.split('.')[0] , self.upload.id )
        print(thread_name)
        x    =  threading.Thread(target=load.load , name=thread_name )
        x.start()



    @abstractmethod
    def load(self ):
        pass