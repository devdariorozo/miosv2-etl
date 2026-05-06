from miosv2_etl.Load import Load
from cartera_wom.models import Clients , Strategies , Assignments
import os
import sys
import pandas as pd
import datetime

class LoadStrategy(Load):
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
        req_columns = ["Documento Cliente","Obligacion","Nombre"]
        
        #Crea dataframes
        df_excel = pd.read_csv(self.upload.file ,sep =";")
        df_clients = pd.DataFrame(list(Clients.objects.all().values()))

        diff_req = set(req_columns) - set(df_excel.columns.to_list()) 
        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )
            return
        
        #Crea la estrategia

        
        strategy =  Strategies()
        strategy.name = df_excel.iloc[0]["Nombre"]
        strategy.campaign_id = 1
        strategy.strategy_type_id = 40
        strategy.created_at = datetime.datetime.now();
        strategy.updated_at = datetime.datetime.now();
        strategy.save()


        df_excel["Documento Cliente"] = df_excel["Documento Cliente"].astype("string")
        df_clients["identification"] = df_clients["identification"].astype("string")

        join_data = df_excel.merge(df_clients,how="left", left_on='Documento Cliente',right_on='identification')

        #Inexistentent rows
        unexistent=  join_data[join_data["id"].isnull()][["Documento Cliente","Obligacion" ,"id"]]
        if( len(unexistent) > 0 ):
            unexistent.loc[unexistent["id"].isnull(), 'resultado'] = "Cliente no existe"
            unexistent.drop(["id"], axis=1, inplace=True)
            self.save_error_log(unexistent)
        
        #
        join_data = join_data[join_data["id"].notnull() ]
        join_data = join_data.fillna('')


        
        
        
        data_list = []
        for index, data in join_data.iterrows():
            if len(data_list) > 10000:
                print("Inserta!")
                Assignments.objects.bulk_create(data_list)
                data_list = []

            managment_tmp = Assignments(
                obligation    = data["Obligacion"],
                strategy_id   = strategy.id,
                client_id     = data["id"],
                created_at    = datetime.datetime.now(),
                updated_at    = datetime.datetime.now(),
                state_id      = 147
            )
            data_list.append( managment_tmp )

        Assignments.objects.bulk_create(data_list)