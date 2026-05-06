from miosv2_etl.Load import Load
from django.utils import timezone
from cartera_popular_castigo.models import Clients, Dues, Phones, Addresses, Emails
import numpy as np
import pandas as pd
import sys
import os
from django.core.files.storage import FileSystemStorage
from datetime import date, timedelta
import calendar

# import environ

# env = environ.Env()
# environ.Env.read_env()

class LoadDemographics(Load):

    def __init__(self, *args):
        super().__init__(*args)
        self.errors = pd.DataFrame(columns = ["identificacion","error"])

    def load(self):
        try:
            self.process()
            self.upload.state = "finalizado"
            self.upload.updated_at = timezone.now()
            self.upload.save()
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            self.upload.observations = "{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno, str(e))[0:240]
            print("{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno, str(e)))
            self.upload.visibility_error = True
            self.upload.state = "finalizado"
            self.upload.save()

    def process(self):
        # Se obtiene el id del usuario
        user_id = self.request.POST.get("user_id")
        self.upload.user_id = user_id

        # Read files
        type_columns = {"IDENTITY_CODE":str, "DIRECCION":str}
        df_admin = pd.read_excel(self.upload.file , dtype = type_columns)
        df_admin.columns = df_admin.columns.str.strip()
        errors = pd.DataFrame(columns=["DIRECCION","Error"])

        # df_admin["load_type"] = 207
        df = df_admin.copy()

        #Required columns
        req_columns   = ['IDENTITY_CODE','DIRECCION','TIPO DE DATO']

        diff_req      = set(req_columns) - set(df.columns.to_list())

        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )

        # Tomar los registros que tengan datos vacías
        df_errors = df[df[['IDENTITY_CODE','DIRECCION','TIPO DE DATO']].isna().any(axis=1)]
        df = df.dropna(subset=['IDENTITY_CODE','DIRECCION','TIPO DE DATO'])

        df_errors = df_errors[['IDENTITY_CODE', 'DIRECCION', 'TIPO DE DATO']]
        df_errors['error'] = 'Validar campos Obligatorios, si va vacío en IDENTITY_CODE,DIRECCION o TIPO DE DATO'
        self.save_error_log(df_errors)

        df = df.replace({np.nan: None})

        df = df.rename(columns={ "IDENTITY_CODE":"identification" })

        df['identification'] = df['identification'].apply(lambda x: x.split('\n')[0])
        df['identification'] = df['identification'].str.strip()

        # Clients
        clients = pd.DataFrame(Clients.objects.all().values("identification","id")).rename(columns = {"id":"client_id"})

        #Phones
        df_celulares = pd.DataFrame({'identification' : [] , 'phone' : []})

        #Obtenemos los teléfonos en donde el tipo de dato sea TELEFONO
        telefonos_df = df[df["TIPO DE DATO"] == "TELEFONO"]

        # Iterar sobre las filas filtradas
        for index, row in telefonos_df.iterrows():
            identification = row["identification"]  # Obtener el identificador
            phone = row.iloc[1]  # Obtenemos el teléfono
            
            # Crear un DataFrame temporal con los datos procesados
            temp = pd.DataFrame({"identification": [identification], "phone": [phone]})
            
            # Concatenar el DataFrame temporal al acumulado
            df_celulares = pd.concat([df_celulares, temp], ignore_index=True)

        df_celulares = df_celulares[df_celulares["phone"].notnull()]
        df_celulares["telephone_type_id"] = 57

        phones = df_celulares

        phones = phones.merge(clients, left_on = "identification" , right_on="identification") \
            .drop(columns = ["identification"]) \
            
        phones["user"] = 1
        phones["created_at"] = timezone.now()
        phones["updated_at"] = timezone.now()
        phones = phones.drop_duplicates(subset=["phone","client_id"])

        phones_db = pd.DataFrame(Phones.objects.values("client_id","phone"))
        phones_db = pd.DataFrame(columns=["client_id","phone"]) if phones_db.empty else phones_db
        
        # Realizar un merge para identificar los registros duplicados
        phones = phones.merge(phones_db, on=["client_id", "phone"], how="outer", indicator=True )

        # Filtrar los registros que no están en los duplicados
        phones = phones[phones["_merge"] == "left_only"].drop(columns=["_merge"])
        
        #Se guardan los teléfonos
        self.bulk_create(phones,Phones,phones.columns)

        #Direcciones
        df_address = pd.DataFrame({'identification' : [] , 'address' : [], 'city': []})

        #Obtenemos las direcciones en donde el tipo de dato sea DIRECCION
        direcciones_df = df[df["TIPO DE DATO"] == "DIRECCION"]

        # Iterar sobre las filas filtradas
        for index, row in direcciones_df.iterrows():
            identification = row["identification"]  # Obtener el identificador
            direccion = row.iloc[1]  # Obtenemos la dirección
            ciudad = row.iloc[2]

            # Crear un DataFrame temporal con los datos procesados
            temp = pd.DataFrame({"identification": [identification], "address": [direccion], "city": [ciudad]})
            
            # Concatenar el DataFrame temporal al acumulado
            df_address = pd.concat([df_address, temp], ignore_index=True)

        df_address = df_address[df_address["address"].notnull()]

        addresses = df_address

        addresses = addresses.merge(clients, left_on = "identification" , right_on="identification") \
            .drop(columns = ["identification"]) \
            
        addresses = addresses.drop_duplicates(subset=["address","client_id"])

        addresses["created_at"] = timezone.now()
        addresses["updated_at"] = timezone.now()
        addresses['place_id']   = 1

        addresses_db = pd.DataFrame(Addresses.objects.values("client_id","address"))
        addresses_db = pd.DataFrame(columns=["client_id","address"]) if addresses_db.empty else addresses_db
        
        # Realizar un merge para identificar los registros duplicados
        addresses = addresses.merge(addresses_db, on=["client_id", "address"], how="outer", indicator=True)

        # Filtrar los registros que no están en los duplicados
        addresses = addresses[addresses["_merge"] == "left_only"].drop(columns=["_merge"])
        
        #Se guardan los teléfonos
        self.bulk_create(addresses,Addresses,addresses.columns)


        #Emails
        df_email = pd.DataFrame({'identification' : [] , 'email' : []})

        #Obtenemos los correos en donde el tipo de dato sea EMAIL
        emails_df = df[df["TIPO DE DATO"] == "EMAIL"]

        # Iterar sobre las filas filtradas
        for index, row in emails_df.iterrows():
            identification = row["identification"]  # Obtener el identificador
            correo = row.iloc[1]  # Obtenemos el correo
            
            # Crear un DataFrame temporal con los datos procesados
            temp = pd.DataFrame({"identification": [identification], "email": [correo]})
            
            # Concatenar el DataFrame temporal al acumulado
            df_email = pd.concat([df_email, temp], ignore_index=True)

        df_email = df_email[df_email["email"].notnull()]

        emails = df_email

        emails = emails.merge(clients, left_on = "identification" , right_on="identification") \
            .drop(columns = ["identification"]) \
            
        emails = emails.drop_duplicates(subset=["email","client_id"])

        emails["created_at"] = timezone.now()
        emails["updated_at"] = timezone.now()

        emails_db = pd.DataFrame(Emails.objects.values("client_id","email"))
        emails_db = pd.DataFrame(columns=["client_id","email"]) if emails_db.empty else emails_db
        
        # Realizar un merge para identificar los registros duplicados
        emails = emails.merge(emails_db, on=["client_id", "email"], how="outer", indicator=True)

        # Filtrar los registros que no están en los duplicados
        emails = emails[emails["_merge"] == "left_only"].drop(columns=["_merge"])

        #Se guardan los teléfonos
        self.bulk_create(emails,Emails,emails.columns)