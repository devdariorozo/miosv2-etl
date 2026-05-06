from miosv2_etl.Load import Load
from cartera_wom.models import Clients , Phones , Emails,Management
import os
import sys
import pandas as pd
import datetime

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
        req_columns = ["Documento Cliente" , "Contacto"]
        if self.upload.type not in ["1","2"]:
            raise Exception( "Set the type 1 = phones , 2 = emails")

        #Crea dataframes
        df_excel = pd.read_csv( self.upload.file ,sep =";")
        df_clients = pd.DataFrame(list(Clients.objects.all().values()))
        
        diff_req = set(req_columns) - set(df_excel.columns.to_list()) 
        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )

        df_excel["Contacto"]          = df_excel["Contacto"].astype("string")
        df_excel["Documento_Cliente"] = df_excel["Documento Cliente"].astype("string")
        join_data                     = df_excel.merge(df_clients, how="left", left_on='Documento_Cliente',right_on='identification')

        #Inexistentent rows
        unexistent=  join_data[join_data["id"].isnull()][["Documento Cliente","Contacto" ,"id"]]
        unexistent['resultado'] = "Cliente no existe"
        unexistent.drop(["id"], axis=1, inplace=True)
        unexistent_file_name = "cartera_wom/cargues_files/result_{}.csv".format(  self.upload.id) 
        unexistent.to_csv(unexistent_file_name )


        join_data = join_data[join_data["id"].notnull()]
        join_data = join_data.fillna('')


        
        data_list = []
        for index, data in join_data.iterrows():
            if len(data_list) > 2000:
                if ( self.upload.type == "1"):
                    Phones.objects.bulk_create(data_list)
                elif( self.upload.type == "2" ):
                    Emails.objects.bulk_create(data_list)
                data_list = []

            if ( self.upload.type == "1"):
                demografico = Phones(
                    client_id = data["id"],
                    phone     = data["Contacto"]
                )
                data_list.append( demografico )
            elif( self.upload.type == "2" ):
                demografico = Emails(
                    client_id = data["id"],
                    email     = data["Contacto"]
                )
                data_list.append( demografico )

        if ( self.upload.type == "1"):
            Phones.objects.bulk_create(data_list)
            print("Inserting phones!")
        elif( self.upload.type == "2" ):
            Emails.objects.bulk_create(data_list)
        

        #Registro de cargues en upload
        self.upload.reg_act = len(join_data)
        self.upload.visibility_error = True if len(unexistent) > 0 else False
        self.upload.file_errors = unexistent_file_name if len(unexistent) > 0 else None