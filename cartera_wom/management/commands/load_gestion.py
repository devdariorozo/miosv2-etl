from django.core.management.base import BaseCommand, CommandError
from cartera_wom.models import Clients, Phones, Emails, Management,Uploads,UploadTypes
import pandas as pd
import datetime
from os.path import exists
import os
import sys

class Command(BaseCommand):
    help = 'Closes the specified poll for voting'



    def add_arguments(self, parser):
        #parser.add_argument("-p", "--path", type=str)
        #parser.add_argument("-t", "--type", type=int) # 3 = SMS , 4= email ,5 = agente virtual , 6= whatsapp , ivr = 7
        pass


    def handle(self, *args, **options):
        req_columns = ["Documento Cliente","Obligacion","Fecha Gestion","Usuario","Gestion","Contacto","Tipificacion","Observaciones","Fecha Vencimiento","Estado"]


        #Get peding uploads files
        upld =  Uploads.objects.filter( upload_type_id__in=[3,4,5,6,7] , state="cargado" )
        
        if len(upld) == 0:
            return "There aren't pending files to upload"

        
        upload     = upld[0]
        base_path  = "/mnt/wom2/"
        excel_file = "{}Cargues_masivos/{}".format(base_path, upload.file )
        """

        upload = Uploads()
        upload.visibility = 1
        upload.user = "wilmar.vasquez"
        upload.created_at = datetime.datetime.now();
        upload.updated_at = datetime.datetime.now();
        upload.save()
        """
        
        if upload.file == "":
            upload.observations = "Filename is not valid"
            upload.state = "finalizado"
            upload.save()
            return 

        if not exists(excel_file):
            upload.observations = "File {} doesn't exists".format( excel_file )
            upload.state = "finalizado"
            upload.save()
            return

        
        """
        if not options["type"] in [ 3,6,7,5,4 ]:
            upload.observations = "Choose a valid type. 3 = SMS , 6= whatsapp , ivr = 7, 5 = agente virtual , 4= email"
            upload.save()
            return
        """


        # Carga excel
        #excel_file = options["path"]
        type = upload.upload_type_id
        
        #Crea dataframes
        df_excel   = pd.read_csv(excel_file,sep =";")
        df_clients = pd.DataFrame(list(Clients.objects.all().values()))
        upload.state = 'en_proceso'
        upload.save()

        diff_req = set(req_columns) - set(df_excel.columns.to_list()) 
        if len(diff_req) > 0:
            upload.observations = "Missing columns {}".format( ",".join(list(diff_req)) )
            upload.state = 'finalizado'
            upload.save()
            return


        if type == 4:
            df_phones = pd.DataFrame(list(Emails.objects.all().values()))
            right = ["email","client_id"]
        else:
            df_phones = pd.DataFrame(list(Phones.objects.all().values()))
            right = ["phone","client_id"]


        try:
            df_phones = df_phones.drop_duplicates(subset=right, keep='last')
            df_excel["Contacto"] = df_excel["Contacto"].astype("string")
            df_excel["Documento Cliente"] = df_excel["Documento Cliente"].astype("string")
            df_clients["identification"] = df_clients["identification"].astype("string")

            df_excel = df_excel.rename(columns={'Gestion': 'gestion', 'Contacto': 'contacto' , 'Tipificacion' : 'tipificacion'})


            

            join_data = df_excel.merge(df_clients,how="left",left_on='Documento Cliente',right_on='identification').merge(df_phones,how="left", left_on = ["contacto","id"] , right_on = right )

            

            #Inexistentent rows
            unexistent=  join_data[join_data["id_x"].isnull() | join_data["id_y"].isnull() ][["Documento Cliente","contacto" ,"id_x","id_y"]]
            unexistent.loc[unexistent["id_x"].isnull(), 'resultado'] = "Cliente no existe"
            unexistent.loc[unexistent["id_x"].notnull() & unexistent["id_y"].isnull() , 'resultado'] = "Contacto no existe"
            unexistent.drop(["id_x","id_y"], axis=1, inplace=True)
            unexistent.to_csv("{}logs/result_{}.csv".format( base_path , upload.id)  )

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
            upload.reg_act = len(join_data)
            #upload.observations = "{}".format( UploadTypes.objects.get(id = type).name)
            upload.visibility_error = True if len(unexistent) > 0 else False
            upload.file_errors = "result_{}.csv".format(upload.id) if len(unexistent) > 0 else None
            upload.state = 'finalizado'
            #upload.upload_type_id = type
            #upload.file=os.path.basename(options["path"]).split('/')[-1]
            upload.save()
        except Exception as ex:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]

            print("{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(ex) ))
            upload.observations = str(ex)
            upload.state = 'finalizado'
            upload.save()
        
        
        
        
        