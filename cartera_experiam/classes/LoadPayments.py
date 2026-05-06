from miosv2_etl.Load import Load
from django.utils import timezone
from cartera_experiam.models import Clients, Dues, Promises, QuotaPromises, Pays, GeneralParameters, DuePromise
import numpy as np
import pandas as pd
import sys
import os
from django.core.files.storage import FileSystemStorage
from datetime import date, timedelta
from django.db import transaction
from django.db.models import Sum, F, Case, When, Value, OuterRef, Subquery, DecimalField
import calendar
import math
from django.db.models import Sum

# import environ

# env = environ.Env()
# environ.Env.read_env()

class LoadPayments(Load):

    def __init__(self, *args):
        super().__init__(*args)
        self.errors = pd.DataFrame(columns = ["identificacion","error"])

    def load(self):
        try:
            with transaction.atomic(using="cartera_experiam"):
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
        type_columns = { 'NIT': str, 'VALOR CANCELADO': str, 'FECHA DE PAGO': str, 'OBLIGACION': str}
        df_admin = pd.read_excel(self.upload.file , dtype = type_columns)
        df_admin.columns = df_admin.columns.str.strip()
        errors = pd.DataFrame(columns=["NIT CON ID","Error"])

        df = df_admin.copy()
        
        #Verifica campos obligatorios
        req_columns   = ['NIT', 'VALOR CANCELADO', 'FECHA DE PAGO', 'OBLIGACION']

        diff_req      = set(req_columns) - set(df.columns.to_list())

        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )

        # Tomar los registros que tengan datos vacías
        df_errors = df[df[['NIT', 'VALOR CANCELADO', 'FECHA DE PAGO', 'OBLIGACION']].isna().any(axis=1)]
        df = df.dropna(subset=['NIT', 'VALOR CANCELADO', 'FECHA DE PAGO', 'OBLIGACION'])

        df_errors = df_errors[['NIT', 'VALOR CANCELADO', 'FECHA DE PAGO', 'OBLIGACION']]
        df_errors['error'] = 'Validar campos Obligatorios, si va vacío en NIT, VALOR CANCELADO, FECHA DE PAGO o OBLIGACION'
        self.save_error_log(df_errors)

        df = df.replace({np.nan: None})

        df = df.rename( columns = {
            'NIT'          : 'identification',
            'VALOR CANCELADO' : 'mount_to_pay',
            'FECHA DE PAGO'   : 'pay_date',
            'OBLIGACION'      : 'numero_obligacion',
        } )


        df['identification'] = df['identification'].apply(lambda x: x.split('\n')[0])
        df['identification'].str.strip()
        df['numero_obligacion'] = df['numero_obligacion'].str.strip()
        df['mount_to_pay'] = df['mount_to_pay'].astype(float)
        
        # Convert pay_date to date format (YYYY-MM-DD)
        df['pay_date'] = pd.to_datetime(df['pay_date']).dt.date

        # Agrupa y suma los pagos de las obligaciones repetidas
        grouped_df = df.groupby(['identification', 'numero_obligacion'])['mount_to_pay'].sum().reset_index()

        # DataFrame que almacenara el valor del pago real
        valor = df[["identification", "numero_obligacion", "mount_to_pay"]].copy()

        # Verifica si los pagos realizados son iguales o diferentes
        valor['payment_check'] = valor.groupby(['identification', 'numero_obligacion'])['mount_to_pay'].transform(lambda x: 'sum' if x.nunique() == 1 else 'individual')

        # Se almacenan los pagos verificados
        valor['real_value_payment'] = valor.apply(lambda row: row['mount_to_pay'] if row['payment_check'] == 'individual' else grouped_df[(grouped_df['identification'] == row['identification']) & (grouped_df['numero_obligacion'] == row['numero_obligacion'])]['mount_to_pay'].values[0], axis=1)

        # Elimina la columna 'mount_to_pay' y realiza el merge con los pagos agrupados
        df = df.drop("mount_to_pay", axis=1) \
                    .merge(grouped_df, on=['identification', 'numero_obligacion']) \
                    .drop_duplicates(subset=['identification', 'numero_obligacion'], keep='first')

        # Se realiza la eliminación de los pagos que sean iguales
        valor.drop_duplicates(keep='first', inplace=True)
        valor.drop(columns=['payment_check', 'mount_to_pay'], inplace=True)

        #Consulta clientes
        # Clients
        clients = pd.DataFrame(Clients.objects.all().values("identification","id")).rename(columns = {"id":"client_id"})

        df = df.merge(clients, left_on = "identification" , right_on="identification") \
            .drop(columns = ["identification"])

        # Consulta dues para obtener due_id basado en numero_obligacion
        dues_for_merge = pd.DataFrame(Dues.objects.all().values("client_id", "numero_obligacion", "id")).rename(columns = {"id":"due_id"})
        df = df.merge(dues_for_merge, left_on = ["client_id", "numero_obligacion"] , right_on=["client_id", "numero_obligacion"], how="left")

        valor = valor.merge(clients, left_on = "identification" , right_on="identification").drop(columns = ["identification"])

        # Consulta dues
        # Convertir el QuerySet directamente en un DataFrame
        dues_model_df = pd.DataFrame(Dues.objects.filter(client_id__in=df['client_id'].to_list()))

        # Verificación que exista por lo menos una deuda
        if dues_model_df.empty:
            raise Exception( "Las identificaciones no coinciden")
        
        # Obtenemos la información de la promesa usando la tabla DuePromise
        # Obtener los due_ids únicos del dataframe
        due_ids_list = df['due_id'].dropna().unique().tolist()
        
        # Consultar la tabla DuePromise para obtener las relaciones due_id -> promise_id
        due_promise_relations = DuePromise.objects.filter(
            due_id__in=due_ids_list,
            deleted_at__isnull=True
        ).values('due_id', 'promise_id')
        
        # Convertir a DataFrame
        due_promise_df = pd.DataFrame(list(due_promise_relations))
        
        # Si hay relaciones, filtrar las promesas activas
        if not due_promise_df.empty:
            promise_ids = due_promise_df['promise_id'].unique().tolist()
            promises_queryset = Promises.objects.filter(
                id__in=promise_ids,
                promise_state_id__exact=22
            )
            promises_model_df = pd.DataFrame(promises_queryset.values('id', 'client_id'))
        else:
            promises_model_df = pd.DataFrame()

        
        if not promises_model_df.empty:
            
            # Hacer merge con due_promise_df para mantener la relación correcta due_id -> promise_id
            df = df.merge(due_promise_df, left_on="due_id", right_on="due_id", how="inner")
            
            # Verificar que las promesas estén activas y filtrar
            df = df[df['promise_id'].isin(promises_model_df['id'].tolist())]
            
            # Guardar el valor original del pago del Excel antes de distribuirlo
            df["value_excel"] = df["mount_to_pay"]

            # Actualización QuotaPromises

            # Usar los promise_id que ya están filtrados correctamente por DuePromise
            ids_list = df['promise_id'].unique().tolist()

            # Convertir el QuerySet directamente en un DataFrame
            quotas_model = QuotaPromises.objects.filter(promise_id__in=ids_list, quota_state_id__exact=22)

            quotas = pd.DataFrame(list(quotas_model.values("id" , "promise_id" , "value_quota" ,'amount_paid',"quota_state_id", 'mount_to_pay'))).rename(columns = {"mount_to_pay":"current_quota"})
            
            if not quotas.empty:

                # Asignar el DataFrame a la columna
                quotas["quotas_model"] = quotas_model

                #Reparte valor pagado entre todas las cuotas de promesas posibles
                df                  = df.merge( quotas , on="promise_id" , how="left" )
                df["promise_id"]    = df["promise_id"].fillna(0).astype(int)
                df["value_quota"]   = df["value_quota"].replace({np.nan :0})
                df["promise_id"]    = np.where( np.isnan(df["promise_id"]) , df["client_id"], df["promise_id"] )

                df["acom_quotas"]   = df.groupby(["promise_id"])["current_quota"].cumsum()

                df["mount_to_pay"]  = (df["mount_to_pay"] + df["current_quota"]) - df["acom_quotas"]
                df                  = df[ df["mount_to_pay"] > 0 ]
                df["mount_to_pay"]  = np.where((df["mount_to_pay"] > df["current_quota"]) & ( df["quotas_model"].notnull() ) , df["value_quota"], df["mount_to_pay"])
                df                  = df.drop("acom_quotas",axis=1)
                df["updated_at"]    = timezone.now()

                #Marca como pagadas las promesas cuyo valor sea igual o mayor a la cuota
                pay_ok_filter = (df['mount_to_pay'] >= df["current_quota"]) & ( df["quotas_model"].notna() )
                df[pay_ok_filter].apply(self.mark_as_done,axis=1)

                columns_to_update = ['mount_to_pay', 'current_quota', 'value_quota', 'amount_paid','quota_state_id', 'updated_at', 'quotas_model']

                quotas_to_update = df[columns_to_update].copy()
                
                # Pagos completos
                pay_less_filter = (quotas_to_update["mount_to_pay"] < df["current_quota"])
                quotas_to_update[pay_less_filter].apply( self.paid_less , axis = 1 )

                #Actualiza cuota promesas en la base de datos
                self.bulk_update(quotas_to_update, 
                                QuotaPromises, 
                                list(quotas_to_update.drop(["quotas_model", 'current_quota', 'value_quota'],axis=1).columns), 
                                "quotas_model")


                self.mark_ended(df)

                df_pays               = df.copy()
                df_pays               = df_pays[["client_id", "promise_id", "due_id", "current_quota", "mount_to_pay", "pay_date", "value_excel"]] 
                df_pays["created_at"] = timezone.now()
                df_pays["updated_at"] = timezone.now()
                df_pays["rrhh_id"]    = self.upload.user_id

                df_pays.loc[df_pays["client_id"] == 0 , 'client_id'] = None

                for idx, row in df_pays.iterrows():
                    payment_amount_value = row.current_quota if row.mount_to_pay > row.current_quota else row.mount_to_pay
                    fee_value = payment_amount_value * 0.08
                    
                    pay = Pays(
                        client_id=row.client_id,
                        promise_id=row.promise_id if pd.notna(row.promise_id) else None,
                        due_id=row.due_id if pd.notna(row.due_id) else None,
                        payment_date=row.pay_date,
                        payment_amount=payment_amount_value,
                        fee=fee_value,
                        value_excel=row.value_excel,
                        created_at=row.created_at,
                        updated_at=row.updated_at,
                    )
                    pay.save()
                    #==================================================
                    # Kevin Farias
                    # 04/03/2026
                    # HU: Pago directo sin acuerdo
                    #==================================================
                    if not row.promise_id and row.due_id:
                        self.apply_direct_payment(row.due_id)

                # Actualiza el campo missing_value de promesas
                # Calcula el total pagado por cada promise_id usando agregación
                total_paid_per_promise = QuotaPromises.objects.filter(
                    promise_id=OuterRef('id')
                ).values('promise_id').annotate(
                    total_paid=Sum('amount_paid')
                )

                # Actualiza el modelo Promises recalculando missing_value
                Promises.objects.filter(
                    id__in=df["promise_id"].to_list(),
                    promise_state_id=22
                ).update(
                    missing_value=Case(
                        When(
                            amount_promise__gt=Subquery(total_paid_per_promise.values('total_paid')),
                            then=F('amount_promise') - Subquery(total_paid_per_promise.values('total_paid'))
                        ),
                        default=Value(0),
                        output_field=DecimalField(max_digits=18, decimal_places=2)
                    ),
                    updated_at=timezone.now()
                )

        else:

            # ==========================================
            # Kevin Farias
            # 04/03/2026
            # PAGOS SIN PROMESA (HU Pago directo)
            # ==========================================

            df_pays = df.copy()

            df_pays["created_at"] = timezone.now()
            df_pays["updated_at"] = timezone.now()
            df_pays["rrhh_id"] = self.upload.user_id

            for idx, row in df_pays.iterrows():

                payment_amount_value = row.mount_to_pay
                fee_value = payment_amount_value * 0.08

                pay = Pays(
                    client_id=row.client_id,
                    due_id=row.due_id,
                    payment_date=row.pay_date,
                    payment_amount=payment_amount_value,
                    fee=fee_value,
                    value_excel=row.mount_to_pay,
                    created_at=row.created_at,
                    updated_at=row.updated_at,
                )

                pay.save()

                # Aplicar HU pago directo
                if row.due_id:
                    self.apply_direct_payment(row.due_id)
    
    #==================================================
    # Kevin Farias
    # 04/03/2026
    # HU: Metodo para aplicar pago directo sin acuerdo
    #==================================================

    def apply_direct_payment(self, due_id):
        due = Dues.objects.filter(id=due_id).first()
        if not due:
            return

        total_paid = Pays.objects.filter(
            due_id=due_id,
            promise_id__isnull=True,
            deleted_at__isnull=True
        ).aggregate(total=Sum('payment_amount'))['total'] or 0

        #  USAR LA DEUDA INICIAL PARA CALCULAR
        saldo = float(due.total_deuda_inicial) - float(total_paid)

        #  ACTUALIZAR EL TOTAL_FIRMADO 
        due.total_firmado = max(saldo, 0)

        if saldo <= 0:
            due.state = 188  # PAGADA
        else:
            if due.state == 188:
                due.state = 186  # ACTIVA

        due.updated_at = timezone.now()
        due.save()
                    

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

        #Update paid dues - Solo las deudas relacionadas con las promesas pagadas
        if not udp_promises.empty:
            # Obtener las relaciones promise_id -> due_id desde DuePromise
            paid_promise_ids = udp_promises["id"].tolist()
            due_promise_relations = DuePromise.objects.filter(
                promise_id__in=paid_promise_ids,
                deleted_at__isnull=True
            ).values_list('due_id', flat=True)
            
            # Obtener solo las deudas específicas relacionadas con las promesas pagadas
            dues_to_update = Dues.objects.filter(
                id__in=list(due_promise_relations),
                client_id__in=df['client_id'].tolist()
            ).exclude(state=188).order_by("id").distinct()
            
            if dues_to_update.exists():
                udp_dues = pd.DataFrame(dues_to_update.values("id", 'client_id'))
                udp_dues["due_model"] = dues_to_update
                
                udp_dues.apply(
                    lambda x :
                        (setattr(x.due_model,"state",188) ,
                        setattr(x.due_model,"cancellation_date",timezone.now()),
                        setattr(x.due_model,"updated_at",timezone.now()) )
                    , axis=1
                )

                self.bulk_update(udp_dues,Dues,["state","cancellation_date", 'updated_at'],"due_model")

    def mark_as_done(self,row):
        """Marca una cuota como pagada

        Args:
            row (Series): Fila del DataFrame
        """
        row.quotas_model.amount_paid    = row.quotas_model.amount_paid + row['current_quota'] if row.quotas_model.amount_paid is not None else row['current_quota']
        row.quotas_model.quota_state_id = 23
        row.quotas_model.mount_to_pay   = row['value_quota'] - (row['amount_paid'] + row['current_quota'])
        row.quotas_model.updated_at     = row['updated_at']

    def paid_less(self,row):
        """Distribuye el pago realizado entre las cuotas de la promesa

        Args:
            row (Series): fila del df con la información del pago realizado
        """
        row.quotas_model.mount_to_pay = row.quotas_model.mount_to_pay - row.mount_to_pay
        row.quotas_model.amount_paid  = row.mount_to_pay if row.quotas_model.amount_paid is None else row.quotas_model.amount_paid + row.mount_to_pay
        row.quotas_model.updated_at   = row['updated_at']
