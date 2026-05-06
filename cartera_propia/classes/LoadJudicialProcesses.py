
from miosv2_etl.Load import Load
from django.utils import timezone
import os
import sys
import pandas as pd
from cartera_propia.models import Clients,GeneralParameters,JudicialTitles,VCities,Tipifications,JudicialProcesses


import environ

env = environ.Env()
environ.Env.read_env()

class LoadJudicialProcesses(Load):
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
        req_columns = ['IDENTIFICACION','CAMPANA','ÚLTIMO ESTADO','DÓNDE SE REVISA','NÚMERO DE PROCESO','ESTADO DEL PROCESO','DETALLE_ESTADO_PROCESO',
                       'ÚLTIMA ACTUACIÓN','CIUDAD','JUZGADO','EMAIL DE JUZGADO','OBSERVACIONES','CONFIRMACIÓN DE CESIONES','SOLICITUD DE MEDIDAS CAUTELARES',
                       'BIEN EMBARGADO']
        
        diff_req = set(req_columns) - set(df.columns.to_list()) 
        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )

        
        #Clean data
        for c in req_columns:
            df[c] = df[c].astype("string")

        #clients
        clients          = Clients.objects.values("id","identification")
        df_clients       = pd.DataFrame(list(clients))
        df_clients       = pd.DataFrame({"identification":[] , "id":[]}) if df_clients.empty else  df_clients

        g_params         = GeneralParameters.objects.values("id","name")
        df_g_params      = pd.DataFrame(list(g_params))
        df_g_params      = pd.DataFrame({"id":[] ,"name":[]}) if df_g_params.empty else  df_g_params

        cities           = VCities.objects.values("id","city")
        v_cities         = pd.DataFrame(list(cities))
        v_cities         = pd.DataFrame({"id":[] ,"city":[]}) if v_cities.empty else  v_cities

        tipifications    = Tipifications.objects.values("id","name")
        df_tipifications = pd.DataFrame(list(tipifications))
        df_tipifications = pd.DataFrame({"id":[] ,"name":[]}) if df_tipifications.empty else  df_tipifications

        #Validations

        df["error"] = None
        df = df.merge( df_clients , how="left" , left_on="IDENTIFICACION"  , right_on="identification" ) \
                .rename( columns = { "id" : "client_id" } )        
        df.loc[ (df["error"].isnull()) & (df["client_id"].isnull() ) , "error"] = "Identificación no encontrada"

        df = df.merge( df_g_params , how="left" , left_on="ESTADO DEL PROCESO"  , right_on="name" ) \
                .rename( columns = { "id" : "process_state" } )        
        df.loc[ (df["error"].isnull()) & (df["process_state"].isnull() ) , "error"] = "Estado del proceso no encontrado"

        df = df.merge( df_g_params , how="left" , left_on="CONFIRMACIÓN DE CESIONES"  , right_on="name" ) \
                .rename( columns = { "id" : "confirmation_assignments" } )        
        df.loc[ (df["error"].isnull()) & (df["confirmation_assignments"].isnull() ) , "error"] = "Confirmación de sesiones no encontadas"

        
        df = df.merge( df_g_params , how="left" , left_on="SOLICITUD DE MEDIDAS CAUTELARES"  , right_on="name" ) \
                .rename( columns = { "id" : "request_precautionary_measures" } )        
        df.loc[ (df["error"].isnull()) & (df["request_precautionary_measures"].isnull() ) , "error"] = "Medidas cautelares no encontadas"

        df = df.merge( df_tipifications , how="left" , left_on="DETALLE_ESTADO_PROCESO"  , right_on="name" ) \
                .rename( columns = { "id" : "process_state_detail" } )        
        df.loc[ (df["error"].isnull()) & (df["process_state_detail"].isnull() ) , "error"] = "Detalle de proceso no encontado"

        df = df.merge( v_cities , how="left" , left_on="CIUDAD"  , right_on="city" ) \
                .rename( columns = { "id" : "city_id" } )        
        df.loc[ (df["error"].isnull()) & (df["city_id"].isnull() ) , "error"] = "Ciudad no encontada no encontado"



        self.save_error_log(df[df["error"].notnull()][["IDENTIFICACION","error"]])

    

        
        #Inserta
        df = df[df["error"].isnull()]
        df["campaign_id"] = 1
        df["user_id"] = self.request.POST.get("user_id")
        df["created_at"] = timezone.now()
        df["updated_at"] = timezone.now()

        df_insert = df[[
            "campaign_id","client_id","process_state","process_state_detail","city_id","confirmation_assignments",
            "request_precautionary_measures",
            "ÚLTIMO ESTADO","DÓNDE SE REVISA","NÚMERO DE PROCESO","ÚLTIMA ACTUACIÓN","JUZGADO","EMAIL DE JUZGADO",
            "OBSERVACIONES","BIEN EMBARGADO","created_at","updated_at","user_id"
        ]].rename( columns = {
            "ÚLTIMO ESTADO"     : "last_state",
            "DÓNDE SE REVISA"   : "where_is_it_checked",
            "NÚMERO DE PROCESO" : "process_number",
            "ÚLTIMA ACTUACIÓN"  : "last_action",
            "JUZGADO"           : "court",
            "EMAIL DE JUZGADO"  : "court_email",
            "OBSERVACIONES"     : "observations",
            "BIEN EMBARGADO"    : "asset_seized"
            } )
        
        self.bulk_create( df_insert, JudicialProcesses,df_insert.columns )
        
        





