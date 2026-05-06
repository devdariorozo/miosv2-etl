from pyspark.sql import SQLContext, SparkSession, Window
from pyspark.sql import functions as f
from pyspark.sql import types as t
from pyspark.sql.functions import length, when, col, trim, from_unixtime, unix_timestamp, to_date, substring, expr, count, concat, lit, row_number, locate, collect_list, create_map, from_json, struct, current_timestamp, date_format, to_timestamp,regexp_replace,encode
from pyspark.sql.types import StructType, StructField, IntegerType, StringType, TimestampType, BooleanType, DecimalType, DoubleType, MapType, DateType
from pyspark.sql import DataFrame
from pyspark.sql import SQLContext, SparkSession
import urllib.parse


from miosv2_etl.Load import Load
from cartera_wom.models import Clients, Dues,HistoricalChurns
import os
import sys
import pandas as pd
from django.utils import timezone

import environ

env = environ.Env()
environ.Env.read_env()

class LoadChurn(Load):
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
        df    = pd.read_csv(self.upload.file , delimiter=";")
        #Renombra columnas
        df = df.rename(columns = {
            "Documento Cliente" : "identification",
            "Obligación" : "obligation",
            "Churn" : "churn",
            "% Descuento" : "discount_percentage",
            "Vigencia" : "effective_date",
        })

        df['identification']  = df['identification'].astype(str).str.strip()
        df['obligation'] = df['obligation'].astype(str).str.strip()
        df['discount_percentage'] = pd.to_numeric(df['discount_percentage'], errors='coerce').fillna(0).astype(float)
        df['effective_date']     = pd.to_datetime(df['effective_date'], format='%d-%m-%y')
        df['error'] = None
        df['row'] = df.index + 1
        df["created_at"]     = timezone.now()
        df["updated_at"]     = timezone.now()


        dues_list = Dues.objects.filter(obligacion__in = df["obligation"].tolist(),deleted_at__isnull =True).order_by("-id")
        dues      = pd.DataFrame(list(dues_list.values("obligacion","client_id" , "assignment_date","id"))) if len(list(dues_list.values("obligacion","client_id" , "assignment_date","id"))) > 0 \
                                    else pd.DataFrame(columns=["obligacion","client_id" , "assignment_date","id" ])
        dues = dues.rename(columns={"id":"due_id" , "obligacion":"obligation"})
        dues['obligation'] = dues['obligation'].astype(str).str.strip()
        dues['due_model'] = dues_list



        client_list = Clients.objects.filter(identification__in = df["identification"].tolist())
        clients     = pd.DataFrame(list(client_list.values("id","identification"))) if len(list(client_list.values("id","identification"))) > 0 \
                                    else pd.DataFrame(columns=["id","identification"])
        clients['identification'] = clients['identification'].astype(str).str.strip()
        clients = clients.rename(columns = {"id":"client_id"})


        errors = pd.DataFrame(columns=["Fila", "Documento","Error" ])

        #Verifica obligaciones y clientes
        dues = dues.merge(clients, on="client_id")
        dues = dues.drop_duplicates(subset=["obligation"])

        df = df.merge(dues , how="left", right_on=["obligation","identification"] , left_on=["obligation","identification"])

        filter_empty_due = (df["due_id"].isna()) | (df["due_id"].isnull())
        if len( df[filter_empty_due] ) > 0:
            #Marca como error los clients y obligaciones que no coincidieron
            df.loc[filter_empty_due,"error"] = "Identificación u obligación no coinciden"
            errors = pd.concat([
                errors,
                df[filter_empty_due][["row","identification","error"]].rename(columns={
                    "row":"Fila",
                    "identification":"Documento",
                    "error":"Error"
                })]
            ,axis=0,ignore_index=True)
            df = df[df["error"].isnull()]

        #Vigencias existentes
        filtro_churn_vacio = (df["churn"] == "0") | (df["churn"].isnull()) | (df["churn"].isna()) | (df["churn"] == "")
        if len(df[filtro_churn_vacio]) > 0:
            df.loc[filtro_churn_vacio,"error"] = "Churn vacío"
            errors = pd.concat([
                errors,
                df[filtro_churn_vacio][["row","identification","error"]].rename(columns={
                    "row":"Fila",
                    "identification":"Documento",
                    "error":"Error"
                })]
            ,axis=0,ignore_index=True)
            df = df[df["error"].isnull()]

        #Actualiza obligaciones con porcentaje de descuento
        for idx,r in df.iterrows():
            r.due_model.discount_porcentage = r.discount_percentage
            r.due_model.save()

        df = df[["client_id","due_id","identification","obligation","churn","discount_percentage","effective_date","created_at","updated_at"]]
        self.bulk_create( df , HistoricalChurns , list(df.columns) )
        self.save_error_log(errors)
        return