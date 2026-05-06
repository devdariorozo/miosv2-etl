from miosv2_etl.Load import Load
from cartera_movistar.models import Uploads
from .LoadAssigment import LoadAssigment
from .LoadMasterLuna import LoadMasterLuna
from .LoadMasterDelta import LoadMasterDelta
from .LoadDiscounts import LoadDiscounts
from .LoadTranDeuda import LoadTranDeuda
from .LoadMaster import LoadMaster



class LoadFactory():
    def get_loader(self , type_load , request) -> Load:
        loader = None
        if type_load == "1":
            loader = LoadAssigment(request ,Uploads )
        elif type_load == "5":
            loader = LoadMasterDelta(request ,Uploads )
        elif type_load == "4":
            loader = LoadTranDeuda(request ,Uploads )
        elif type_load == "9":
            loader = LoadMasterLuna(request ,Uploads )
        elif type_load == "10":
            loader = LoadDiscounts(request ,Uploads )
        elif type_load == "6" or type_load == "7" or type_load == "8":
            loader = LoadMaster(request ,Uploads )
        else:
            raise Exception("Upload Type is missing or incorrect!")

        return loader

