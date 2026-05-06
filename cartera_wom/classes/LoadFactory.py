from miosv2_etl.Load import Load
from cartera_wom.models import Uploads
from .LoadAssignment import LoadAssignment
from .LoadManagement import LoadManagement
from .LoadDemographic import LoadDemographic
from .LoadPayments import  LoadPayments
from .LoadStrategy import LoadStrategy
from .LoadChurn import LoadChurn

class LoadFactory():
    def get_loader(self , type_load , request) -> Load:
        loader = None
        if type_load == "1" :
            loader = LoadAssignment(request , Uploads )
        elif type_load == "2" :
            loader = LoadPayments(request , Uploads )
        elif type_load in ["3","4","5","6","7"]:
            loader = LoadManagement(request , Uploads )
        elif type_load == "8" :
            loader = LoadDemographic(request , Uploads )
        elif type_load == "9" :
            loader = LoadStrategy(request , Uploads )
        elif type_load == "10" :
            loader = LoadChurn(request , Uploads )
        else:
            print(type_load)
            raise Exception("Upload Type is missing or incorrect!")

        return loader

