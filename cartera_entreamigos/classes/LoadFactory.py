from miosv2_etl.Load import Load
from cartera_entreamigos.models import Uploads
from .LoadAssigment import LoadAssigment
from .LoadDataPays import LoadDataPays
from .LoadSMS import LoadSMS
from .LoadDemograficos import LoadDemograficos


class LoadFactory():
    def get_loader(self , type_load , request) -> Load:
        loader = None
        if type_load == "1":
            loader = LoadAssigment(request ,Uploads )
        elif type_load == "3":
            loader = LoadDataPays(request , Uploads )
        elif type_load == "4":
            loader = LoadSMS(request , Uploads )
        elif type_load == "5":
            loader = LoadDemograficos(request , Uploads )
        # elif type_load in ["3","4","5","6","7"]:
        #     loader = LoadManagement(request , Uploads )
        else:
            raise Exception("Upload Type is missing or incorrect!")

        return loader

