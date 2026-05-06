from cartera_aire.models import Uploads, Clients, Phones,Management,Emails
import pandas as pd
from django.utils import timezone
import sys
import os


class Gestion:
    def cargue( self , params , upload : Uploads ):
        try:
            df = pd.read_excel( upload.file )
            
            # check requierd excel columns
            req_columns = ["NIC","Fecha Gestion","Usuario","Gestion","Contacto","Tipificacion","Observaciones"]
            diff_req = set(req_columns) - set(df.columns.to_list()) 
            if len(diff_req) > 0:
                upload.observations = "Missing excel columns {}".format( ",".join(list(diff_req)) )
                upload.state = "finalizado"
                upload.save()
                return

            #Check required post variables
            req_post = ["upload_type"]
            diff_req = set(req_post) - set(list(params.keys())) 
            if len(diff_req) > 0:
                upload.observations = "Missing columns {}".format( ",".join(list(diff_req)) )
                upload.state = "finalizado"
                upload.save()
                return

            
            #Clean data
            df["NIC"] = df["NIC"].astype("string")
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
            df = df.merge( df_clients[["identification","id"]] , how = "left" , left_on="NIC", right_on="identification" ).rename(columns = {"id":"client_id"})
            

            if upload.upload_type_id == "4":
                #Merge Email
                df = df.merge( df_emails[["email","client_id"]] , how="left" , left_on=["client_id","Contacto"] , right_on=["client_id","email"] )
                df.loc[df["email"].isnull(),"error"] = "El email no le pertenece al cliente"
            else:
                #Merge Phones
                df = df.merge( df_phones[["phone","client_id"]] , how="left" , left_on=["client_id","Contacto"] , right_on=["client_id","phone"] )
                df.loc[df["phone"].isnull(),"error"] = "El número de teléfono no le pertenece al cliente"

            df.loc[df["client_id"].isnull(),"error"] = "Cliente no existe"
                

            filter_errors = df["error"].notnull()
            file_error_name = "result_{}.csv".format(upload.id)
            df[ filter_errors].to_csv("cartera_aire/error_files/{}".format(file_error_name))
            upload.file_errors = file_error_name;
            upload.visibility_error = True if len( df[filter_errors] ) > 0 else False
            upload.save()
            df = df[ ~filter_errors]
            df = df.fillna("")

            df['other_information'] = df[["Gestion","Contacto","Tipificacion"]] \
                .rename( columns={"Gestion":"gestion","Contacto":"contacto","Tipificacion":"tipificacion"} ) \
                .apply(lambda x: x.to_dict(), axis=1)
            
            self.insert_managements(df)

            upload.reg_act = len(df)
            upload.state="finalizado"
            upload.save()
            
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]

            upload.observations = "{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) )
            print("\n\nError: {}".format(upload.observations) )
            upload.visibility_error = True
            upload.state = "finalizado"
            upload.save()
            
    def insert_managements(self , df):
        data_list = []
        for index, data in df.iterrows():
            if len(data_list) > 1000:
                print("Inserta!")
                Management.objects.bulk_create(data_list)
                data_list = []
            
            tmp = Management(
                client_id               = data["client_id"],
                user                    = data["Usuario"],
                management_date         = data["Fecha Gestion"],
                observations            = data["Observaciones"],
                other_information       = data["other_information"],
                status                  = "masivo",
                obligation              = data["NIC"],
                created_at              = timezone.now(),
                updated_at              = timezone.now()
            )
            data_list.append( tmp )

        Management.objects.bulk_create(data_list)