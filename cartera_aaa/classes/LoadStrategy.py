from miosv2_etl.Load import Load
import os
import sys
import pandas as pd
import datetime
from cartera_aaa.models import Clients,Strategies,Assignments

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
        req_columns = ["POLIZA","Nombre"]
        
        #Crea dataframes
        df_excel = pd.read_excel(self.upload.file)
        

        diff_req = set(req_columns) - set(df_excel.columns.to_list()) 
        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )

        self.gerate_strategy(df_excel)
        self.upload.reg_act = len(join_data)
        
    def gerate_strategy(self,df_excel):
        df_clients = pd.DataFrame(list(Clients.objects.all().values()))
        #Crea la estrategia

        
        strategy =  Strategies()
        strategy.name = df_excel.iloc[0]["Nombre"]
        strategy.campaign_id = 1
        strategy.strategy_type_id = 40
        strategy.created_at = datetime.datetime.now()
        strategy.updated_at = datetime.datetime.now()
        strategy.save()


        df_excel["POLIZA"] = df_excel["POLIZA"].astype("string")
        df_clients["identification"] = df_clients["identification"].astype("string")

        join_data = df_excel.merge(df_clients,how="left", left_on='POLIZA',right_on='identification')

        #Inexistentent rows
        unexistent=  join_data[join_data["id"].isnull()][["POLIZA","POLIZA" ,"id"]]
        if( len(unexistent) > 0 ):
            unexistent.loc[unexistent["id"].isnull(), 'resultado'] = "Cliente no existe"
            unexistent.drop(["id"], axis=1, inplace=True)
            self.save_error_log(unexistent)
        
        #
        join_data = join_data[join_data["id"].notnull() ]
        join_data = join_data.fillna('')
        join_data["strategy_id"] = strategy.id
        join_data["created_at"] = datetime.datetime.now()
        join_data["updated_at"] = datetime.datetime.now()
        join_data["state_id"] = 147


        self.bulk_create(
                join_data[["POLIZA" , "strategy_id" ,"id" ,"created_at","updated_at" , "state_id"]],
                Assignments,
                ["obligation","strategy_id","client_id","created_at","updated_at","state_id"])


        return join_data