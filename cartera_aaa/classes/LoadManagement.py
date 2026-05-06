from miosv2_etl.Load import Load
import os
import pandas as pd
import sys
from cartera_aaa.models import Clients,  Phones, Emails,Management

class LoadManagement(Load):
    def load(self):
        try:
            self.process()
            self.upload.state = "finalizado"
            self.upload.save()
        except Exception as e:
            print(e)
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            self.upload.observations = "{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) )[0:240]
            self.upload.visibility_error = True
            self.upload.state = "finalizado"
            self.upload.save()



    def process(self):
        df = pd.read_excel( self.upload.file )
            
        # check requierd excel columns
        req_columns = ["POLIZA","Fecha Gestion","Usuario","Gestion","Contacto","Tipificacion","Observaciones","Fecha Asignacion"]

        diff_req = set(req_columns) - set(df.columns.to_list()) 
        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )


        #Clean data
        df["POLIZA"]   = df["POLIZA"].astype("string")
        df["Contacto"] = df["Contacto"].astype("string")

        #Get database objects
        clients = Clients.objects.all()

        df_clients = pd.DataFrame(list(clients.values()))
        df_phones  = pd.DataFrame(list(Phones.objects.all().values()))
        df_emails  = pd.DataFrame(list(Emails.objects.all().values()))


        df_clients  = pd.DataFrame({"identification":[] , "id":[]}) if df_clients.empty else  df_clients
        df_phones   = pd.DataFrame({"phone":[] , "client_id":[]}) if df_phones.empty else  df_phones
        df_emails   = pd.DataFrame({"email":[] , "client_id":[]}) if df_emails.empty else  df_emails

        #Merge clients
        df = df.merge( df_clients[["identification","id"]] , how = "left" , left_on="POLIZA", right_on="identification" ).rename(columns = {"id":"client_id"})

        if self.upload.upload_type_id == "4":
            #Merge Email
            df = df.merge( df_emails[["email","client_id"]] , how="left" , left_on=["client_id","Contacto"] , right_on=["client_id","email"] )
            df.loc[df["email"].isnull(),"error"] = "El email no le pertenece al cliente"
        else:
            #Merge Phones
            df = df.merge( df_phones[["phone","client_id"]] , how="left" , left_on=["client_id","Contacto"] , right_on=["client_id","phone"] )
            df.loc[df["phone"].isnull(),"error"] = "El número de teléfono no le pertenece al cliente"

        df.loc[df["client_id"].isnull(),"error"] = "Cliente no existe"
            

        filter_errors = df["error"].notnull()
        self.save_error_log(df[ filter_errors][["POLIZA","error"]])
        
        df = df[ ~filter_errors]
        df = df.fillna("")
        df["status"] = "MASIVO"

        df['other_information'] = df[["Gestion","Contacto","Tipificacion"]] \
            .rename( columns={"Gestion":"gestion","Contacto":"contacto","Tipificacion":"tipificacion"} ) \
            .apply(lambda x: x.to_dict(), axis=1)
        
        
        #self.insert_managements(df)
        #Create unexistent clients
        self.bulk_create(
            df[["client_id","Usuario","Fecha Gestion","Observaciones","other_information","status","POLIZA","POLIZA"]],
            Management,
            ["client_id","user","management_date","observations","other_information","status","obligation","identification_client"])

        self.upload.reg_act = len(df)
        