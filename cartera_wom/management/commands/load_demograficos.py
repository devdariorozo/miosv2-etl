from django.core.management.base import BaseCommand, CommandError
from cartera_wom.models import Clients, Phones,Management,Emails,Uploads,UploadTypes
import pandas as pd
import datetime
from os.path import exists
import os


class Command(BaseCommand):
    help = 'Closes the specified poll for voting'



    def add_arguments(self, parser):
        parser.add_argument("-p", "--path", type=str)
        parser.add_argument("-t", "--type", type=int)


    def handle(self, *args, **options):


        req_columns = ["Documento Cliente" , "Contacto"]
        
        upld =  Uploads.objects.filter( upload_type_id__in=[8] , state="cargado" )

        if len(upld) == 0:
            return "There aren't pending files to upload"

        """

        upload = Uploads()
        upload.visibility = 1
        upload.user = "wilmar.vasquez"
        upload.created_at = datetime.datetime.now();
        upload.updated_at = datetime.datetime.now();
        upload.save()
        """

        upload     = upld[0]
        base_path  = "/mnt/wom2/"
        excel_file = "{}Demograficos/{}".format(base_path, upload.file )




        """

        if options["path"] is None:
            upload.observations = "Path file is missing"
            upload.save()
            return

        if not options["type"] in [1,2]:
            upload.observations = "Choose a valid type"
            upload.save()
            return
        """

        if not exists(excel_file):
            upload.observations = "File {} doesn't exists".format(excel_file)
            upload.state = "finalizado"
            upload.save()
            return


        if upload.file == "":
            upload.observations = "Filename is not valid"
            upload.state = "finalizado"
            upload.save()
            return 

        if upload.type not in ["1","2"]:
            upload.observations = "Set the type 1 = phones , 2 = emails"
            upload.state = "finalizado"
            upload.save()
            return 

        
        # Carga excel
        type = upload.type
        upload.state="en_proceso"
        upload.save()
        #excel_file = options["path"]
        
        try:
            #Crea dataframes
            df_excel = pd.read_csv(excel_file,sep =";")
            df_clients = pd.DataFrame(list(Clients.objects.all().values()))
            
            diff_req = set(req_columns) - set(df_excel.columns.to_list()) 
            if len(diff_req) > 0:
                upload.observations = "Missing columns {}".format( ",".join(list(diff_req)) )
                upload.state = "finalizado"
                upload.save()
                return


            df_excel["Contacto"] = df_excel["Contacto"].astype("string")
            df_excel["Documento_Cliente"] = df_excel["Documento Cliente"].astype("string")

            join_data = df_excel.merge(df_clients, how="left", left_on='Documento_Cliente',right_on='identification')


            

            #Inexistentent rows
            unexistent=  join_data[join_data["id"].isnull()][["Documento Cliente","Contacto" ,"id"]]
            unexistent['resultado'] = "Cliente no existe"
            unexistent.drop(["id"], axis=1, inplace=True)
            unexistent.to_csv("{}logs/result_{}.csv".format( base_path , upload.id)  )


            join_data = join_data[join_data["id"].notnull()]
            join_data = join_data.fillna('')


            
            data_list = []
            for index, data in join_data.iterrows():
                if len(data_list) > 10000:
                    if ( type == "1"):
                        Phones.objects.bulk_create(data_list)
                    elif( type == "2" ):
                        Emails.objects.bulk_create(data_list)
                    data_list = []

                if ( type == "1"):
                    demografico = Phones(
                        client_id = data["id"],
                        phone     = data["Contacto"]
                    )
                    data_list.append( demografico )
                elif( type == "2" ):
                    demografico = Emails(
                        client_id = data["id"],
                        email     = data["Contacto"]
                    )
                    data_list.append( demografico )

            if ( type == "1"):
                Phones.objects.bulk_create(data_list)
                print("Inserting phones!")
            elif( type == "2" ):
                Emails.objects.bulk_create(data_list)
            

            #Registro de cargues en upload
            upload.reg_act = len(join_data)
            #upload.observations = "Demograficos"
            #upload.upload_type_id = 8
            upload.visibility_error = True if len(unexistent) > 0 else False
            upload.file_errors = "result_{}.csv".format(upload.id) if len(unexistent) > 0 else None
            #upload.file=os.path.basename(options["path"]).split('/')[-1]
            upload.state = "finalizado"
            upload.save()
        except Exception as ex:
            upload.observations = str(ex)
            upload.state = 'finalizado'
            upload.save()        