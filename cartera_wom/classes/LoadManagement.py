from miosv2_etl.Load import Load
from cartera_wom.models import Clients , Phones , Emails,Management
import os
import pandas as pd
import datetime
import sys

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
        req_columns = ["Documento Cliente","Obligacion","Fecha Gestion","Usuario","Gestion","Contacto","Tipificacion","Observaciones","Fecha Vencimiento","Estado"]
        
        #Crea dataframes
        df_excel   = pd.read_csv(self.upload.file,sep =";" , dtype = {"Contacto" : str} )
        df_clients = pd.DataFrame(list(Clients.objects.all().values()))
        diff_req   = set(req_columns) - set(df_excel.columns.to_list()) 
        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )


        if self.upload.upload_type_id == "4":
            df_phones = pd.DataFrame(list(Emails.objects.all().values()))
            right = ["email","client_id"]
        else:
            df_phones = pd.DataFrame(list(Phones.objects.all().values()))
            right = ["phone","client_id"]

        df_phones                     = df_phones.drop_duplicates(subset=right, keep='last')
        df_excel["Contacto"]          = df_excel["Contacto"].astype("string")
        df_excel["Documento Cliente"] = df_excel["Documento Cliente"].astype("string")
        df_clients["identification"]  = df_clients["identification"].astype("string")
        df_excel                      = df_excel.rename(columns={'Gestion': 'gestion', 'Contacto': 'contacto' , 'Tipificacion' : 'tipificacion'})
        join_data                     = df_excel.merge(df_clients,how="left",left_on='Documento Cliente',right_on='identification').merge(df_phones,how="left", left_on = ["contacto","id"] , right_on = right )

        #Inexistentent rows
        unexistent=  join_data[join_data["id_x"].isnull() | join_data["id_y"].isnull() ][["Documento Cliente","contacto" ,"id_x","id_y"]]
        if len(unexistent) > 0:
            unexistent.loc[unexistent["id_x"].isnull(), 'resultado'] = "Cliente no existe"
            unexistent.loc[unexistent["id_x"].notnull() & unexistent["id_y"].isnull() , 'resultado'] = "Contacto no existe"
            unexistent.drop(["id_x","id_y"], axis=1, inplace=True)
            unexistent_file_name = "cartera_wom/cargues_files/result_{}.csv".format(  self.upload.id) 
            unexistent.to_csv(unexistent_file_name )

        join_data['other_information'] = join_data[["gestion","contacto","tipificacion"]].apply(lambda x: x.to_dict(), axis=1)
        join_data = join_data[join_data["id_x"].notnull() & join_data["id_y"].notnull()]
        join_data = join_data.fillna('')

        #Date time formats
        join_data["Fecha Gestion"] = pd.to_datetime(join_data["Fecha Gestion"] ,format='%d-%m-%y')
        join_data["Fecha Vencimiento"] = pd.to_datetime(join_data["Fecha Vencimiento"] ,format='%d-%m-%y')

        #Add existing rows
        data_list = []
        for index, data in join_data.iterrows():
            if len(data_list) > 10000:
                print("Inserta!")
                Management.objects.bulk_create(data_list)
                data_list = []

            managment_tmp = Management(
                client_id            = data["client_id"],
                user                 = data["Usuario"],
                management_date      = None if pd.isnull(data["Fecha Gestion"]) else data["Fecha Gestion"],
                observations         = data["Observaciones"],
                other_information    = data["other_information"],
                status               = data["Estado"],
                management_next_date = None if pd.isnull(data["Fecha Vencimiento"]) else data["Fecha Vencimiento"],
                obligation           = data["Obligacion"],
                created_at           = datetime.datetime.now(),
                updated_at           = datetime.datetime.now()
            )
            data_list.append( managment_tmp )

        Management.objects.bulk_create(data_list)

        
        #Registro de cargues en upload
        self.upload.reg_act = len(join_data)
        self.upload.visibility_error = True if len(unexistent) > 0 else False
        self.upload.file_errors = unexistent_file_name if len(unexistent) > 0 else None
        