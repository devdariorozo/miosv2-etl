from miosv2_etl.Load import Load
from django.utils import timezone
from cartera_popular_castigo.models import Clients, Dues, Promises, QuotaPromises, GeneralParameters, Managements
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

class LoadAlready(Load):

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
        type_columns = {"CEDULA CON ID":str, "FOCO":str}
        df_admin = pd.read_excel(self.upload.file , dtype = type_columns)
        df_admin.columns = df_admin.columns.str.strip()
        errors = pd.DataFrame(columns=["CEDULA CON ID","Error"])

        df = df_admin.copy()
        
        #Required columns
        req_columns   = ['CEDULA CON ID','FOCO']

        diff_req      = set(req_columns) - set(df.columns.to_list())

        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )

        # Tomar los registros que tengan datos vacías
        df_errors = df[df[['CEDULA CON ID','FOCO']].isna().any(axis=1)]
        df = df.dropna(subset=['CEDULA CON ID','FOCO'])

        df_errors = df_errors[['CEDULA CON ID', 'FOCO']]
        df_errors['error'] = 'Validar campos Obligatorios, si va vacío en CEDULA CON ID o FOCO'
        self.save_error_log(df_errors)

        df = df.replace({np.nan: None})

        df = df.rename(columns={ "CEDULA CON ID":"identification" })

        df['identification'] = df['identification'].apply(lambda x: x.split('\n')[0])
        df['identification'] = df['identification'].str.strip()

        # Clients
        clients = pd.DataFrame(Clients.objects.all().values("identification","id")).rename(columns = {"id":"client_id"})

        #Gestión Fallecido
        df_gestionFallecido = pd.DataFrame({'identification' : []})

        #Obtenemos las identificaciones en donde el foco sea FALLECIDO
        fallecido_df = df[df["FOCO"] == "FALLECIDO"]

        # Iterar sobre las filas filtradas
        for index, row in fallecido_df.iterrows():
            identification = row["identification"]  # Obtener el identificador
            
            # Crear un DataFrame temporal con los datos procesados
            temp = pd.DataFrame({"identification": [identification]})
            
            # Concatenar el DataFrame temporal al acumulado
            df_gestionFallecido = pd.concat([df_gestionFallecido, temp], ignore_index=True)

        df_gestionFallecido = df_gestionFallecido[df_gestionFallecido["identification"].notnull()]

        df_gestionFallecido = df_gestionFallecido.merge(clients, left_on = "identification" , right_on="identification") \
            .drop(columns = ["identification"]) \
            
        df_gestionFallecido['contact'] = 207
        df_gestionFallecido['consequence'] = 9
        df_gestionFallecido["comments"] = 'Se cumple obligación por notificación de fallecimiento en cargue masivo'

        df_gestionFallecido = df_gestionFallecido.drop_duplicates(subset=["client_id"])


        # print(df_gestionFallecido)
        # return

        #Gestión reclamo
        df_gestionReclamo = pd.DataFrame({'identification' : []})

        #Obtenemos las identificaciones en donde el foco sea Reclamo
        reclamo_df = df[df["FOCO"] == "RECLAMO"]

        # Iterar sobre las filas filtradas
        for index, row in reclamo_df.iterrows():
            identification = row["identification"]  # Obtener el identificador
            
            # Crear un DataFrame temporal con los datos procesados
            temp = pd.DataFrame({"identification": [identification]})
            
            # Concatenar el DataFrame temporal al acumulado
            df_gestionReclamo = pd.concat([df_gestionReclamo, temp], ignore_index=True)

        df_gestionReclamo = df_gestionReclamo[df_gestionReclamo["identification"].notnull()]

        df_gestionReclamo = df_gestionReclamo.merge(clients, left_on = "identification" , right_on="identification") \
            .drop(columns = ["identification"]) \
            
        df_gestionReclamo['contact'] = 88
        df_gestionReclamo['consequence'] = 13
        df_gestionReclamo["comments"] = 'Se cumple obligación por reclamo en cargue masivo'

        df_gestionReclamo = df_gestionReclamo.drop_duplicates(subset=["client_id"])

        # Obtenemos todas las gestiones
        df_gestion = pd.concat([df_gestionFallecido, df_gestionReclamo], ignore_index=True)


        #Gestión ya pago
        df_gestionPago = pd.DataFrame({'identification' : []})

        #Obtenemos las identificaciones en donde el foco sea ya pago
        pago_df = df[df["FOCO"] == "YA PAGO"]

        # Iterar sobre las filas filtradas
        for index, row in pago_df.iterrows():
            identification = row["identification"]  # Obtener el identificador
            
            # Crear un DataFrame temporal con los datos procesados
            temp = pd.DataFrame({"identification": [identification]})
            
            # Concatenar el DataFrame temporal al acumulado
            df_gestionPago = pd.concat([df_gestionPago, temp], ignore_index=True)

        df_gestionPago = df_gestionPago[df_gestionPago["identification"].notnull()]

        df_gestionPago = df_gestionPago.merge(clients, left_on = "identification" , right_on="identification") \
            .drop(columns = ["identification"]) \

        df_gestionPago['contact'] = 96
        df_gestionPago['consequence'] = 21
        df_gestionPago["comments"] = 'Se cumple obligación por pago en cargue masivo'

        df_gestionPago = df_gestionPago.drop_duplicates(subset=["client_id"])

        # Obtenemos todas las gestiones
        df_gestion = pd.concat([df_gestion, df_gestionPago], ignore_index=True)
        
        ### ~ Asignar cuentas de Dues si tiene mas de una cuenta
        dues_list = Dues.objects.filter(client_id__in=df_gestion['client_id'].unique())
        dues_df = pd.DataFrame(list(dues_list.values('id', 'client_id')))
        dues_grouped = dues_df.groupby('client_id')['id'].apply(list).reset_index()
        df_gestion = df_gestion.merge(dues_grouped, how="left", left_on="client_id", right_on="client_id")
        df_gestion.rename(columns={'id': 'account_code'}, inplace=True)
        
        df_gestion["user"] = self.upload.user
        df_gestion["user_id"] = self.upload.user_id
        df_gestion["management_date"] = timezone.now()
        df_gestion["management_next_date"] = timezone.now()
        df_gestion["start_hour"] = timezone.now().time()
        df_gestion["end_hour"] = timezone.now().time()
        df_gestion["created_at"] = timezone.now()
        df_gestion["updated_at"] = timezone.now()
        df_gestion['action'] = 1
        df_gestion['contact_type'] = ''

        df_gestion['other_information'] = df_gestion[["action", "account_code", "contact", "consequence", "contact_type"]] \
        .apply(lambda x: x.to_dict(), axis=1)

        # Eliminar las columnas originales
        df_gestion.drop(columns=["action", "account_code", "contact", "consequence", "contact_type"], inplace=True)

        df_gestion = df_gestion.drop_duplicates(subset=['client_id'])

        # Actualización dues
        dues = pd.DataFrame(columns=['cancellation_date', 'dues_model'])

        # Convertir el QuerySet directamente en un DataFrame
        dues_model_df = pd.DataFrame(
            Dues.objects.filter(client_id__in=df_gestion['client_id'].to_list(),
            cancellation_date__isnull=True,
            deleted_at__isnull=True)
        )

        # Verificación que exista por lo menos una deuda
        if dues_model_df.empty:
            raise Exception( "Las identificaciones no coinciden")
        
        # Asignar el DataFrame a la columna
        dues["dues_model"] = dues_model_df

        # Asignar valores
        dues["cancellation_date"] = timezone.now().replace(microsecond=0)
        dues["updated_at"] = timezone.now().replace(microsecond=0)
        dues['state'] = GeneralParameters.objects.get(id=188)
        
        # Asignar valores en el modelo
        for idx,row in dues.iterrows():
            row.dues_model.updated_at = timezone.now()
            row.dues_model.cancellation_date = timezone.now()
            row.dues_model.state = row['state']

        self.bulk_update(dues, Dues, list(dues.drop("dues_model",axis=1).columns), "dues_model")

        #Se guardan las gestiones
        self.bulk_create(df_gestion, Managements, df_gestion.columns)

        # Actualización clients

        clients_df = pd.DataFrame(columns=['updated_at', 'active','clients_model'])

        # Convertir el QuerySet directamente en un DataFrame
        clients_model_df = pd.DataFrame(
            Clients.objects.filter(id__in=df_gestion['client_id'].to_list())
            .exclude(active__exact=0)
        )

        clients_df["clients_model"] = clients_model_df

        # Asignar valores
        clients_df["updated_at"] = timezone.now() 
        clients_df['active'] = 0

        # Asignar valores en el modelo
        for idx,row in clients_df.iterrows():
            row.clients_model.updated_at = timezone.now()
            row.clients_model.active = row['active']

        # Actualización de los clientes
        self.bulk_update(clients_df, Clients, list(clients_df.drop("clients_model",axis=1).columns), "clients_model")

        # Actualización promises

        # Obtenemos la información de la promesa
        promises_model_df = pd.DataFrame(Promises.objects.filter(client_id__in=df_gestion['client_id'].to_list(), promise_state_id__exact=22))
        
        if not promises_model_df.empty:
            promises = pd.DataFrame(columns=['promise_state', 'promises_model'])

            # Asignar el DataFrame a la columna
            promises["promises_model"] = promises_model_df

            # Asignar valores
            promises["updated_at"] = timezone.now()
            promises['promise_state'] = GeneralParameters.objects.get(id=23)
            promises['add_observation'] = df_gestion['comments']

            # Asignar valores en el modelo
            for idx,row in promises.iterrows():
                row.promises_model.updated_at = timezone.now()
                row.promises_model.promise_state = row['promise_state']
                row.promises_model.add_observation = row['add_observation']

            # Actualización QuotaPromises

            # Obtenemos el Id de la promesa
            promises_queryset = Promises.objects.filter(
                client_id__in=df_gestion['client_id'].to_list(), 
                promise_state_id__exact=22
            )

            ids_list = [promise.id for promise in promises_queryset]

            # Convertir el QuerySet directamente en un DataFrame
            quotas_model_df = pd.DataFrame(QuotaPromises.objects.filter(promise_id__in=ids_list, quota_state_id__exact=22))
            
            if not quotas_model_df.empty:

                quotas = pd.DataFrame(columns=['quota_state', 'quotas_model'])
                
                # Asignar el DataFrame a la columna
                quotas["quotas_model"] = quotas_model_df

                # Asignar valores
                quotas["updated_at"] = timezone.now()
                quotas['quota_state'] = GeneralParameters.objects.get(id=23)

                # Asignar valores en el modelo
                for idx,row in quotas.iterrows():
                    row.quotas_model.updated_at = timezone.now()
                    row.quotas_model.quota_state = row['quota_state']

                self.bulk_update(quotas, QuotaPromises, list(quotas.drop("quotas_model",axis=1).columns), "quotas_model")

            self.bulk_update(promises, Promises, list(promises.drop("promises_model",axis=1).columns), "promises_model")

        