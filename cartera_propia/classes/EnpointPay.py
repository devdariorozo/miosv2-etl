from miosv2_etl.Load import Load
from django.utils import timezone
import os
import numpy as np
import sys
import pandas as pd
from cartera_propia.models import Clients,Dues , QuotaPromises , Promises , Parameters, C1VDues,Pays, Banks, PaymentMethods,DuePromise,UploadDetails,PaysQuotaPromises
from datetime import datetime
from django.db.models import Subquery, OuterRef, F, Sum, Case, When, Value, DecimalField, Q,Subquery, Count,  IntegerField
from django.db import transaction
from cartera_propia.db_selector_middleware import set_db_for_router
import json
import pymysql
import math

import environ

env = environ.Env()
environ.Env.read_env()

class EnpointPay(Load):

    def __init__(self, *args):
        self.limit_updates = 2000
        # super().__init__(*args)
        self.current_values_list = [
                "current_capital","current_gxc","current_intereses","current_intereses_moratorios","current_iva","current_otros_conceptos"
            ]
        self.int_mora_novacion    = float(Parameters.objects.get(id = 150 ).default_value)
        self.int_mora_cuotas      = float(Parameters.objects.get(id = 149 ).default_value)
        self.int_mora_contado     = float(Parameters.objects.get(id = 148 ).default_value)
        self.gastos_x_cobranza    = float(Parameters.objects.get(id = 132 ).default_value) / 100
        self.iva                  = float(Parameters.objects.get(id = 114 ).default_value) / 100

    def load(self, request):
        try:
            dict_data = request.POST.dict()
            with transaction.atomic(using=dict_data['cartera']):
                #choose database conection
                set_db_for_router(dict_data['cartera'])
                res = self.process(request)
                # Si es False hubo un error
                if (res[0] is False):
                    # Generamos un error para que transaction.atomic funcione correctamente
                    raise Exception(str(res[1]))

                return res
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            print("{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno, str(e)))
            return False, str(e)

    def process(self, request):
        try:
            # Convertir QueryDict a diccionario
            dict_data = request.POST.dict()
            
            # Validar si el pago ya está en proceso o procesado
            is_in_process, message, state, _ = self.check_payment_in_process(dict_data.get('trazabilityCode'))
            if state in ['en_proceso']:
                return False, message

            elif state in ['procesado']:
                return True, message
            
            # Registrar inicio del procesamiento
            log_id = self.log_payment_request(dict_data)

            
            # Crear DF
            df = pd.DataFrame([dict_data])
            df = df.drop("cartera",axis=1)

            payment_tolerance = 10000

            df["valor"]               = df["valor"].astype(float)
            df['cost_center_value']   = df['cost_center_value'].replace('', None)

            df["cedula"]              = df["cedula"].astype(str)
            df["obligacion"]          = df["obligacion"].astype(str)
            df['fecha_aplicacion']    = pd.to_datetime(df['fecha_aplicacion'])
            if "origin" not in df.columns:
                df["origin"] = "Pasarela de pagos"
            df = df[["fecha_aplicacion", "valor", "cedula", "obligacion", "banco", "medio_pago", "cost_center_value", "cost_center_name", "payment_reference", "origin"]]
            df["real_value_payment"]  = df["valor"]


            #Agrupa y suma los pagos de las obligaciones repetidas
            grouped_df = df.groupby('obligacion')['valor'].sum().reset_index()
            df         = df.drop("valor",axis=1) \
                            .merge(grouped_df, on='obligacion') \
                            .drop_duplicates(subset='obligacion', keep='first')

            #Consulta clientes
            clients       = Clients.objects.filter( identification__in = df["cedula"].to_list() )
            df_clients    = pd.DataFrame(list(clients.values("identification" ,"id")))
            df_clients    = pd.DataFrame({"identification":[] , "id":[]}) if df_clients.empty else  df_clients
            df_clients    = df_clients.rename( columns = {"id":"client_id"})

            #Consulta obligaciones
            dues                    = Dues.objects.all()
            df_dues                 = pd.DataFrame(list(dues.values("obligation","id" ,  "client_id","completed_obligation")))
            df_dues                 = pd.DataFrame({"obligation":[] , "id":[], "client_id":[],"completed_obligation":[]}) if df_dues.empty else  df_dues
            df_dues                 = df_dues.rename( columns = {"id":"due_id"})
            df_dues["model_due"]    = dues
            df_dues                 = df_dues.merge(  df_clients )

            df = self.validations(df , df_dues, dict_data)

            #Vista de obligaciones
            view_dues_filter = Dues.objects.filter(
                Q(obligation__in= df["obligacion"].to_list()) |
                Q(completed_obligation__in= df["obligacion"].to_list())
                ).values_list("obligation")

            dues                      = C1VDues.objects.filter( obligation__in = view_dues_filter)
            df_view_dues              = pd.DataFrame(list(dues.values("id")))
            df_view_dues              = pd.DataFrame({"id":[] }) if df_view_dues.empty else  df_view_dues
            df_view_dues["view_due"] = dues
            df_view_dues.rename(columns={"id":"due_id"} , inplace=True)

            #Consulta promesas
            promises                        = QuotaPromises.objects \
                                                .filter(
                                                    quota_state_id            = 22 ,
                                                    due_id__in                = df_dues["due_id"].to_list(),
                                                    promise__answer_id__in    = [32,204],
                                                    promise__promise_state_id = 22
                                                ) \
                                                .order_by('promise_id','fecha_pago')
            df_promises                     = pd.DataFrame(list(promises.values("id" , "promise_id" , "fecha_pago" , "current_quota" , "due_id" )))
            df_promises                     = pd.DataFrame({ "id":[], "promise_id":[] , "fecha_pago":[] , "current_quota" : [] , "due_id" :[] }) if df_promises.empty else df_promises
            df_promises['current_quota']    = df_promises['current_quota'].astype(int)

            # Validar si df esta vacio
            if len(df) == 0:
                # Retornar error
                self.update_payment_state(log_id, 'no_procesado')
                return False, "No se encontraron registros válidos para procesar. Validar log_error_pays"

            df = df.merge( df_view_dues , on="due_id" )
            if len(df) < 1:
                # Actualizar estado a procesado
                self.update_payment_state(log_id, 'procesado')
                return True, 'success'


            if len(df_promises) > 0:
                df_promises['fecha_pago']          = df_promises['fecha_pago'].dt.date
                df_promises["model_quota"]         = promises
                df_promises["last_quota"]          = ~df_promises.duplicated(subset="promise_id", keep="last") #Útlima Cuota
                df_promises["type_negociation_id"] = df_promises.apply( lambda x : x.model_quota.promise.type_negotiation_id , axis=1 )
                last_promises                   = df_promises[df_promises["last_quota"] == True] #Df con últimas cuotas de cada promesa
                last_promises                   = last_promises[["promise_id","model_quota"]].rename(columns = { "model_quota":"model_last_quota" })
                df_promises["answer_id"] = df_promises.apply( lambda x : x.model_quota.promise.answer_id , axis = 1 )


                #Reparte valor pagado entre todas las cuotas de promesas posibles
                df                  = df.merge( df_promises , on="due_id" , how="left" )
                df["promise_id"]    = df["promise_id"].fillna(0).astype(int)
                df["current_quota"] = df["current_quota"].replace({np.nan :0})
                df["promise_id"]    = np.where( np.isnan(df["promise_id"]) , df["obligation"], df["promise_id"] )
                df["acom_quotas"]   = df.groupby(["promise_id","due_id"])["current_quota"].cumsum()
                df["valor"]         = (df["valor"] + df["current_quota"]) - df["acom_quotas"]
                df                  = df[ df["valor"] > 0 ]
                df["valor"]         = np.where((df["valor"] > df["current_quota"]) & ( df["model_quota"].notnull() ) , df["current_quota"], df["valor"])
                df                  = df.drop("acom_quotas",axis=1)

                #Calcula recargo por días mora y se lo suma la última cuota de la promesa
                df[['fecha_aplicacion','fecha_pago']]   = df[['fecha_aplicacion','fecha_pago']].apply(pd.to_datetime)
                df["dias_mora"]                         = (df["fecha_aplicacion"] - df["fecha_pago"]).dt.days
                df["dias_mora"]                         = np.where( (df["dias_mora"] < 0) |  (np.isnan(df["dias_mora"])) , 0 , df["dias_mora"] )

                df = df.merge(last_promises, on="promise_id" , how="left")
                df.apply(self.late_fees , axis = 1)

                #Actualiza las últimas cuotas con las nuevas moras
                self.bulk_update(
                    df[df["dias_mora"] > 0],
                    QuotaPromises,
                    ["current_quota","dias_mora"],
                    "model_last_quota"
                    )



                #Calcula GXC, Interés y Capital parcial para aquellos pagos cuyo valor no supere el de la cuota (pagos incompletos)
                pay_less_filter = (df["valor"] < df["current_quota"])
                df[pay_less_filter].apply( self.paid_less , axis = 1 )

                
                if df["last_quota"].iloc[0] == True:
                    current_last_quota = df["model_last_quota"].iloc[0].current_quota if df["model_last_quota"].iloc[0] is not None else 0
                    if pay_less_filter.any():
                        # Ajustes para pagos con saldo menor a $10.000 si es la Ultima Cuota
                        aditional_payments_filter = pd.Series([True], name='valor') if current_last_quota <= payment_tolerance else pd.Series([False], name='valor')
                        aditional_payments = df[aditional_payments_filter]
                        aditional_payments.loc[:,"valor"] = aditional_payments["current_quota"] - aditional_payments["valor"]
                        aditional_payments.loc[:,"payment_reference"] = "Ajuste automático"

                        # Diferencia de 10.000
                        pay_ok_filter = (current_last_quota <= payment_tolerance) & ( df["model_quota"].notna() )
                        df[pay_ok_filter].apply( self.mark_as_done ,axis=1 )
                    else:
                        # Sumar el ral_value_payment con el monto_pagado de la última cuota
                        total_pagado = df["real_value_payment"].iloc[0] if df["model_last_quota"].iloc[0].monto_pagado is None else df["real_value_payment"].iloc[0] + df["model_last_quota"].iloc[0].monto_pagado

                        # Restar el current_last_quota con el real_value_payment
                        valor_to_pay = current_last_quota - df["real_value_payment"].iloc[0]

                        if valor_to_pay <= payment_tolerance and valor_to_pay >= 0:
                            aditional_payments_filter = pd.Series([True], name='valor')
                        else:
                            aditional_payments_filter = pd.Series([False], name='valor')
                        aditional_payments = df[aditional_payments_filter]
                        aditional_payments.loc[:,"valor"] = valor_to_pay
                        aditional_payments.loc[:,"payment_reference"] = "Ajuste automático"

                        if valor_to_pay < 0:
                            df['valor'] = current_last_quota if df["model_last_quota"].iloc[0].monto_pagado is None else current_last_quota + df["model_last_quota"].iloc[0].monto_pagado

                        # Diferencia de 10.000
                        pay_ok_filter = (valor_to_pay <= payment_tolerance) & ( df["model_quota"].notna() )
                        df[pay_ok_filter].apply( self.mark_as_done ,axis=1 )

                        # Cambiar el monto del ultimo pago si cumplio con los intereses moratorios y excede el valor de los mismos
                        if pay_ok_filter.any() and not aditional_payments_filter.any():
                            df['valor'] = current_last_quota

                        # Actualizar el valor monto pagado de la última cuota y el current_quota en caso de que aun se deban intereses moratorios
                        if valor_to_pay >= payment_tolerance:
                            df["model_quota"].iloc[0].monto_pagado = total_pagado
                            df["model_quota"].iloc[0].current_quota = valor_to_pay
                else:
                    aditional_payments = pd.DataFrame(columns = df.columns)
                    #Marca como pagadas las promesas cuyo valor sea igual o mayor a la cuota y esté entre los tiempos del acuerdo
                    pay_ok_filter = (df["valor"] >= df["current_quota"]) & ( df["model_quota"].notna() )
                    df[pay_ok_filter].apply( self.mark_as_done ,axis=1 )

                #Actualiza cuota promesas en la base de datos
                self.bulk_update(
                        df[df["model_quota"].notnull()],
                        QuotaPromises,
                        ["monto_pagado","quota_state_id" , "current_quota","dias_mora","intereses_moratorios"]
                        + self.current_values_list,
                        "model_quota"
                        )

                self.mark_ended(df)
                
            else:
                df["promise_id"] = None
                df["model_quota"] = None
                aditional_payments = pd.DataFrame(columns = df.columns)



            # Verifica pagos de deudas sin promesa,

            df[df["model_quota"].isnull()].apply( self.dues_witout_promises , axis = 1 )

            #Consulta en la vista de deudas
            dues_view                         = C1VDues.objects.filter( id__in = df["due_id"].to_list() )
            df_view_dues                      = pd.DataFrame(list(dues_view.values("id")))
            df_view_dues                      = pd.DataFrame({"id":[]}) if df_dues.empty else  df_view_dues
            df_view_dues                      = df_view_dues.rename( columns = {"id":"due_id"})
            df_view_dues["model_view_due"]    = dues_view

            df = pd.concat([df,aditional_payments]).reset_index()
            df_pays                         = df[["client_id","due_id","obligation" ,"fecha_aplicacion","valor" , "promise_id" , "model_quota" , "model_due" , "bank_id" ,
                                                "payment_method_id","cost_center_value","cost_center_name","payment_reference","real_value_payment","origin" ]] \
                                                .rename( columns    = {
                                                    "obligation":"obligation_number" ,
                                                    "fecha_aplicacion" : "pay_date" ,
                                                    "valor" : "mount_to_pay",
                                                    "payment_reference" : "reference"
                                                    } )
            df_pays                         = df_pays.merge(df_view_dues ,on = "due_id" , how="left" )
            df_pays["campaign_id"]          = 1
            df_pays["pay_type_id"]          = 159
            df_pays["pay_register_date"]    = timezone.now()
            df_pays["created_at"]           = timezone.now()
            df_pays["updated_at"]           = timezone.now()
            df_pays["clasification_id"]     = 5 # <------ corregir para dejar lo que corresponda según la tabla relacional!!!
            df_pays["state"]                = 203
            df_pays["pay_iva"]              = 0
            df_pays["pay_capital"]          = 0
            df_pays["pay_int_overdue"]      = 0
            df_pays["pay_other_concepts"]   = 0


            filter_quotas = df["model_quota"].isnull()
            df_pays["pay_capital"]          = df_pays.apply( lambda x : self.get_current_pay_value(x,"pay_capital")  , axis = 1)
            df_pays["pay_gxc"]              = df_pays.apply( lambda x : self.get_current_pay_value(x,"pay_gxc")  , axis = 1)
            df_pays["pay_int_cte"]          = df_pays.apply( lambda x : self.get_current_pay_value(x,"pay_int_cte")  , axis = 1)
            df_pays["pay_int_overdue"]      = df_pays.apply( lambda x : self.get_current_pay_value(x,"pay_int_overdue")  , axis = 1)
            df_pays["pay_other_concepts"]   = df_pays.apply( lambda x : self.get_current_pay_value(x,"pay_other_concepts")  , axis = 1)
            df_pays["pay_iva"]              = df_pays.apply( lambda x : self.get_current_pay_value(x,"pay_iva")  , axis = 1)

            df_pays.loc[filter_quotas,"pay_gxc"]       = df_pays["mount_to_pay"] * self.gastos_x_cobranza
            df_pays.loc[filter_quotas,"pay_iva"]       = df_pays["pay_gxc"] * self.iva
            df_pays.loc[filter_quotas,"pay_int_cte"]   = df_pays["mount_to_pay"] - (df_pays.loc[filter_quotas,"pay_gxc"] + df_pays.loc[filter_quotas,"pay_iva"])


            df_pays.loc[df_pays["promise_id"] == 0 ,'promise_id' ] = None
            df_pays                                     = df_pays.drop(["model_due","model_view_due"],axis = 1)


            #df_pays = df_pays.astype(object).replace(np.nan, None)
            min_pay_id = None
            for idx,row in df_pays.iterrows():

                pay = Pays(
                    client_id=row.client_id,
                    due_id=row.due_id,
                    obligation_number=row.obligation_number,
                    pay_date=row.pay_date,
                    mount_to_pay=row.mount_to_pay,
                    promise_id=row.promise_id,
                    bank_id=row.bank_id,
                    payment_method_id=row.payment_method_id,
                    cost_center_value=row.cost_center_value,
                    cost_center_name=row.cost_center_name,
                    campaign_id=row.campaign_id,
                    pay_type_id=row.pay_type_id,
                    pay_register_date=row.pay_register_date,
                    created_at=row.created_at,
                    updated_at=row.updated_at,
                    clasification_id=row.clasification_id,
                    state=row.state,
                    pay_iva=row.pay_iva,
                    pay_capital=row.pay_capital,
                    pay_int_overdue=row.pay_int_overdue,
                    pay_other_concepts=row.pay_other_concepts,
                    pay_gxc=row.pay_gxc,
                    pay_int_cte=row.pay_int_cte,
                    reference=row.reference,
                    real_value_payment=row.real_value_payment,
                    origin=row.origin,
                )
                pay.save()


                if isinstance(row.model_quota, QuotaPromises):
                    pays_quota_promises = PaysQuotaPromises(
                        pay_id = pay.id,
                        quota_promise_id =row.model_quota.id
                    )
                    pays_quota_promises.save()

                if min_pay_id is None:
                    min_pay_id = pay.id


            # Actualiza los campos outstanding_balance de promesas
            # Calculate the total_pay for each promise_id using aggregation
            total_pay_per_promise = QuotaPromises.objects.filter(promise_id=OuterRef('id')).values('promise_id').annotate(total_pay=Sum('monto_pagado'))
            total_to_pay_per_promise = QuotaPromises.objects.filter(promise_id=OuterRef('id')).values('promise_id').annotate(total_to_pay=Sum('current_quota'))

            # Update the Promises model
            Promises.objects.filter(id__in=df["promise_id"].to_list(), promise_state_id = 22).update(
                outstanding_balance=Case(
                    When(amount_promise__gt=Subquery(total_pay_per_promise.values('total_pay')), then=F('amount_promise') - Subquery(total_pay_per_promise.values('total_pay'))),
                    default=Value(0),
                    output_field=DecimalField(max_digits=10, decimal_places=2)
                ),
                total_outstanding_balance=Case(
                    When(amount_promise__gt=Subquery(total_to_pay_per_promise.values('total_to_pay')), then=Subquery(total_to_pay_per_promise.values('total_to_pay'))),
                    default=Value(0),
                    output_field=DecimalField(max_digits=10, decimal_places=2)
                )
            )

            # Actualizar estado a procesado
            self.update_payment_state(log_id, 'procesado')

            return True, 'success'
        except Exception as e:
            # Almacena errores
            conn = pymysql.connect(
                user=env('DB_LANDING_PAYS_USER'),
                password=env('DB_LANDING_PAYS_PASSWORD'),
                host=env('DB_LANDING_PAYS_HOST'),
                database=env('DB_LANDING_PAYS_NAME')
            )

            document        = dict_data['cedula']
            trazabilityCode = dict_data['trazabilityCode']
            cartera         = dict_data['cartera']
            obligation      = dict_data['obligacion']
            error_info = {
                "error_type": type(e).__name__,  # Nombre de la excepción
                "error_message": str(e),         # Mensaje de la excepción
                "error_details": repr(e)         # Representación completa de la excepción
            }
            error_json = json.dumps(error_info)
            created_at      = timezone.now().strftime('%Y-%m-%d %H:%M:%S')
            updated_at      = timezone.now().strftime('%Y-%m-%d %H:%M:%S')

            cursor = conn.cursor()
            new_error = (document, cartera, trazabilityCode, error_json, obligation, created_at, updated_at)
            cursor.execute("INSERT INTO log_error_pays (document, cartera, trazabilityCode, errors, obligation, created_at, updated_at) VALUES (%s, %s, %s, %s, %s, %s, %s)", new_error)
            conn.commit()
            cursor.close()
            conn.close()

            # Actualizar el estado a sin_procesar en caso de error
            self.update_payment_state(log_id, 'no_procesado')
            return False, e


    def dues_witout_promises(self , row ):
        """Verifica pagos de deudas sin promesa,
        Si alcanza el valor de la deuda la marca como cancelada

        Args:
            row (_type_): fila del dataframe
        """
        if row.view_due.current_total_value is not None and math.ceil(row.valor) >= math.ceil(row.view_due.current_total_value):
            row.model_due.state_id = 188
            row.model_due.cancellation_date = timezone.now()
            row.model_due.save()


    def mark_ended(self, df):
        """
        Mark promises and dues as ended
        """
        # Filter rows with model_quota not null
        df = df[~df['model_quota'].isnull()]
        #Pending quotas
        quotas = QuotaPromises.objects.exclude(quota_state_id=23).order_by("id")
        quotas = quotas.exclude(quota_state_id=24)
        pending_quotas = pd.DataFrame(quotas.values("promise_id","due_id"))
        pending_quotas = pd.DataFrame(columns = ["promise_id","due_id"]) if pending_quotas.empty else pending_quotas
        pending_quotas["quota_model"] = quotas

        ##pending promises
        promises = Promises.objects.filter(client_id__in=df['client_id'].tolist()).exclude(promise_state_id=23).exclude(promise_state_id=24).order_by("id")
        pending_promises = pd.DataFrame(promises.values("id"))
        pending_promises = pd.DataFrame(columns = ["id"]) if pending_promises.empty else pending_promises
        pending_promises["promise_model"] = promises

        ##pending Dues
        dues = Dues.objects.filter(
                Q(quotapromises__due_id__isnull=False) & 
                (Q(obligation__in=df['obligacion'].tolist()) | 
                Q(completed_obligation__in=df['obligacion'].tolist()))
            ) \
            .exclude(state = 188 ) \
            .order_by("id")\
            .distinct()
        pending_dues = pd.DataFrame(dues.values("id"))
        pending_dues = pd.DataFrame(columns = ["id"]) if pending_dues.empty else pending_dues
        pending_dues["due_model"] = dues

        #Update paid promises
        udp_pormises = pending_promises[~pending_promises["id"].isin(pending_quotas["promise_id"])]
        udp_pormises.apply(
            lambda x: (
                setattr(x.promise_model, "promise_state_id", 23),
                setattr(x.promise_model, "outstanding_balance", 0),
                setattr(x.promise_model, "total_outstanding_balance", 0)
            ),
            axis=1
        )
        self.bulk_update(udp_pormises, Promises, ["promise_state_id", "outstanding_balance", "total_outstanding_balance"], "promise_model")

        #Update paid dues
        udp_dues = pending_dues[~pending_dues["id"].isin(pending_quotas["due_id"])]
        if len(udp_dues) > 0:
            # Ver si todas las cuotas estan rotas
            udp_duesCopy = udp_dues.copy()
            udp_duesCopy['all_quotas_rotas'] = udp_duesCopy.apply(
                lambda x: QuotaPromises.objects.filter(due_id=x.id).exclude(quota_state_id=24).count() == 0,
                axis=1
            )
            # Tomar solo las False
            udp_duesCopy = udp_duesCopy[~udp_duesCopy['all_quotas_rotas']]
            udp_duesCopy.apply(
                lambda x :
                    (setattr(x.due_model,"state_id",188) ,
                    setattr(x.due_model,"cancellation_date",timezone.now()) )
                , axis=1
            )
            self.bulk_update(udp_duesCopy,Dues,["state_id","cancellation_date"],"due_model")


    def mark_as_done(self,row):
        """Marca una cuota como pagada

        Args:
            row (Series): Fila del dataframe
        """
        row.model_quota.monto_pagado        = row.model_quota.monto_pagado + row.model_quota.current_quota if row.model_quota.monto_pagado is not None else row.valor
        row.model_quota.quota_state_id      = 23
        for c in self.current_values_list:
            setattr(row.model_quota , c , 0 )
        
        row.model_quota.current_quota = 0

        if row.last_quota and row.model_quota.promise.type_negotiation_id == 36:
            # Deudas asociadas a la promesa
            dues_nov_id =  list(DuePromise.objects.filter( promise_id = row.promise_id ).values_list("due_id" , flat=True))

            dues_nov = Dues.objects.filter( id__in =  dues_nov_id)
            # Deuda de la obligacion cargada, actualizar state_id y cancellation_date
            dues_nov.filter(obligation = row.obligacion).update(state_id = 188, cancellation_date = timezone.now())

            # # Tomar deudas asociadas a la Novacion cargada, actualizar state_id
            dues_to_cancel = dues_nov.filter(obligation = row.obligacion).values('new_due_id')
            if not dues_to_cancel[0]['new_due_id'] == None:
                dues_to_cancel = [item['new_due_id'].split('-') for item in dues_to_cancel][0]
            else:
                dues_to_cancel = None

            while dues_to_cancel is not None:
                due = Dues.objects.filter( id__in =  dues_to_cancel)
                due.update(state_id = 188)

                # Ver si tiene promesas asociadas, para que las siga cancelando
                due_aso = due.values('new_due_id')
                if not due_aso[0]['new_due_id'] == None:
                    dues_to_cancel = [item['new_due_id'].split('-') for item in due.values('new_due_id')][0]
                else:
                    dues_to_cancel = None


    def paid_less(self,row):
        """Distribuye el pago realizado entre los diferentes conceptos
            gxc , intereses y capital, de manera proporcional

        Args:
            row (Series): fila del df con la información del pago realizado
        """
        row.model_quota.monto_pagado        = row.valor if row.model_quota.monto_pagado is None else row.model_quota.monto_pagado + row.valor
        for c in self.current_values_list:
            value = getattr(row.model_quota , c) if getattr(row.model_quota , c) is not None else 0
            current_value = value - (row.valor * value / row.model_quota.current_quota )
            setattr(row.model_quota , c , current_value )

        row.model_quota.current_quota       = row.model_quota.current_quota - row.valor

    def late_fees( self,row ):
        """ Calcula intereses moratorios
            Si la mora se presenta en la última cuota
            modifica model_quota, sino last_quota(que contiene el modelo de la última cuota)

        Args:
            row (series):  Contiene la fila a modficar, que presenta la mora
        """

        if row.dias_mora <= 0:
            row.dias_mora = 0

        if row.type_negociation_id == 34:
            interes_day = (self.int_mora_contado / 100 / 30) * row.dias_mora
        elif row.type_negociation_id == 35:
            interes_day = (self.int_mora_cuotas / 100 / 30) * row.dias_mora
        elif row.type_negociation_id == 36:
            interes_day = (self.int_mora_novacion / 100 / 30) * row.dias_mora

        row.model_quota.aplicacion_capital = 0 if row.model_quota.aplicacion_capital is None else row.model_quota.aplicacion_capital
        interes_mora = row.model_quota.aplicacion_capital * interes_day
        row.model_quota.dias_mora                       = row.dias_mora
        row.model_quota.intereses_moratorios            = interes_mora
        row.model_quota.save()


        #Actualiza el valor de la última cuota agregandole los intereses moratorios de todas las demás cuotas
        row.model_last_quota.monto_pagado = 0 if row.model_last_quota.monto_pagado is None else row.model_last_quota.monto_pagado
        interes_acom = row.model_last_quota.promise.quotapromises.all().aggregate(sum_mora=Sum('intereses_moratorios'))['sum_mora']
        row.model_last_quota.current_quota = (row.model_last_quota.valor_cuota - row.model_last_quota.monto_pagado) + interes_acom

    def get_current_pay_value( self , row , concept: str ) -> int:
        """Discrimina un pago en los conceptos del mismo como
            capital, interese, gxc, etc...
        Args:
            row (Series): fila del df con la información del pago
            concept (str): Tipo de parámetro a discriminar

        Returns:
            int: Equivalencia de pago
        """

        if concept == "pay_capital":
            due_capital_index           = "current_capital_balance"
            quota_capital_index         = "aplicacion_capital"
        elif concept == "pay_gxc":
            due_capital_index           = "current_gxc"
            quota_capital_index         = "aplicacion_gxc"
        elif concept == "pay_int_cte":
            due_capital_index           = "interest_value_caused"
            quota_capital_index         = "aplicacion_intereses"
        elif concept == "pay_int_overdue":
            due_capital_index           = "current_int_overdue"
            quota_capital_index         = "intereses_moratorios"
        elif concept == "pay_other_concepts":
            due_capital_index           = "current_other_concepts"
            quota_capital_index         = "current_otros_conceptos"
        elif concept == "pay_iva":
            due_capital_index           = "final_iva"
            quota_capital_index         = "iva"


        if pd.isnull(row.model_quota):
            # Calcula pago a capital con los valores del crédito

            if row.model_view_due.current_total_value is None :
                return 0

            try:
                factor_pay_capital = getattr(row.model_view_due, due_capital_index)  / row.model_view_due.current_total_value
            except Exception as ex:
                factor_pay_capital = 0

            result = row.mount_to_pay * factor_pay_capital
        else:
            #Calcula el pago a ca capital con los valores de la promesa
            if getattr(row.model_quota, quota_capital_index) is None:
                setattr(row.model_quota, quota_capital_index , 0)
            factor_pay_capital = getattr(row.model_quota, quota_capital_index)  / getattr(row.model_quota, "valor_cuota")
            result = row.mount_to_pay * factor_pay_capital

        return int(result)

    def validations(self,df,df_dues,dict_data):
        """Validaciones en cargue de archivo

        Args:
            df (Dataframe): df con la información cargada
        """
        #Valida obligaciones y clientes
        error_rep       = pd.DataFrame({"cedula" : [], "obligacion" : [] , "error":[] })
        current_date    = pd.to_datetime(datetime.now().date())
        df              = df.merge( df_dues[["identification","obligation","due_id"]] , how = "left" , right_on=["identification","obligation"] ,  left_on = ["cedula","obligacion"]  )
        df              = df.merge( df_dues[["identification","completed_obligation","due_id"]] , how = "left" , right_on=["identification","completed_obligation"] ,  left_on = ["cedula","obligacion"]  )
        df.rename(columns={"due_id_x":"due_id","identification_x":"identification"} , inplace=True)
        #Check with completed obligation column
        filter_completed_obl = (df["obligation"].isnull()) &  (df["completed_obligation"].notnull())
        df.loc[ filter_completed_obl, "obligation" ] = df.loc[filter_completed_obl,"completed_obligation"]
        df.loc[ filter_completed_obl, "due_id" ] = df.loc[filter_completed_obl,"due_id_y"]

        df_principal = df

        filter_errors   = df["obligation"].isnull()
        fil_obli_err   = df["obligation"].isnull()
        errors          = df[filter_errors][["cedula","obligacion"]]
        errors["error"] = "Identificación no corresponde a la obligación relacionada"
        error_rep       = pd.concat([error_rep,errors])
        df              = df[~filter_errors]
        df = df.merge(df_dues[["due_id","client_id","model_due"]] , on="due_id" )

        obli_err = False
        if len(df) == 0:
            obli_err = True
            df = pd.concat([df,df_principal])


        #Valida Bancos
        banks           = Banks.objects.all()
        df_banks        = pd.DataFrame(list(banks.values("name" ,"id")))
        # Drop duplicate name banks
        df_banks        = df_banks.drop_duplicates(subset=["name"])
        df_banks        = pd.DataFrame({"name":[] , "id":[]}) if df_banks.empty else  df_banks
        df_banks        = df_banks.rename( columns = {"id":"bank_id"})
        df              = df.merge( df_banks, how="left" , left_on = "banco" , right_on = "name" )
        filter_errors   = df["bank_id"].isnull()
        errors          = df[filter_errors][["cedula","obligacion"]]
        errors["error"] = "Banco no existe"
        error_rep       = pd.concat([error_rep,errors])
        df              = df[~filter_errors]

        bank_error = False
        if len(df) == 0:
            bank_error = True
            df = pd.concat([df,df_principal])

        #Valida métodos de pago
        pay_method        = PaymentMethods.objects.all()
        df_pm             = pd.DataFrame(list(pay_method.values("name" ,"id")))
        df_pm             = pd.DataFrame({"name":[] , "id":[]}) if df_pm.empty else  df_pm
        df_pm             = df_pm.rename( columns = {"id":"payment_method_id"})
        df                = df.merge( df_pm, how="left" , left_on = "medio_pago" , right_on = "name" )
        filter_errors     = df["payment_method_id"].isnull()
        errors            = df[filter_errors][["cedula","obligacion"]]
        errors["error"]   = "Método de pago no válido"
        error_rep       = pd.concat([error_rep,errors])
        df                = df[~filter_errors]

        metodo_pago_error = False
        if len(df) == 0:
            metodo_pago_error = True
            df = pd.concat([df,df_principal])

        #Valida que no se reporten pagos superiores a la fecha actual
        older_today = df['fecha_aplicacion'] > current_date
        errors = pd.concat([errors,
                df[older_today][["cedula","obligacion"]]
                ], ignore_index=True)
        errors.loc[errors["error"].isnull(),"error"] = "Fecha de pago mayor a la actual"
        error_rep       = pd.concat([error_rep,errors])
        df = df[~older_today]


        if len(error_rep) >= 1:

            # Almacena errores
            conn = pymysql.connect(
                user=env('DB_LANDING_PAYS_USER'),
                password=env('DB_LANDING_PAYS_PASSWORD'),
                host=env('DB_LANDING_PAYS_HOST'),
                database=env('DB_LANDING_PAYS_NAME')
            )

            document        = dict_data['cedula']
            trazabilityCode = dict_data['trazabilityCode']
            cartera         = dict_data['cartera']
            error_rep       = error_rep.drop_duplicates(subset='error', keep='first')
            errors_list     = error_rep['error'].tolist()
            errors_json     = json.dumps(errors_list, ensure_ascii=False)
            obligation      = dict_data['obligacion']
            created_at      = timezone.now().strftime('%Y-%m-%d %H:%M:%S')
            updated_at      = timezone.now().strftime('%Y-%m-%d %H:%M:%S')

            cursor = conn.cursor()
            new_error = (document, cartera, trazabilityCode, errors_json, obligation, created_at, updated_at)
            cursor.execute("INSERT INTO log_error_pays (document, cartera, trazabilityCode, errors, obligation, created_at, updated_at) VALUES (%s, %s, %s, %s, %s, %s, %s)", new_error)
            conn.commit()
            cursor.close()
            conn.close()

        if obli_err:
            df = df.iloc[0:0]
        if bank_error:
            df = df.iloc[0:0]
        if metodo_pago_error:
            df = df.iloc[0:0]

        return df


    def log_payment_request(self, dict_data):
        """Registra la solicitud de pago en la tabla payment_requests_log
        Args:
            dict_data (dict): Diccionario con los datos del request
        Returns:
            int: ID del registro insertado
        """
        try:
            conn = pymysql.connect(
                user=env('DB_LANDING_PAYS_USER'),
                password=env('DB_LANDING_PAYS_PASSWORD'),
                host=env('DB_LANDING_PAYS_HOST'),
                database=env('DB_LANDING_PAYS_NAME')
            )

            cursor = conn.cursor()
            
            # Preparar datos
            cedula = dict_data.get('cedula')
            obligacion = dict_data.get('obligacion')
            valor = dict_data.get('valor')
            fecha_aplicacion = dict_data.get('fecha_aplicacion')
            banco = dict_data.get('banco')
            medio_pago = dict_data.get('medio_pago')
            cost_center_value = dict_data.get('cost_center_value')
            cost_center_name = dict_data.get('cost_center_name')
            payment_reference = dict_data.get('payment_reference')
            origin = dict_data.get('origin', 'Pasarela de pagos')
            cartera = dict_data.get('cartera')
            trazabilityCode = dict_data.get('trazabilityCode')

            query = """
                INSERT INTO payment_requests_log 
                (cedula, obligacion, valor, fecha_aplicacion, banco, medio_pago, 
                cost_center_value, cost_center_name, payment_reference, origin, 
                cartera, trazabilityCode) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            values = (
                cedula, obligacion, valor, fecha_aplicacion, banco, medio_pago,
                cost_center_value, cost_center_name, payment_reference, origin,
                cartera, trazabilityCode
            )
            
            cursor.execute(query, values)
            conn.commit()
            
            # Obtener el ID insertado
            idid = cursor.lastrowid
            
            cursor.close()
            conn.close()
            
            return idid
            
        except Exception as e:
            print(f"🔻 Error al registrar payment_requests_log: {str(e)}")
            return False, str(e)

    def check_payment_in_process(self, trazabilityCode):
        """Verifica si ya existe un pago en proceso o procesado con el mismo trazabilityCode
        Args:
            trazabilityCode (str): Código de trazabilidad del pago
        Returns:
            tuple: (bool, str, int|None) - (True si existe, mensaje de estado, id del registro) o (False, None, None) si no existe
        """
        try:
            conn = pymysql.connect(
                user=env('DB_LANDING_PAYS_USER'),
                password=env('DB_LANDING_PAYS_PASSWORD'),
                host=env('DB_LANDING_PAYS_HOST'),
                database=env('DB_LANDING_PAYS_NAME')
            )

            cursor = conn.cursor()
            
            query = """
                SELECT id, pay_state_etl FROM payment_requests_log 
                WHERE trazabilityCode = %s AND pay_state_etl IN ('en_proceso', 'procesado')
                ORDER BY id DESC
                LIMIT 1
            """
            
            cursor.execute(query, (trazabilityCode,))
            result = cursor.fetchone()
            
            cursor.close()
            conn.close()
            
            if result:
                record_id = result[0]
                state = result[1]
                if state == 'en_proceso':
                    return True, "Pago ya esta en proceso ETL", state, record_id
                elif state == 'procesado':
                    return True, "Pago ya fue procesado anteriormente", state, record_id
            
            return False, None, None, None
            
        except Exception as e:
            print(f"🔻 Error al verificar payment_requests_log: {str(e)}")
            return False, None, None, None

    def update_payment_state(self, record_id, state):
        """Actualiza el estado del pago en payment_requests_log
        Args:
            record_id (int): ID del registro a actualizar.
            state (str): Nuevo estado ('no_procesado', 'en_proceso', 'procesado')
        Returns:
            bool: True si se actualizó correctamente, False si hubo error
        """
        try:
            conn = pymysql.connect(
                user=env('DB_LANDING_PAYS_USER'),
                password=env('DB_LANDING_PAYS_PASSWORD'),
                host=env('DB_LANDING_PAYS_HOST'),
                database=env('DB_LANDING_PAYS_NAME')
            )

            cursor = conn.cursor()
            
            query = """
                UPDATE payment_requests_log 
                SET pay_state_etl = %s
                WHERE id = %s
            """
            cursor.execute(query, (state, record_id))
            
            conn.commit()
            
            cursor.close()
            conn.close()
            
            return True
            
        except Exception as e:
            print(f"🔻 Error al actualizar payment_requests_log: {str(e)}")
            return False


