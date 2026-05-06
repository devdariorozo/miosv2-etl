from miosv2_etl.Load import Load
from cartera_popular_castigo.models import Uploads
from .LoadAssigment import LoadAssigment
from .LoadDemographics import LoadDemographics
from .LoadStates import LoadStates
from .LoadAlready import LoadAlready
from .LoadOmnicanalidad import LoadOmnicanalidad
from .LoadPayments import LoadPayments

class LoadFactory():
    def get_loader(self , type_load , request) -> Load:
        loader = None
        if type_load == "1":
            loader = LoadAssigment(request ,Uploads )
        elif type_load == "2":
            loader = LoadOmnicanalidad(request ,Uploads )
        elif type_load == "3":
            loader = LoadPayments(request ,Uploads )
        elif type_load == "4":
            loader = LoadStates(request , Uploads )
        elif type_load == "5":
            loader = LoadAlready(request ,Uploads )
        elif type_load == "6":
            loader = LoadDemographics(request , Uploads )
        else:
            raise Exception("Upload Type is missing or incorrect!")

        return loader

