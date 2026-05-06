from miosv2_etl.Load import Load
from cartera_experiam.models import Uploads
from .LoadAssigment import LoadAssigment
from .LoadPayments import LoadPayments
# from .LoadSMS import LoadSMS


class LoadFactory():
    def get_loader(self , type_load , request) -> Load:
        loader = None
        if type_load == "1":
            loader = LoadAssigment(request ,Uploads )
        elif type_load == "3":
            loader = LoadPayments(request , Uploads )
        # elif type_load == "4":
            # loader = LoadSMS(request , Uploads )
        # elif type_load in ["3","4","5","6","7"]:
        #     loader = LoadManagement(request , Uploads )
        else:
            raise Exception("Upload Type is missing or incorrect!")

        return loader

