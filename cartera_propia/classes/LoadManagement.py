from miosv2_etl.Load import Load
from django.utils import timezone
import os
import sys
import pandas as pd
from cartera_propia.models import Clients,Campaigns, Tipifications,ManagementGroups,C1VUsers,Management


import environ

env = environ.Env()
environ.Env.read_env()

class LoadManagement(Load):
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
        req_columns = ['IDENTIFICACION','CAMPANA','USUARIO','FECHA_GESTION','TIPIFICACION','TELEFONO_CONTACTO','OBSERVACIONES','FECHA_SIG_GESTION','EMAIL','ACCION',
                  'CONTACTO','AUTORIZA','TEL_LOCATED','VICIDIAL','CONSECUENCIA','MOTIVO_NO_PAGO','ENTIDAD_FINANCIERA','LLAMADA_TRANSFERIDA','ACTIVIDAD_ECONOMICA',
                  'FACTURA_EMAIL']
        
        diff_req = set(req_columns) - set(df.columns.to_list()) 
        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )
        
        #Clean data
        string_columns = [
            "FACTURA_EMAIL","IDENTIFICACION","CAMPANA","TIPIFICACION","TELEFONO_CONTACTO","OBSERVACIONES","EMAIL","ACCION","CONTACTO","AUTORIZA","TEL_LOCATED",
            "CONSECUENCIA","MOTIVO_NO_PAGO","ENTIDAD_FINANCIERA","LLAMADA_TRANSFERIDA","ACTIVIDAD_ECONOMICA",
        ]
        for c in string_columns:
            df[c] = df[c].astype("string")

        #Check user id
        user = C1VUsers.objects.filter( id = self.request.POST.get('user_id') )
        if user.count() < 1:
            raise Exception( "User doesn't exists in users table" )
        
        df["user_id"] = self.request.POST.get('user_id')
        df["management_next_date_manual"] = True
        df["reviewed"] = True
        df["status"] = 147
        df["created_at"] = timezone.now()
        df["updated_at"] = timezone.now()
        

        # Load information table
        clients            = Clients.objects.values("id","identification")
        campaigns          = Campaigns.objects.values("id","name")
        tipifications      = Tipifications.objects.values("id","name")
        management_groups  = ManagementGroups.objects.values("id","name")
        
        #Clients
        df_clients         = pd.DataFrame(list(clients))
        df_clients         = pd.DataFrame({"identification":[] , "id":[]}) if df_clients.empty else  df_clients

        #Campaigns
        df_campaigns       = pd.DataFrame(list(campaigns))
        df_campaigns       = pd.DataFrame({"name":[] , "id":[]}) if df_campaigns.empty else  df_campaigns

        #tipifications
        df_tipifications   = pd.DataFrame(list(tipifications))
        df_tipifications   = pd.DataFrame({"name":[] , "id":[]}) if df_tipifications.empty else  df_tipifications
        df_tipifications   = df_tipifications.drop_duplicates( subset=["name"])

        #Management groups
        df_m_groups        = pd.DataFrame(list(management_groups))
        df_m_groups        = pd.DataFrame({"name":[] , "id":[]}) if df_m_groups.empty else  df_m_groups
        df_m_groups        = df_m_groups.drop_duplicates( subset=["name"])

        #Match and checks
        #Clients
        match = df.merge( 
                    df_clients,
                    how      = "left",
                    left_on  = "IDENTIFICACION", 
                    right_on = "identification"
                    ).rename(columns = {"id":"client_id"})
        match["error"] = None
        match.loc[match["client_id"].isnull() , "error" ] = "Cliente no existe"
        
        #Campaigns
        match = match.merge( 
                    df_campaigns,
                    how      = "left",
                    left_on  = "CAMPANA", 
                    right_on = "name"
                    ).rename(columns = {"id":"campaign_id"})
        match.loc[match["campaign_id"].isnull() , "error" ] = "Campaña no existe"

        #Accion
        
        match = match.merge( 
                    df_m_groups,
                    how      = "left",
                    left_on  = "ACCION", 
                    right_on = "name"
                    ).rename( columns = { "id": "accion" } )
        
        match.loc[match["accion"].isnull() , "error" ] = "Accion no existe"
        match['accion'] = match['accion'].fillna(0).astype(int)
        
        #Consecuencia
        match = match.merge( 
                    df_m_groups,
                    how      = "left",
                    left_on  = "CONSECUENCIA", 
                    right_on = "name"
                    ).rename(columns = {"id":"consecuencia"})
        match.loc[match["consecuencia"].isnull() , "error" ] = "Consecuencia no existe"
        match['consecuencia'] = match['consecuencia'].fillna(0).astype(int)

        #Tipification
        match = match.merge( 
                    df_tipifications,
                    how      = "left",
                    left_on  = "TIPIFICACION", 
                    right_on = "name"
                    ).rename(columns = {"id":"tipification_id"})
        match.loc[match["tipification_id"].isnull() , "error" ] = "Tipificación no existe"
        match['tipification_id'] = match['tipification_id'].fillna(0).astype(int)

        #Contacto
        match = match.merge( 
                    df_tipifications,
                    how      = "left",
                    left_on  = "CONTACTO", 
                    right_on = "name"
                    ).rename(columns = {"id":"contacto"})
        match.loc[match["contacto"].isnull() , "error" ] = "Contacto no existe"
        match['contacto'] = match['contacto'].fillna(0).astype(int)
        

        #Motivo no pago
        match = match.merge( 
                    df_tipifications,
                    how      = "left",
                    left_on  = "MOTIVO_NO_PAGO", 
                    right_on = "name"
                    ).rename(columns = {"id":"motivo_no_pago"})
        match.loc[match["motivo_no_pago"].isnull() , "error" ] = "Motivo de no pago no existe"
        match['motivo_no_pago'] = match['motivo_no_pago'].fillna(0).astype(int)

        self.save_error_log(match[match["error"].notnull()][["IDENTIFICACION","error"]])
        df = match[match["error"].isnull()]
        
        #Other information column
        other_information = df[["accion","consecuencia","contacto","motivo_no_pago","AUTORIZA","ACTIVIDAD_ECONOMICA","EMAIL","ENTIDAD_FINANCIERA","FACTURA_EMAIL","TEL_LOCATED",
                        "LLAMADA_TRANSFERIDA","VICIDIAL"]].rename(columns={
                            "AUTORIZA": "autoriza",
                            "ACTIVIDAD_ECONOMICA": "actividad_economica",
                            "EMAIL": "email",
                            "ENTIDAD_FINANCIERA": "entidad_financiera",
                            "FACTURA_EMAIL": "factura_email",
                            "TEL_LOCATED": "tel_located",
                            "LLAMADA_TRANSFERIDA": "llamada_transferida",
                            "VICIDIAL": "vicidial"
        })
        

        df['other_information'] = other_information.apply(lambda row: row.to_dict(), axis=1)


        #Renaming columns
        df = df.rename(columns = {
            "TELEFONO_CONTACTO" : "contact",
            "FECHA_GESTION"     : "management_date",
            "FECHA_SIG_GESTION" : "management_next_date",
            "OBSERVACIONES"     : "observations",
        })[[
            "campaign_id",
            "client_id",
            "contact",
            "management_date",
            "reviewed",
            "status",
            "management_next_date_manual",
            "management_next_date",
            "observations",
            "tipification_id",
            "user_id",
            "other_information",
            "created_at",
            "updated_at"
        ]]

        self.bulk_create(df,Management,df.columns)

        self.upload.reg_act = len(df)

        