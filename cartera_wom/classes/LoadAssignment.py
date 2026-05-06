from pyspark.sql import SQLContext, SparkSession, Window
from pyspark.sql import functions as f
from pyspark.sql import types as t
from pyspark.sql.functions import length, when, col, trim, from_unixtime, unix_timestamp, to_date, substring, expr, count, concat, lit, row_number, locate, collect_list, create_map, from_json, struct, current_timestamp, date_format, to_timestamp,regexp_replace,encode
from pyspark.sql.types import StructType, StructField, IntegerType, StringType, TimestampType, BooleanType, DecimalType, DoubleType, MapType, DateType
from pyspark.sql import DataFrame
from pyspark.sql import SQLContext, SparkSession
import urllib.parse


from miosv2_etl.Load import Load
from cartera_wom.models import Clients, Dues, DueTerms,Strategies,Phones,Addresses, Emails,Assignments,Dues,HistoricalChurns
import os
import sys
import pandas as pd
from django.utils import timezone

import environ

env = environ.Env()
environ.Env.read_env()

class LoadAssignment(Load):
    def load(self):
        try:
            self.process()
            self.upload.state = "finalizado"
            self.upload.updated_at = timezone.now()
            self.upload.save()
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            self.upload.observations = "{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) )[0:240]
            print("{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) ))
            self.upload.visibility_error = True
            self.upload.state = "finalizado"
            self.upload.save()



    def process(self):
        self.upload.fecha_vigencia=self.request.POST.get("fecha_vigencia")
        self.upload.save()
        asignacion    = pd.read_csv(self.upload.file , delimiter=";" , dtype ={"Documento" : "str" , "Cuenta/Referencia para Pago" : "str" })

        #Limpieza de datos
        asignacion['fecha_vencimiento_final']     = pd.to_datetime(asignacion['Fecha Vencimiento Factura'], format='%d-%m-%y')
        asignacion['fecha_asignacion']            = pd.to_datetime(asignacion['Fecha Asignacion'], format='%d-%m-%y')
        asignacion['Nombre']                      = asignacion['Nombre'].str.replace('\n', ' ').str.replace('\t', ' ')
        asignacion['Nombre']                      = asignacion['Nombre'].str.strip()
        asignacion['Documento']                   = asignacion['Documento'].astype(str).str.strip()
        asignacion['Telefono']                    = asignacion['Telefono'].astype(str).str.strip()
        asignacion['Movil/Referencia para pago']  = asignacion['Movil/Referencia para pago'].astype(str).str.strip()
        asignacion['Cuenta/Referencia para Pago'] = asignacion['Cuenta/Referencia para Pago'].astype(str).str.strip()
        asignacion['Direccion']                   = asignacion['Direccion'].str.strip()
        asignacion['Email']                       = asignacion['Email'].str.strip()
        asignacion['Saldo']                       = pd.to_numeric(asignacion['Saldo'] ,errors='coerce' )

        asignacion_columns = list(asignacion.columns)

        #Cargue de tablas
        #Dues
        dues_list          = Dues.objects.filter(obligacion__in = asignacion["Cuenta/Referencia para Pago"].tolist())
        dues               = pd.DataFrame(list(dues_list.values())) if len(list(dues_list.values())) > 0 \
                                    else pd.DataFrame(columns=["obligacion","client_id" , "assignment_date" ])
        dues["obligacion"] = dues["obligacion"].astype(str)

        #Clients
        clients_list              = Clients.objects.all()
        clients                   = pd.DataFrame(list(clients_list.values("identification","id"))) if len(list(clients_list.values("identification","id"))) > 0 \
                                    else pd.DataFrame(columns=["identification","id"])
        clients["identification"] = clients["identification"].astype(str)


        #phones
        phones_list     = Phones.objects.all()
        phones          = pd.DataFrame(list(phones_list.values("client_id","phone","city_id","id")))  \
                            if len(list(phones_list.values("id"))) > 0 \
                            else pd.DataFrame(columns=["client_id","phone","city_id" , "id"])
        phones["phone"] = phones["phone"].astype(str)
        phones          = phones.drop_duplicates(subset=["phone","client_id"]).rename(columns={"id":"phone_id"})

        #address
        address_list = Addresses.objects.all()
        address      = pd.DataFrame(list(address_list.values("client_id","address","city"))) if len(list(address_list.values("id"))) > 0 \
                        else pd.DataFrame(columns=["client_id","address","city"])
        address      = address.drop_duplicates(subset=["address","client_id"])

        #emaisl
        email_list = Emails.objects.all()
        emails     = pd.DataFrame(list(email_list.values("client_id","email"))) if len(list(email_list.values("id"))) > 0 \
                        else pd.DataFrame(columns=["client_id","email"])
        emails     = emails.drop_duplicates(subset=["email","client_id"])

        # Verifica documentos nulos y los marca como error
        document_null_condition = (asignacion["Documento"].isnull()) | (asignacion["Documento"] == "")  | (asignacion["Documento"] == "nan")
        errors = asignacion[document_null_condition]
        if not errors.empty:
            errors          = errors[["fecha_asignacion","Cuenta/Referencia para Pago"]].rename(columns={"Cuenta/Referencia para Pago": "Obligacion"})
            errors          = errors.assign(Observacion='Documento vacio o nulo')
            cols_error_temp = errors.columns.tolist()
            cols_error_temp = cols_error_temp[-1:] + cols_error_temp[:-1]
            errors          = errors[cols_error_temp]
        else:
            errors = pd.DataFrame(columns=["Observacion","fecha_asignacion","obligacion"])


        saldo_valid  = asignacion[asignacion["Saldo"].isnull()]
        if len(saldo_valid) > 0:
            error_saldo                = saldo_valid [["fecha_asignacion","Cuenta/Referencia para Pago"]]. \
                rename(columns={"Cuenta/Referencia para Pago": "Obligacion"})
            error_saldo["Observacion"] = "Campo saldo no válido"
            error_saldo                = error_saldo[["Observacion","fecha_asignacion","Obligacion"]]
            errors                     = pd.concat([errors, error_saldo], axis=0)
            asignacion                 = asignacion[asignacion["Saldo"].notnull()]

        #creación de llave principal
        asignacion = asignacion[~document_null_condition]
        asignacion["llave_cruce_1"] = asignacion["Cuenta/Referencia para Pago"].astype(str) + "-" + asignacion["fecha_asignacion"].astype(str)

        #creación de id unico para la base cargada
        asignacion               = asignacion.sort_values("Documento")
        asignacion['row_number'] = asignacion.reset_index().index + 1

        strategis = pd.DataFrame({
            'fecha_vigencia'   : [ self.upload.fecha_vigencia ],
            'name'             : [ self.upload.observations ],
            'user_id'          : [20047],
            'campaign_id'      : [1],
            'strategy_type_id' : [40],
            'rol'              : [None],
            'created_at'       : [timezone.now()],
            'updated_at'       : [timezone.now()]
            }
        )

        strategy = Strategies.objects.create(
            fecha_vigencia   =  self.upload.fecha_vigencia ,
            name             =  self.upload.observations ,
            user_id          = 20047,
            campaign_id      = 1,
            strategy_type_id = 40,
            rol              = None,
            created_at       = timezone.now(),
            updated_at       = timezone.now()
            )

        dues["llave_cruce_1"] = dues["obligacion"].astype(str) + "-" + dues["assignment_date"].astype(str)
        log1 = asignacion.merge( dues, on="llave_cruce_1" , how="left" )

        if not log1[log1["obligacion"].notnull()].empty:
            error_tmp                = log1[log1["obligacion"].notnull()][["assignment_date","obligacion"]] \
                                        .rename(columns = {'assignment_date':'fecha_asignacion' , 'obligacion':'Obligacion' })
            error_tmp["Observacion"] = "obligación con fecha de asignación ya creada"
            error_tmp                = error_tmp[["Observacion","fecha_asignacion","Obligacion"]]
            errors                   = pd.concat([errors, error_tmp], axis=0)

        #Mantiene unicamente las obligaciones que son para crear, el resto las elimina
        asignacion = log1[log1["obligacion"].isnull()][list(asignacion_columns)]
        asignacion = asignacion.merge(dues[["obligacion","client_id"]], left_on="Cuenta/Referencia para Pago"  , right_on="obligacion" , how="left") \
                                .merge( clients[["id","identification"]] , left_on="client_id" ,right_on="id" , how="left" )

        #Mantiene las obligaciones cuyo cliente en la asignación corresponda al de la base de datos, el resto los elmina
        dues_not_match = (asignacion["identification"].notnull() ) & (asignacion["identification"] != asignacion["Documento"] )
        if len(asignacion[dues_not_match]) > 0:
            error_tmp                = asignacion[dues_not_match][["fecha_asignacion","obligacion"]].rename( columns ={"obligacion":"Obligacion"})
            error_tmp["Observacion"] = "obligación ya creada con cliente diferente"
            error_tmp                = error_tmp[["Observacion","fecha_asignacion","Obligacion"]]
            errors                   = pd.concat([errors, error_tmp], axis=0)

        asignacion = asignacion[~dues_not_match].drop_duplicates( subset=["Cuenta/Referencia para Pago"],keep="last" )
        self.save_error_log(errors)

        if len(asignacion) < 1:
            print("Asignación vacía")
            return

        #Clientes
        clients                   = asignacion[['Nombre', 'Documento', 'Ciudad']].merge(clients , left_on="Documento", right_on="identification" ,how="left" )
        clients                   = clients[clients["identification"].isnull()]
        clients["created_at"]     = timezone.now()
        clients["updated_at"]     = timezone.now()
        clients["identification"] = clients["Documento"]
        clients = clients.drop('Documento', axis=1)#drop duplicates
        clients = clients.rename( columns = {
                    "Nombre":"completed_name",
                    "Ciudad":"city",
                })
        clients.drop_duplicates(subset="identification" , keep="last" , inplace=True)


        clients = clients.drop('id', axis=1)
        self.bulk_create( clients , Clients , list(clients.columns) )

        #Verifica si el documento del cliente en la asignación corresponde al de la db, si no lo marca como error
        asignacion = asignacion[asignacion_columns]
        clients = pd.DataFrame(
            Clients.objects.filter(
                identification__in =  asignacion["Documento"].tolist() ).values("id","identification"))

        asignacion = asignacion.merge( clients, left_on="Documento" , right_on="identification" ). \
            rename(columns = {"id":"client_id"})
        asignacion_columns.append("client_id")



        #Address
        asignacion = asignacion[asignacion_columns]
        asignacion = asignacion.merge(
                        address ,
                        left_on  = ["client_id","Direccion"] ,
                        right_on = ["client_id","address"] ,
                        how      = "left")

        address_ins = asignacion[asignacion["address"].isnull()][["client_id","Direccion","Ciudad"]] \
                        .rename(columns = {"Direccion":"address" , "Ciudad":"city"})
        address_ins["created_at"] = timezone.now()
        address_ins["updated_at"] = timezone.now()
        address_ins.drop_duplicates(subset=["client_id","address"] , inplace=True)
        self.bulk_create( address_ins , Addresses , list(address_ins.columns) )

        #Emails
        asignacion = asignacion[asignacion_columns]
        asignacion = asignacion.merge(
                        emails ,
                        left_on  = ["client_id","Email"] ,
                        right_on = ["client_id","email"] ,
                        how      = "left")

        email_ins = asignacion[asignacion["email"].isnull()][["client_id","Email"]] \
                        .rename(columns = {"Email":"email"})
        email_ins["created_at"] = timezone.now()
        email_ins["updated_at"] = timezone.now()
        email_ins.drop_duplicates(subset=["client_id","email"] , inplace=True)
        self.bulk_create( email_ins , Emails , list(email_ins.columns) )

        #Assigments
        assigments                = asignacion[["Cuenta/Referencia para Pago","client_id"]].rename( columns={"Cuenta/Referencia para Pago":"obligation"} )
        assigments["strategy_id"] = strategy.id
        assigments["state_id"]    = 147
        assigments["created_at"]   = timezone.now()
        assigments["updated_at"]   = timezone.now()
        self.bulk_create( assigments , Assignments , list(assigments.columns) )


        #Dues
        dues = asignacion[asignacion["Saldo"].notnull()]
        dues = asignacion[[
                "Cuenta/Referencia para Pago",
                "client_id",
                "Saldo",
                "Codigo",
                "SIN VENCER",
                "NO APLICADOS",
                "MAX DIAS VENCIDOS",
                "fecha_vencimiento_final",
                "fecha_asignacion",
                "fecha_vencimiento_final",
                "Churn",
                "Franja",
            ]].rename(columns = {
                        "Saldo"                      : "saldo_inicial" , "Codigo":"codigo" ,
                        "Cuenta/Referencia para Pago": "obligacion",
                        "SIN VENCER"                 : "sin_vencer",
                        "NO APLICADOS"               : "no_aplicados",
                        "MAX DIAS VENCIDOS"          : "dias_vencidos",
                        "fecha_vencimiento_final"    : "fecha_vencimiento",
                        "fecha_asignacion"           : "assignment_date",
                        "fecha_vencimiento_final"    : "fecha_vencimiento",
                        "Churn"                      : "churn",
                        "Franja"                     : "stripe",
                          })
        dues["saldo"]            = dues["saldo_inicial"]
        dues["state"]            =  "activa"
        dues["created_at"]       = timezone.now()
        dues["updated_at"]       = timezone.now()
        dues["fecha_vigencia"]   = strategy.fecha_vigencia


        self.bulk_create( dues , Dues , list(dues.columns) )
        dues_list          = Dues.objects.filter(obligacion__in = asignacion["Cuenta/Referencia para Pago"].tolist())
        dues               = pd.DataFrame(list(dues_list.values("id","obligacion","assignment_date")))
        dues["obligacion"] = dues["obligacion"].astype(str)
        dues['assignment_date'] = pd.to_datetime(dues['assignment_date'])
        dues['assignment_date'] = dues['assignment_date'].dt.strftime('%d-%m-%y')

        dues               = dues.rename(columns = {"id":"due_id"})
        asignacion = asignacion.merge(
                        dues ,
                        left_on = ["Cuenta/Referencia para Pago","Fecha Asignacion"] ,
                        right_on = ["obligacion","assignment_date"]
                        )

        #Phones
        asignacion = asignacion.merge(
                        phones , left_on=["client_id","Telefono"] , right_on=["client_id","phone"] , how="left")
        phones_ins = asignacion[(asignacion["phone"].isnull()) & (asignacion["Telefono"] != "")] \
                        [["client_id","Telefono","due_id"]] \
                        .rename( columns = {"Telefono":"phone"} )

        phones_upd = asignacion[(asignacion["phone"].notnull()) & (asignacion["Telefono"] != "")] \
                        [["client_id","Telefono","due_id","phone_id"]] \
                        .rename( columns = {"Telefono":"phone"} )



        asignacion_columns.append("due_id")
        asignacion = asignacion[asignacion_columns] \
            .merge(phones , left_on=["client_id","Movil/Referencia para pago"] , right_on=["client_id","phone"] , how="left")


        cel_ins    = asignacion[(asignacion["phone"].isnull()) & (asignacion["Movil/Referencia para pago"] != "")] \
                        [["client_id","Movil/Referencia para pago","due_id"]] \
                        .rename( columns = {"Movil/Referencia para pago":"phone"} )

        cel_upd    = asignacion[(asignacion["phone"].notnull()) & (asignacion["Movil/Referencia para pago"] != "")] \
                        [["client_id","Movil/Referencia para pago","due_id","phone_id"]] \
                        .rename( columns = {"Movil/Referencia para pago":"phone"} )

        phones_ins = pd.concat([phones_ins,cel_ins],axis=0)
        phones_ins = phones_ins.drop_duplicates( subset=["phone","client_id"] )
        phones_ins["observations"] = "asignación cliente"
        phones_ins["created_at"] = timezone.now()
        phones_ins["updated_at"] = timezone.now()
        phones_ins.drop_duplicates(subset=["client_id","phone"] , inplace=True)
        self.bulk_create( phones_ins , Phones , list(phones_ins.columns) )

        #Actualiza id de deuda
        phones_upd = pd.concat([phones_upd,cel_upd],axis=0)
        filter_not_valid_phones = (phones_upd["phone"].isnull()) | (phones_upd["phone"] == "") | (phones_upd['phone'].str.len() < 4)
        phones_upd = phones_upd[~filter_not_valid_phones]
        phones_upd = phones_upd.drop_duplicates(subset=["phone_id"])
        phones_upd["phone_model"]= Phones.objects.filter(id__in = phones_upd["phone_id"].to_list())



        for idx,p in  phones_upd.iterrows() :
            p.phone_model.due_id =  p.due_id

        self.bulk_update( phones_upd , Phones ,["due_id"], "phone_model" )



        churns = asignacion[
            ["client_id","due_id","Documento","Cuenta/Referencia para Pago","Churn","fecha_asignacion"]].rename(
                columns={"Churn":"churn",
                "Documento":"identification",
                "Cuenta/Referencia para Pago":"obligation",
                "fecha_asignacion": "effective_date"
                }

            )
        churns["created_at"] = timezone.now()
        churns["updated_at"] = timezone.now()

        self.bulk_create( churns , HistoricalChurns , list(churns.columns) )

        dic = {
            "SIN VENCER"  : "SIN VENCER",
            "A30 DIAS"    : "30_dias",
            "A60 DIAS"    : "60_dias",
            "A90 DIAS"    : "90_dias",
            "A120 DIAS"   : "120_dias",
            "A150 DIAS"   : "150_dias",
            "A180 DIAS"   : "180_dias",
            "A210 DIAS"   : "210_dias",
            "A240 DIAS"   : "240_dias",
            "A270 DIAS"   :"270_dias",
            "A300 DIAS"   :"300_dias",
            "A330 DIAS"   :"330_dias",
            "A360 DIAS"   :"360_dias",
            "MAS 361 DIAS":"Mas 361_dias",
            }


        #Terms
        for index, (key, value) in enumerate(dic.items()):
            if key in asignacion:
                terms = asignacion[(asignacion[key] != 0) & (asignacion[key].notna()) ][[key,"due_id"]] \
                            .rename( columns = {key : "value"} )
                terms["term"]        = value
                terms["created_at"]  = timezone.now()
                terms["updated_at"]  = timezone.now()
                self.bulk_create( terms , DueTerms , list(terms.columns) )

        clients_temp = asignacion[['Documento', 'Nombre', 'Ciudad']]
        self.upload.reg_act = len(log1[log1["obligacion"].isnull()])
        self.update_clients(clients_temp)

    def update_clients(self , df):
        """Update client dataframe

        Args:
            df (_type_): Dataframe to modify
        """
        clients                     = Clients.objects.all().order_by('id')
        df_clients                  = pd.DataFrame(list(clients.order_by('id').values()))
        if len(df_clients) < 1:
            return
        df_clients["client_model"]  = list(clients)
        spark_df                    = df

        df_clients = df_clients \
                        .merge(spark_df , left_on = "identification", right_on = "Documento" ) \
                        .apply( lambda row: self.modif_client_df(row) ,axis=1 )

        self.bulk_update( df_clients , Clients ,["completed_name","city"], "client_model" )



    def modif_client_df(self , c):
        """Update the client object with dataframe info

        Args:
            c (_type_): client model

        Returns:
            _type_: Modified client model
        """
        c.client_model.completed_name = c.Nombre
        c.client_model.city = c.Ciudad
        return c
