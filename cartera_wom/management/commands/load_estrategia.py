from django.core.management.base import BaseCommand, CommandError
from cartera_wom.models import Clients, Assignments, Strategies
import pandas as pd
import os
from os.path import exists
import datetime
import glob

class Command(BaseCommand):
    help = 'Closes the specified poll for voting'



    def add_arguments(self, parser):
        parser.add_argument("-p", "--path", type=str)


    def handle(self, *args, **options):

        base_path = "/mnt/wom2/"
        path = "{}Estrategia/".format(base_path)
        filenames = glob.glob(path + "/*.txt")

        

        req_columns = ["Documento Cliente","Obligacion","Nombre"]

        if( len(filenames) == 0 ):
            return "No stategies pending"
            

        


        # Carga excel
        excel_file = filenames[0]
        
        #Crea dataframes
        df_excel = pd.read_csv(excel_file,sep =";")
        df_clients = pd.DataFrame(list(Clients.objects.all().values()))

        diff_req = set(req_columns) - set(df_excel.columns.to_list()) 
        if len(diff_req) > 0:
            print( "Missing columns {}".format( ",".join(list(diff_req)) ) )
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
            unexistent.to_csv("{}logs/result_strategy_{}.csv".format( base_path , strategy.id)  )
        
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
        
        os.remove(excel_file)