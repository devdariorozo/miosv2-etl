from miosv2_etl.Load import Load
from django.utils import timezone
from cartera_sudameris.models import Clients, Dues, DuePromise, Promises, QuotaPromises, Pays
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
            with transaction.atomic(using="cartera_sudameris"):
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
        type_columns = { 'Deudor': str, 'OPERACION': str, 'TOTAL DE PAGO': str, 'FECHA PAGO': str, 'ESTADO CREDITO': str,
                        'FECHA APLICACION': str}
        df_admin = pd.read_excel(self.upload.file , dtype = type_columns)
        df_admin.columns = df_admin.columns.str.strip()
        errors = pd.DataFrame(columns=["Deudor CON ID","Error"])

        df = df_admin.copy()
        
        #Verifica campos obligatorios
        req_columns   = ['Deudor', 'OPERACION', 'TOTAL DE PAGO', 'FECHA PAGO', 'ESTADO CREDITO']

        diff_req      = set(req_columns) - set(df.columns.to_list())

        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )

        # Validar si hay algun valor de las columnas obligatorias vacío
        df_errors_Deudor = df[df['Deudor'].isna()].copy()
        df_errors_OPERACION = df[df['OPERACION'].isna()].copy()
        df_errors_TOTAL_DE_PAGO = df[df['TOTAL DE PAGO'].isna()].copy()
        df_errors_FECHA_PAGO = df[df['FECHA PAGO'].isna()].copy()
        df_errors_ESTADO_CREDITO = df[df['ESTADO CREDITO'].isna()].copy()

        if not df_errors_Deudor.empty or not df_errors_OPERACION.empty or not df_errors_TOTAL_DE_PAGO.empty or not df_errors_FECHA_PAGO.empty or not df_errors_ESTADO_CREDITO.empty:
            print('Errores en campos obligatorios')
            self.upload.observations = 'Se Encontraron Campos Obligatorios Vacíos, Por Favor Verificar columnas Deudor, OPERACION, TOTAL DE PAGO, FECHA PAGO, ESTADO CREDITO'
            self.upload.visibility_error = True
            self.upload.state = "finalizado"
            self.upload.save()
            return

        df = df.replace({np.nan: None})

        df = df.rename( columns = {
            'Deudor'            : 'identification',
            'OPERACION'         : 'account_code',
            'TOTAL DE PAGO'     : 'mount_to_pay',
            'FECHA PAGO'        : 'pay_date',
            'LLAVE (FECHA PAGO + OP)': 'key',
            'ESTADO CREDITO'    : 'statud_credit',
            'FECHA ASIGNACION'  : 'date_asigment'
        } )


        # Format date
        df['pay_date']          = pd.to_datetime(df['pay_date'], errors='coerce')
        df['pay_date']          = df['pay_date'].apply(lambda x: x.strftime('%Y-%m-%d') if pd.notnull(x) else None)
        df['date_asigment']     = pd.to_datetime(df['date_asigment'], errors='coerce')
        df['date_asigment']     = df['date_asigment'].apply(lambda x: x.strftime('%Y-%m-%d') if pd.notnull(x) else None)

        # Validar si hay alguna fecha nula
        df_errors_fecha1 = df[df['pay_date'].isna()].copy()
        df_errors_fecha2 = df[df['date_asigment'].isna()].copy()
        if not df_errors_fecha1.empty or not df_errors_fecha2.empty:
            print('Errores en fechas')
            self.upload.observations = 'Se Encontraron Fechas Con Formato Incorrecto'
            self.upload.visibility_error = True
            self.upload.state = "finalizado"
            self.upload.save()
            return


        df['identification'] = df['identification'].apply(lambda x: x.split('\n')[0])
        df['identification'].str.strip()
        df['mount_to_pay'] = df['mount_to_pay'].astype(float)

        # Agrupa y suma los pagos de las obligaciones repetidas por account_code
        grouped_df = df.groupby(['identification', 'account_code'])['mount_to_pay'].sum().reset_index()

        # DataFrame que almacenara el valor del pago real
        valor = df[["identification", "account_code", "mount_to_pay",
            "MIGRACION",
            "NOMBRE USUARIO ACTUAL",
            "CAMP",
            "compute_0014",
            "TIPO IDENTIFICACION",
            "CASA COBRANZA",
            "NOMBRE CASA COBRANZA",
            "FECHA APLICACION",
            "PROVEEDOR (FINAL)",
            "HONORARIOS + IVA",
            "TOTAL SIN HONORARIOS_def",
            "Observaciones",
            "COL/SUD",
            "opbs 2",
            "pay_date",
            "date_asigment",
            "key",
            "statud_credit"
        ]].copy()

        # Verifica si los pagos realizados son iguales o diferentes tomando en cuenta el account_code
        valor['payment_check'] = valor.groupby(['identification', 'account_code'])['mount_to_pay'].transform(lambda x: 'individual' if x.nunique() == 1 else 'individual')

        # Se almacenan los pagos verificados
        valor['real_value_payment'] = valor.apply(
            lambda row: row['mount_to_pay'] if row['payment_check'] == 'individual' 
            else grouped_df[(grouped_df['identification'] == row['identification']) & (grouped_df['account_code'] == row['account_code'])]['mount_to_pay'].values[0], 
            axis=1
        )
        # Elimina la columna 'mount_to_pay' y realiza el merge con los pagos agrupados
        df = df.drop("mount_to_pay", axis=1) \
                .merge(grouped_df, on=['identification', 'account_code']) \
                .drop_duplicates(subset=['identification', 'account_code'], keep='first')

        # Se realiza la eliminación de los pagos que sean iguales
        valor.drop_duplicates(keep='first', inplace=True)
        valor.drop(columns=['payment_check', 'mount_to_pay'], axis=1, inplace=True)

        #Consulta clientes
        # Clients
        clients = pd.DataFrame(Clients.objects.all().values("identification","id")).rename(columns = {"id":"client_id"})

        df = df.merge(clients, left_on = "identification" , right_on="identification") \
            .drop(columns = ["identification"])

        # Consulta si la deuda cargada es del Client_id respectivo
        existing_accounts = pd.DataFrame(Dues.objects.filter(
            client_id__in=df['client_id'],
            account_code__in=df['account_code']
        ).values('account_code'))
        if existing_accounts.empty:
            existing_accounts = pd.DataFrame(columns=['account_code'])

        # merge entre df y existing_accounts
        df = df.merge(existing_accounts, on='account_code', how='left', indicator=True)
        df_errors_accounts = df[df['_merge'] == 'left_only']
        df = df[df['_merge'] == 'both'].drop(columns=['_merge'])

        if not df_errors_accounts.empty:
            df_errors_accounts['error'] = 'Validar OPERACION, no encontrado en la base de datos'
            df_errors_accounts['----'] = '----'
            self.save_error_log(df_errors_accounts[['----', 'key', 'account_code', 'NOMBRE DEUDOR', 'error']])
            self.upload.observations = 'OPERACION No Encontradas en la Base de Datos, Por Favor Verificar'
            self.upload.visibility_error = True
            self.upload.state = "finalizado"
            self.upload.save()
            return

        valor = valor.merge(clients, left_on = "identification" , right_on="identification").drop(columns = ["identification"])

        # Consulta dues
        # Convertir el QuerySet directamente en un DataFrame
        dues_model_df = pd.DataFrame(Dues.objects.filter(account_code__in=df['account_code'].to_list()))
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
            quotas_model = QuotaPromises.objects.filter(promise_id__in=ids_list, quota_state_id__exact=22, account_code__in=df['account_code'].to_list())

            quotas = pd.DataFrame(list(quotas_model.values("id", "promise_id", "account_code" , "quota_value" ,'amount_payment', "mount_to_pay", 'quota_state_id'))).rename(columns = {"mount_to_pay":"current_quota"})
            # Replace NaN values with None - amount_payment
            quotas['amount_payment'] = quotas['amount_payment'].replace({np.nan: None})
            if not quotas.empty:

                # Asignar el DataFrame a la columna
                quotas["quotas_model"] = quotas_model

                #Reparte valor pagado entre todas las cuotas de promesas posibles
                df                  = df.merge( quotas , on=["promise_id", "account_code"] , how="left" )
                df["promise_id"]    = df["promise_id"].fillna(0).astype(int)
                df["quota_value"]   = df["quota_value"].replace({np.nan :0})
                df["promise_id"]    = np.where( np.isnan(df["promise_id"]) , df["client_id"], df["promise_id"] )

                df["acom_quotas"]   = df.groupby(["promise_id", "account_code"])["current_quota"].cumsum()

                df["mount_to_pay"]  = (df["mount_to_pay"] + df["current_quota"]) - df["acom_quotas"]
                df                  = df[ df["mount_to_pay"] > 0 ]
                df["mount_to_pay"]  = np.where((df["mount_to_pay"] > df["current_quota"]) & ( df["quotas_model"].notnull() ) , df["quota_value"], df["mount_to_pay"])
                df                  = df.drop("acom_quotas",axis=1)
                df["updated_at"]    = timezone.now()

                #Marca como pagadas las promesas cuyo valor sea igual o mayor a la cuota
                pay_ok_filter = (df['mount_to_pay'] >= df["current_quota"]) & ( df["quotas_model"].notna() )
                df[pay_ok_filter].apply(self.mark_as_done,axis=1)

                columns_to_update = ['mount_to_pay', 'current_quota', 'quota_value', 'amount_payment','quota_state_id', 'updated_at', 'quotas_model']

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
                df_pays               = df_pays[
                    [
                        "client_id", "account_code", "current_quota", "mount_to_pay"
                    ]
                ]

                df_pays["created_at"] = timezone.now()
                df_pays["updated_at"] = timezone.now()
                df_pays["rrhh_id"]    = self.upload.user_id

                df_pays.loc[df_pays["client_id"] == 0 , 'client_id'] = None
                
                # Realiza un merge entre df_pays y valor basado en el id del cliente
                merged_df = df_pays.merge(valor, on=['client_id', 'account_code'], how='inner')

                # Renombrar columnas
                merged_df = merged_df.rename(columns = {
                    "MIGRACION"             : "migration",
                    "NOMBRE USUARIO ACTUAL" : "name_user_act",
                    "CAMP"                  : "camp",
                    "compute_0014"          : "compute_0014",
                    "TIPO IDENTIFICACION"   : "type_identification",
                    "CASA COBRANZA"         : "punishment_house",
                    "NOMBRE CASA COBRANZA"  : "name_punishment_house",
                    "FECHA APLICACION"      : "application_date",
                    "PROVEEDOR (FINAL)"     : "supplier",
                    "HONORARIOS + IVA"      : "gac",
                    "TOTAL SIN HONORARIOS_def" : "total_without_gac",
                    "Observaciones"         : "observations",
                    "COL/SUD"               : "col_sud",
                    "opbs 2"                : "opbs",
                })
                # Fomatear fecha
                merged_df["application_date"] = pd.to_datetime(merged_df["application_date"], errors='coerce')
                merged_df['application_date'] = merged_df['application_date'].apply(lambda x: x.strftime('%Y-%m-%d') if pd.notnull(x) else None)

                merged_df["total_payment"] = merged_df["real_value_payment"]
                # Solo 2 decimales en merged_df.mount_to_pay
                merged_df.mount_to_pay = round(merged_df.mount_to_pay, 2)
                for idx, row in merged_df.iterrows():
                    pay = Pays(
                        client_id=row.client_id,
                        key=row.key,
                        account_code=row.account_code,
                        date_asigment=row.date_asigment,
                        statud_credit=row.statud_credit,
                        mount_to_pay=(row.current_quota if row.mount_to_pay > row.current_quota else row.mount_to_pay),
                        pay_date=row.pay_date,
                        migration=row.migration,
                        name_user_act=row.name_user_act,
                        camp=row.camp,
                        compute_0014=row.compute_0014,
                        type_identification=row.type_identification,
                        punishment_house=row.punishment_house,
                        name_punishment_house=row.name_punishment_house,
                        application_date=row.application_date,
                        supplier=row.supplier,
                        gac=row.gac,
                        total_without_gac=row.total_without_gac,
                        observations=row.observations,
                        col_sud=row.col_sud,
                        opbs=row.opbs,
                        total_payment=row.total_payment,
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
        quotas = QuotaPromises.objects.exclude(quota_state_id=23).order_by("id")
        quotas = quotas.exclude(quota_state_id=24)
        pending_quotas = pd.DataFrame(quotas.values("promise_id"))
        pending_quotas = pd.DataFrame(columns = ["promise_id"]) if pending_quotas.empty else pending_quotas
        pending_quotas["quota_model"] = quotas

        ##pending promises
        promises = Promises.objects.filter(client_id__in=df['client_id'].tolist()).exclude(promise_state_id=23).order_by("id")
        promises = promises.exclude(promise_state_id=24)
        pending_promises = pd.DataFrame(promises.values("id", 'client_id'))
        pending_promises = pd.DataFrame(columns = ["id", 'client_id']) if pending_promises.empty else pending_promises
        pending_promises["promise_model"] = promises

        #Update paid promises
        udp_promises = pending_promises[~pending_promises["id"].isin(pending_quotas["promise_id"])]
        udp_promises.apply(
            lambda x : (setattr(x.promise_model,"promise_state_id",23), 
                        setattr(x.promise_model,"updated_at",timezone.now())), axis=1
        )

        self.bulk_update(udp_promises,Promises,["promise_state_id", 'updated_at'],"promise_model")



        # Validar que promesa esta cumplida para asi cancelar la deuda
        promises_cumplidas = Promises.objects.filter(client_id__in=udp_promises["client_id"].tolist(), promise_state_id=23)
        # Si no hay promesas cumplidas, no se cancela la deuda
        if not promises_cumplidas:
            return

        # Obtener ID de deudas a cancelar segun el ID de las promesas cumplidas, consultar DuePromise
        dues_to_cancel = DuePromise.objects.filter(promise_id__in=promises_cumplidas)
        if not dues_to_cancel:
            return

        # Actualizar estado de deudas a cancelar
        udp_dues = Dues.objects.filter(id__in=dues_to_cancel.values_list('due_id', flat=True))
        if not udp_dues:
            return

        #
        udp_dues.update(state=188, cancellation_date=timezone.now(), updated_at=timezone.now())


    def mark_as_done(self,row):
        """Marca una cuota como pagada

        Args:
            row (Series): Fila del DataFrame
        """
        row.quotas_model.amount_payment     = row.quotas_model.amount_payment + row['current_quota'] if row.quotas_model.amount_payment is not None else row['current_quota']
        row.quotas_model.quota_state_id     = 23
        # Replace None values with 0 amount_payment
        row['amount_payment']               = row['amount_payment'] if row['amount_payment'] is not None else 0
        row.quotas_model.mount_to_pay       = row['quota_value'] - (row['amount_payment'] + row['current_quota'])
        row.quotas_model.updated_at         = row['updated_at']

    def paid_less(self,row):
        """Distribuye el pago realizado entre las cuotas de la promesa

        Args:
            row (Series): fila del df con la información del pago realizado
        """
        # Solo 2 decimales en row.mount_to_pay
        row.mount_to_pay = round(row.mount_to_pay, 2)
        row.quotas_model.mount_to_pay = row.quotas_model.mount_to_pay - row.mount_to_pay
        row.quotas_model.amount_payment  = row.mount_to_pay if row.quotas_model.amount_payment is None else row.quotas_model.amount_payment + row.mount_to_pay
        row.quotas_model.updated_at   = row['updated_at']
