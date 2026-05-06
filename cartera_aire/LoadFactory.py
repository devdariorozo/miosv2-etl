from miosv2_etl.Load import Load
from cartera_aire.models import Uploads
from .Asignacion import Asignacion



class LoadFactory():
    def get_loader(self , type_load , request) -> Load:
        loader = None
        if type_load == "1" :
            loader = Asignacion(request , Uploads )
        else:
            print(type_load)
            raise Exception("Upload Type is missing or incorrect!")

        return loader
        
