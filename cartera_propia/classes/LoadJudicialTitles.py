
from miosv2_etl.Load import Load
from django.utils import timezone
import os
import sys
import pandas as pd
from cartera_propia.models import Clients,GeneralParameters,JudicialTitles


import environ

env = environ.Env()
environ.Env.read_env()

class LoadJudicialTitles(Load):
    def load(self):
        try:
            self.process()
            self.upload.state = "finalizado"
            self.upload.updated_at = timezone.now()
            self.upload.save()
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            self.upload.observations = "{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) )[0:240]
            print("{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) ))
            self.upload.visibility_error = True
            self.upload.state = "finalizado"
            self.upload.save()



    def process(self):
        df = pd.read_excel( self.upload.file )
        df.rename(columns=lambda x: x.replace('\n', ''), inplace=True)

        #Verifica campos obligatoios
        req_columns = ['CAMPANA','IDENTIFICACION','VALOR','ESTA_FAVOR','ES_RECLAMADO','OBSERVACIONES']
        
        diff_req = set(req_columns) - set(df.columns.to_list()) 
        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )

        
        #Clean data
        string_columns = [
            "CAMPANA", "IDENTIFICACION","ESTA_FAVOR","ES_RECLAMADO","OBSERVACIONES"
        ]
        for c in string_columns:
            df[c] = df[c].astype("string")

        #clients
        clients     = Clients.objects.values("id","identification")
        df_clients  = pd.DataFrame(list(clients))
        df_clients  = pd.DataFrame({"identification":[] , "id":[]}) if df_clients.empty else  df_clients

        g_params    = GeneralParameters.objects.values("id","name")
        df_g_params = pd.DataFrame(list(g_params))
        df_g_params = pd.DataFrame({"id":[] ,"name":[]}) if df_g_params.empty else  df_g_params

        df["error"] = None
        df = df.merge( df_clients , how="left" , left_on="IDENTIFICACION"  , right_on="identification" ) \
                .rename( columns = { "id" : "client_id" } )
        
        df.loc[ (df["error"].isnull()) & (df["client_id"].isnull() ) , "error"] = "Identificación no encontrada"


        df = df.merge( df_g_params , how="left" , left_on="ESTA_FAVOR"  , right_on="name" ) \
                .rename( columns = { "name" : "in_favor" ,"id":"is_in_favor" } )
        df.loc[ (df["error"].isnull()) & (df["in_favor"].isnull() ) , "error"] = "Valor para columna esta_favor incorrecto"

        df = df.merge( df_g_params , how="left" , left_on="ES_RECLAMADO"  , right_on="name" ) \
                .rename( columns = { "name" : "reclaimed" , "id":"is_reclaimed" } )
        df.loc[ (df["error"].isnull()) & (df["reclaimed"].isnull() ) , "error"] = "Valor para columna es_reclamado incorrecto"

        self.save_error_log(df[df["error"].notnull()][["IDENTIFICACION","error"]])
        df = df[df["error"].isnull()]
        df["campaign_id"] = 1
        df["user_id"] = self.request.POST.get("user_id")
        df["created_at"] = timezone.now()
        df["updated_at"] = timezone.now()

        df_insert = df[[
            "campaign_id","client_id","user_id","is_in_favor","is_reclaimed",
            "created_at","updated_at","VALOR","OBSERVACIONES","created_at","updated_at"
        ]].rename( columns = {"VALOR" : "value" , "OBSERVACIONES" : "observations"} )

        self.bulk_create( df_insert, JudicialTitles,df_insert.columns )
        
        





