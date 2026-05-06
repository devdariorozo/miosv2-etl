from miosv2_etl.Load import Load
import os
import sys
import pandas as pd
import datetime
from cartera_aaa.models import Clients,Phones,Emails

class LoadDemographic(Load):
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
        req_columns = ["POLIZA" , "Contacto"]
        if self.upload.type not in ["1","2"]:
            raise Exception( "Set the type 1 = phones , 2 = emails")

        #Crea dataframes
        df_excel = pd.read_excel( self.upload.file)
        df_clients = pd.DataFrame(list(Clients.objects.all().values()))
        phones = pd.DataFrame(list(Phones.objects.all().values())) if len(list(Phones.objects.all().values())) > 0 else pd.DataFrame(columns=["client_id","phone"])
        emails = pd.DataFrame(list(Emails.objects.all().values())) if len(list(Emails.objects.all().values())) > 0 else pd.DataFrame(columns=["client_id","email"])
        
        diff_req = set(req_columns) - set(df_excel.columns.to_list()) 
        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )

        df_excel["Contacto"]          = df_excel["Contacto"].astype("string")
        df_excel["Documento_Cliente"] = df_excel["POLIZA"].astype("string")
        join_data                     = df_excel.merge(df_clients, how="left", left_on='Documento_Cliente',right_on='identification')

        #Inexistentent rows
        unexistent=  join_data[join_data["id"].isnull()][["POLIZA","Contacto" ,"id"]]
        unexistent['resultado'] = "Cliente no existe"
        unexistent.drop(["id"], axis=1, inplace=True)
        
        
        

        join_data = join_data[join_data["id"].notnull()]
        join_data = join_data.fillna('')
        
        join_data["created_at"] = datetime.datetime.now()
        join_data["updated_at"] = datetime.datetime.now()
        

        if ( self.upload.type == "1"):
            #repeated
            repeated = join_data.merge( phones[["client_id","phone"]] , left_on=["id","Contacto"] , right_on=["client_id","phone"] , how="left" )
            join_data =repeated[repeated["phone"].isnull()] 
            repeated = repeated[repeated["phone"].notnull()]
            repeated["resultado"] = "Contacto ya existe"
            unexistent = pd.concat([unexistent,repeated[["POLIZA" , "Contacto" ,"resultado"]]])
            
            #create
            self.bulk_create(
                join_data[["id","Contacto","created_at","updated_at"]],
                Phones,
                ["client_id","phone","created_at","updated_at"])
        elif ( self.upload.type == "2"):
            #repeated
            repeated = join_data.merge( emails[["client_id","email"]] , left_on=["id","Contacto"] , right_on=["client_id","email"] , how="left" )
            join_data =repeated[repeated["email"].isnull()] 
            repeated = repeated[repeated["email"].notnull()]
            repeated["resultado"] = "Contacto ya existe"
            unexistent = pd.concat([unexistent,repeated[["POLIZA" , "Contacto" ,"resultado"]]])
            
            #create
            self.bulk_create(
                join_data[["id","Contacto","created_at","updated_at"]],
                Emails,
                ["client_id","email","created_at","updated_at"])
        
        
        

        #Registro de cargues en upload
        self.save_error_log(unexistent)
        self.upload.reg_act = len(join_data)