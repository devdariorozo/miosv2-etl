from miosv2_etl.Load import Load
from cartera_sudameris.models import Uploads
from .LoadAssigment import LoadAssigment
from .LoadDemographics import LoadDemographics
from .LoadMasivos import LoadMasivos
from .LoadPayments import LoadPayments
from .LoadDocProccess import LoadDocProccess
from .LoadProcessesLegal import LoadProcessesLegal

class LoadFactory():
    def get_loader(self , type_load , request) -> Load:
        loader = None
        if type_load == "1":
            loader = LoadAssigment(request ,Uploads )
        elif type_load == "2":
            loader = LoadPayments(request ,Uploads )
        elif type_load == "3":
            loader = LoadMasivos(request ,Uploads )
        elif type_load == "4":
            loader = LoadDemographics(request , Uploads )
        elif type_load == "5":
            loader = LoadDocProccess(request , Uploads )
        elif type_load == "6":
            loader = LoadProcessesLegal(request , Uploads )
        else:
            raise Exception("Upload Type is missing or incorrect!")

        return loader

