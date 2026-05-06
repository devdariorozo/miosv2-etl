from cartera_aire.models import Uploads,Clients, Phones, Addresses
import pandas as pd
import sys
import os
from django.utils import timezone

class Demografico:
    def cargue( self , params , upload : Uploads ):
        try:
            df = pd.read_excel( upload.file )

            # check requierd excel columns
            req_columns = ['NIC', 'Contacto'] if params["contact_type"] == "1" else ["NIC","TERRITORIAL","MUNICIPIO","CORREGIMIENTO","LOCALIDAD","DIRECCIÓN"]
            

            diff_req = set(req_columns) - set(df.columns.to_list()) 
            if len(diff_req) > 0:
                upload.observations = "Missing excel columns {}".format( ",".join(list(diff_req)) )
                upload.state = "finalizado"
                upload.save()
                return

            #Check required post variables
            req_post = ["contact_type","user"]
            diff_req = set(req_post) - set(list(params.keys())) 
            if len(diff_req) > 0:
                upload.observations = "Missing columns {}".format( ",".join(list(diff_req)) )
                upload.state = "finalizado"
                upload.save()
                return

            
            if str(params["contact_type"]) not in ["1","2"]:
                upload.observations = "upload_type is not valid"
                upload.state = "finalizado"
                upload.save()
                return

            df = df.drop_duplicates(subset=req_columns)

            
            #Clean data
            df["NIC"] = df["NIC"].astype("string")
            if (params["contact_type"] =="1"):
                df["Contacto"] = df["Contacto"].astype("string")
            elif( params["contact_type"] =="2" ):
                df["DIRECCIÓN"] = df["DIRECCIÓN"].astype("string")
            
            # Merge
            df_clients      = pd.DataFrame(list(Clients.objects.all().values()))
            df_clients      = pd.DataFrame({"identification":[] , "id":[]}) if df_clients.empty else  df_clients
            df              = df.merge(  df_clients[["identification","id"]], how="left" , left_on="NIC" , right_on="identification" ) 
            df["error"]     = ""
            df.loc[df["identification"].isnull(),"error" ]  = "Cliente no existe"
            file_error_name = "result_{}.csv".format(upload.id)
            df[df["identification"].isnull()].to_csv("cartera_aire/error_files/{}".format(file_error_name))
            upload.visibility_error = True if len(df["identification"].isnull()) > 0 else False
            upload.file_errors = file_error_name
            upload.save()

            
            df = df[df["identification"].notnull()]

            
            if (params["contact_type"] =="1"):
                df_phones  = pd.DataFrame(list(Phones.objects.all().values()))
                df_phones   = pd.DataFrame({"phone":[] , "client_id":[]}) if df_phones.empty else  df_phones
                df = df.merge( df_phones[["client_id","phone"]], how="left" , left_on=["id" , "Contacto"] , right_on=["client_id" , "phone" ] )
            elif( params["contact_type"] =="2" ):
                df_phones  = pd.DataFrame(list(Addresses.objects.all().values()))
                df_phones   = pd.DataFrame({"address":[] , "client_id":[]}) if df_phones.empty else  df_phones
                df = df.merge( df_phones[["client_id","address"]], how="left" , left_on=["id" , "DIRECCIÓN"] , right_on=["client_id" , "address" ] )
            

            
            filters = (df["identification"].notnull()) & (df["client_id"].isnull() )
            df = df[filters]
            

            if (params["contact_type"] =="1"):
                self.insert_telefonos(df , params["user"] )
            elif( params["contact_type"] =="2" ):
                self.insert_address(df , params["user"] )

            upload.reg_act = len(df)
            upload.state = "finalizado"
            upload.save()
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]

            upload.observations = "{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) )
            upload.visibility_error = True
            upload.state = "finalizado"
            upload.save()
    
    def insert_telefonos(self, df , user):
        data_list = []
        for index, data in df.iterrows():
            if len(data_list) > 1000:
                print("Inserta!")
                Phones.objects.bulk_create(data_list)
                data_list = []

            tmp = Phones(
                client_id        = data["id"],
                phone            = data["Contacto"],
                created_at       = timezone.now(),
                updated_at       = timezone.now(),
                user             = user
            )
            data_list.append( tmp )

        Phones.objects.bulk_create(data_list)

    def insert_address(self, df , user):
        data_list = []
        for index, data in df.iterrows():
            if len(data_list) > 1000:
                print("Inserta!")
                Addresses.objects.bulk_create(data_list)
                data_list = []

            tmp = Addresses(
                client_id        = data["id"],
                address          = data["DIRECCIÓN"],
                user             = user,
                territorial_id   = data["TERRITORIAL"],
                municipio_id     = data["MUNICIPIO"],
                corregimiento_id = data["CORREGIMIENTO"],
                localidad_id     = data["LOCALIDAD"],
                created_at       = timezone.now(),
                updated_at       = timezone.now(),
            )
            data_list.append( tmp )

        Addresses.objects.bulk_create(data_list)


