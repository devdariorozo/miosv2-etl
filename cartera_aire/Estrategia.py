from cartera_aire.models import Uploads, Clients, Strategies, Assignments
import pandas as pd
from django.utils import timezone
import os
import sys

class Estrategia:
    def cargue( self , params , upload : Uploads ):
        try:
            df = pd.read_excel( upload.file )
            # check requierd excel columns
            req_columns = ["NIC"]
            diff_req = set(req_columns) - set(df.columns.to_list()) 
            if len(diff_req) > 0:
                upload.observations = "Missing excel columns {}".format( ",".join(list(diff_req)) )
                upload.state = "finalizado"
                upload.save()
                return


            #Check required post variables
            req_post = ["name","user_id","campaign_id"]
            diff_req = set(req_post) - set(list(params.keys())) 
            if len(diff_req) > 0:
                upload.observations = "Missing columns {}".format( ",".join(list(diff_req)) )
                upload.state = "finalizado"
                upload.save()
                return

            df["NIC"] = df["NIC"].astype("string")
            df_clients = pd.DataFrame(list(Clients.objects.all().values()))
            df = df.merge( df_clients[["identification","id"]] , how = "left" , left_on="NIC" , right_on = "identification"  )

            #Crea estrategia
            strategy                  = Strategies()
            strategy.user_id          = params["user_id"]
            strategy.strategy_type_id = 40
            strategy.campaign_id      = params["campaign_id"]
            strategy.name             = params["name"]
            strategy.created_at       = timezone.now()
            strategy.updated_at       = timezone.now()
            strategy.save()

            self.insert_assignments( df , strategy )

            upload.state = "finalizado"
            upload.save()

        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]

            upload.observations = str(e)
            print("{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) ))
            upload.visibility_error = True
            upload.state = "finalizado"
            upload.save()
        

    def insert_assignments( self, df , strategy: Strategies  ):
        
        data_list = []
        for index, data in df[df["identification"].notnull()].iterrows():
            if len(data_list) > 1000:
                print("Inserta!")
                Assignments.objects.bulk_create(data_list)
                data_list = []

            tmp = Assignments(
                obligation        = data["NIC"],
                strategy_id = strategy.id,
                client_id = data["id"],
                state_id = 147,
                created_at       = timezone.now(),
                updated_at       = timezone.now()
            )
            data_list.append( tmp )

        Assignments.objects.bulk_create(data_list)
        
        