from miosv2_etl.Load import Load
from django.utils import timezone
from cartera_popular_castigo.models import Clients, Dues, Promises, QuotaPromises, Pays, GeneralParameters
import numpy as np
import pandas as pd
import sys
import os
from django.core.files.storage import FileSystemStorage
from datetime import date, timedelta
from django.db import transaction
import calendar
import math

# import environ

# env = environ.Env()
# environ.Env.read_env()

class LoadPayments(Load):

    def __init__(self, *args):
        super().__init__(*args)
        self.errors = pd.DataFrame(columns = ["identificacion","error"])

    def load(self):
        try:
            with transaction.atomic(using="cartera_popular_castigo"):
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
        type_columns = { 'CEDULA': str, 'VALOR CANCELADO': str, 'FECHA DE PAGO': str, 'RECAUDO': str,
                        'Honorarios CS': str, 'nombre': str, 'CARTERA': str, 'TIPO DE CAMPAÑA': str }
        df_admin = pd.read_excel(self.upload.file , dtype = type_columns)
        df_admin.columns = df_admin.columns.str.strip()
        errors = pd.DataFrame(columns=["CEDULA CON ID","Error"])

        df = df_admin.copy()
        
        #Verifica campos obligatorios
        req_columns   = ['CEDULA', 'VALOR CANCELADO', 'FECHA DE PAGO', 'RECAUDO',
                        'Honorarios CS', 'nombre', 'CARTERA', 'TIPO DE CAMPAÑA' ]

        diff_req      = set(req_columns) - set(df.columns.to_list())

        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )

        # Tomar los registros que tengan datos vacías
        df_errors = df[df[['CEDULA', 'VALOR CANCELADO', 'FECHA DE PAGO', 'RECAUDO',
                        'Honorarios CS', 'nombre', 'CARTERA', 'TIPO DE CAMPAÑA' ]].isna().any(axis=1)]
        df = df.dropna(subset=['CEDULA', 'VALOR CANCELADO', 'FECHA DE PAGO', 'RECAUDO',
                        'Honorarios CS', 'nombre', 'CARTERA', 'TIPO DE CAMPAÑA' ])

        df_errors = df_errors[['CEDULA', 'VALOR CANCELADO', 'FECHA DE PAGO', 'RECAUDO',
                        'Honorarios CS', 'nombre', 'CARTERA', 'TIPO DE CAMPAÑA' ]]
        df_errors['error'] = 'Validar campos Obligatorios, si va vacío en CEDULA, VALOR CANCELADO, FECHA DE PAGO, RECAUDO, Honorarios CS, nombre, CARTERA o TIPO DE CAMPAÑA'
        self.save_error_log(df_errors)

        df = df.replace({np.nan: None})

        df = df.rename( columns = {
            'CEDULA'          : 'identification',
            'VALOR CANCELADO' : 'mount_to_pay',
            'FECHA DE PAGO'   : 'pay_date',
            'RECAUDO'         : 'collection',
            'Honorarios CS'   : 'fe_cs',
            'nombre'          : 'adviser',
            'CARTERA'         : 'cartera',
            'TIPO DE CAMPAÑA' : 'type_campaign'
        } )


        df['identification'] = df['identification'].apply(lambda x: x.split('\n')[0])
        df['identification'].str.strip()
        df['adviser'].str.strip()
        df['adviser'].str.strip()
        df['mount_to_pay'] = df['mount_to_pay'].astype(float)

        # Agrupa y suma los pagos de las obligaciones repetidas
        grouped_df = df.groupby('identification')['mount_to_pay'].sum().reset_index()

        # DataFrame que almacenara el valor del pago real
        valor = df[["identification", "mount_to_pay"]].copy()

        # Verifica si los pagos realizados son iguales o diferentes
        valor['payment_check'] = valor.groupby('identification')['mount_to_pay'].transform(lambda x: 'sum' if x.nunique() == 1 else 'individual')

        # Se almacenan los pagos verificados
        valor['real_value_payment'] = valor.apply(lambda row: row['mount_to_pay'] if row['payment_check'] == 'individual' else grouped_df[grouped_df['identification'] == row['identification']]['mount_to_pay'].values[0], axis=1)

        # Elimina la columna 'mount_to_pay' y realiza el merge con los pagos agrupados
        df = df.drop("mount_to_pay", axis=1) \
                    .merge(grouped_df, on='identification') \
                    .drop_duplicates(subset='identification', keep='first')

        # Se realiza la eliminación de los pagos que sean iguales
        valor.drop_duplicates(keep='first', inplace=True)
        valor.drop(columns=['payment_check', 'mount_to_pay'], axis=1, inplace=True)

        #Consulta clientes
        # Clients
        clients = pd.DataFrame(Clients.objects.all().values("identification","id")).rename(columns = {"id":"client_id"})

        df = df.merge(clients, left_on = "identification" , right_on="identification") \
            .drop(columns = ["identification"])

        valor = valor.merge(clients, left_on = "identification" , right_on="identification").drop(columns = ["identification"])

        # Consulta dues
        # Convertir el QuerySet directamente en un DataFrame
        dues_model_df = pd.DataFrame(Dues.objects.filter(client_id__in=df['client_id'].to_list()))

        # Verificación que exista por lo menos una deuda
        if dues_model_df.empty:
            raise Exception( "Las identificaciones no coinciden")
        
        # Obtenemos la información de la promesa
        promises_model_df = pd.DataFrame(Promises.objects.filter(client_id__in=df['client_id'].to_list(), promise_state_id__exact=22))
        
        if not promises_model_df.empty:
            
            promises = pd.DataFrame(Promises.objects.all().values("client_id","id")).rename(columns = {"id":"promise_id"})

            df = df.merge(promises, left_on = "client_id" , right_on="client_id")

            # Actualización QuotaPromises

            # Obtenemos el Id de la promesa
            promises_queryset = Promises.objects.filter(
                client_id__in=df['client_id'].to_list(), 
                promise_state_id__exact=22
            )

            ids_list = [promise.id for promise in promises_queryset]

            # Convertir el QuerySet directamente en un DataFrame
            quotas_model = QuotaPromises.objects.filter(promise_id__in=ids_list, quota_state_id__exact=22)

            quotas = pd.DataFrame(list(quotas_model.values("id" , "promise_id" , "quota_value" ,'amount_paid',"quota_state_id", 'mount_to_pay'))).rename(columns = {"mount_to_pay":"current_quota"})
            
            if not quotas.empty:

                # Asignar el DataFrame a la columna
                quotas["quotas_model"] = quotas_model

                #Reparte valor pagado entre todas las cuotas de promesas posibles
                df                  = df.merge( quotas , on="promise_id" , how="left" )
                df["promise_id"]    = df["promise_id"].fillna(0).astype(int)
                df["quota_value"]   = df["quota_value"].replace({np.nan :0})
                df["promise_id"]    = np.where( np.isnan(df["promise_id"]) , df["client_id"], df["promise_id"] )

                df["acom_quotas"]   = df.groupby(["promise_id"])["current_quota"].cumsum()

                df["mount_to_pay"]  = (df["mount_to_pay"] + df["current_quota"]) - df["acom_quotas"]
                df                  = df[ df["mount_to_pay"] > 0 ]
                df["mount_to_pay"]  = np.where((df["mount_to_pay"] > df["current_quota"]) & ( df["quotas_model"].notnull() ) , df["quota_value"], df["mount_to_pay"])
                df                  = df.drop("acom_quotas",axis=1)
                df["updated_at"]    = timezone.now()

                #Marca como pagadas las promesas cuyo valor sea igual o mayor a la cuota
                pay_ok_filter = (df['mount_to_pay'] >= df["current_quota"]) & ( df["quotas_model"].notna() )
                df[pay_ok_filter].apply(self.mark_as_done,axis=1)

                columns_to_update = ['mount_to_pay', 'current_quota', 'quota_value', 'amount_paid','quota_state_id', 'updated_at', 'quotas_model']

                quotas_to_update = df[columns_to_update].copy()
                
                # Pagos completos
                pay_less_filter = (quotas_to_update["mount_to_pay"] < df["current_quota"])
                quotas_to_update[pay_less_filter].apply( self.paid_less , axis = 1 )

                #Actualiza cuota promesas en la base de datos
                self.bulk_update(quotas_to_update, 
                                QuotaPromises, 
                                list(quotas_to_update.drop(["quotas_model", 'current_quota', 'quota_value'],axis=1).columns), 
                                "quotas_model")


                self.mark_ended(df)

                df_pays               = df.copy()
                df_pays               = df_pays[["client_id", "current_quota", "mount_to_pay","pay_date", "collection", "fe_cs", "adviser", "cartera", "type_campaign"]] 
                df_pays["created_at"] = timezone.now()
                df_pays["updated_at"] = timezone.now()
                df_pays["rrhh_id"]    = self.upload.user_id

                df_pays.loc[df_pays["client_id"] == 0 , 'client_id'] = None
                
                # Realiza un merge entre df_pays y valor basado en el id del cliente
                merged_df = df_pays.merge(valor, left_on='client_id', right_on='client_id', how='inner')
                merged_df.drop_duplicates(subset=['client_id', 'current_quota', 'real_value_payment'], keep='first', inplace=True)

                for idx, row in merged_df.iterrows():
                    pay = Pays(
                        client_id=row.client_id,
                        mount_to_pay=(row.current_quota if row.mount_to_pay > row.current_quota else row.mount_to_pay),
                        pay_date=row.pay_date,
                        collection=row.collection,
                        fe_cs=row.fe_cs,
                        adviser=row.adviser,
                        cartera=row.cartera,
                        type_campaign=row.type_campaign,
                        rrhh_id=row.rrhh_id,
                        real_value_payment=row.real_value_payment,
                        created_at=row.created_at,
                        updated_at=row.updated_at,
                    )
                    pay.save()

    def mark_ended(self, df):
        """
        Mark promises and dues as ended
        """
        #Pending quotas
        quotas = QuotaPromises.objects.exclude(quota_state=23).order_by("id")
        quotas = quotas.exclude(quota_state=24)
        pending_quotas = pd.DataFrame(quotas.values("promise_id"))
        pending_quotas = pd.DataFrame(columns = ["promise_id"]) if pending_quotas.empty else pending_quotas
        pending_quotas["quota_model"] = quotas

        ##pending promises
        promises = Promises.objects.filter(client__in=df['client_id'].tolist()).exclude(promise_state=23).order_by("id")
        promises = promises.exclude(promise_state=24)
        pending_promises = pd.DataFrame(promises.values("id", 'client_id'))
        pending_promises = pd.DataFrame(columns = ["id", 'client_id']) if pending_promises.empty else pending_promises
        pending_promises["promise_model"] = promises

        ##pending Dues
        dues = Dues.objects.filter(client__in=df['client_id'].tolist()) \
                     .exclude(state=188) \
                     .order_by("id")\
                     .distinct()
        pending_dues = pd.DataFrame(dues.values("id", 'client_id'))
        pending_dues = pd.DataFrame(columns = ["id", 'client_id']) if pending_dues.empty else pending_dues
        pending_dues["due_model"] = dues

        #Update paid promises
        udp_promises = pending_promises[~pending_promises["id"].isin(pending_quotas["promise_id"])]
        udp_promises.apply(
            lambda x : (setattr(x.promise_model,"promise_state_id",23), 
                        setattr(x.promise_model,"updated_at",timezone.now())), axis=1
        )

        self.bulk_update(udp_promises,Promises,["promise_state_id", 'updated_at'],"promise_model")

        #Update paid dues ~ Esto se realiza mediante las promesas que se cancelen
        udp_dues = pending_dues[pending_dues["client_id"].isin(udp_promises["client_id"])]
        udp_dues.apply(
            lambda x :
                (setattr(x.due_model,"state_id",188) ,
                setattr(x.due_model,"cancellation_date",timezone.now()),
                setattr(x.due_model,"updated_at",timezone.now()) )
            , axis=1
        )

        self.bulk_update(udp_dues,Dues,["state_id","cancellation_date", 'updated_at'],"due_model")

    def mark_as_done(self,row):
        """Marca una cuota como pagada

        Args:
            row (Series): Fila del DataFrame
        """
        row.quotas_model.amount_paid    = row.quotas_model.amount_paid + row['current_quota'] if row.quotas_model.amount_paid is not None else row['current_quota']
        row.quotas_model.quota_state_id = 23
        row.quotas_model.mount_to_pay   = row['quota_value'] - (row['amount_paid'] + row['current_quota'])
        row.quotas_model.updated_at     = row['updated_at']

    def paid_less(self,row):
        """Distribuye el pago realizado entre las cuotas de la promesa

        Args:
            row (Series): fila del df con la información del pago realizado
        """
        row.quotas_model.mount_to_pay = row.quotas_model.mount_to_pay - row.mount_to_pay
        row.quotas_model.amount_paid  = row.mount_to_pay if row.quotas_model.amount_paid is None else row.quotas_model.amount_paid + row.mount_to_pay
        row.quotas_model.updated_at   = row['updated_at']
