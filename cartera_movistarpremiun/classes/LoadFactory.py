from miosv2_etl.Load import Load
from cartera_movistarpremiun.models import Uploads
from .LoadAssigment import LoadAssigment
from .LoadDeuda import LoadDeuda
from .LoadOmnicanalidad import LoadOmnicanalidad



class LoadFactory():
    def get_loader(self , type_load , request) -> Load:
        loader = None
        if type_load == "1":
            loader = LoadAssigment(request ,Uploads )
        elif type_load == "2":
            loader = LoadDeuda(request ,Uploads )
        elif type_load == "3":
            loader = LoadOmnicanalidad(request ,Uploads )
        else:
            raise Exception("Upload Type is missing or incorrect!")

        return loader

