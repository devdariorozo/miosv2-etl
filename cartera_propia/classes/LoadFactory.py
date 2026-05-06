from miosv2_etl.Load import Load
from cartera_propia.models import Uploads
from .LoadProcedural import LoadProcedural
from .LoadManagement import LoadManagement
from .LoadLegalManagement import LoadLegalManagement
from .LoadPayments import LoadPayments
from .LoadClients import LoadClients
from .LoadJudicialTitles import LoadJudicialTitles
from .LoadJudicialProcesses import LoadJudicialProcesses
from .LoadProceduralReview import LoadProceduralReview
from .LoadRadicados import LoadRadicados


class LoadFactory():
    def get_loader(self , type_load , request) -> Load:
        loader = None

        # Se retiran el resto de cargues, es necesario ponerles incluir método para seleccionar base que corresponda
        if type_load =="2":
            loader = LoadPayments(request ,Uploads )
        elif type_load =="4":
            loader = LoadClients(request ,Uploads )
        elif type_load =="11":
            loader = LoadProceduralReview(request ,Uploads )
        elif type_load =="12":
            loader = LoadRadicados(request ,Uploads )
        else:
            raise Exception("Upload Type is missing or incorrect!")

        return loader

