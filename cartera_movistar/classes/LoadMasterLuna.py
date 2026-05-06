from miosv2_etl.Load import Load
from django.utils import timezone
from cartera_movistar.models import Clients
import pandas as pd
import sys
import os
from urllib.parse import quote_plus
from miosv2_etl import settings
import math
from django.db import connections


# import environ

# env = environ.Env()
# environ.Env.read_env()

class LoadMasterLuna(Load):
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
        try:
            df = pd.read_csv( self.upload.file , sep="|" , dtype=str , encoding='utf-8' , header=None, on_bad_lines="skip")
        except UnicodeDecodeError:
            try:
                df = pd.read_csv( self.upload.file , sep="|" , dtype=str , encoding='latin1' , header=None, on_bad_lines="skip")
            except UnicodeDecodeError:
                df = pd.read_csv( self.upload.file , sep="|" , dtype=str , encoding='ISO-8859-1' , header=None, on_bad_lines="skip")



        n = 250000
        with connections["cartera_movistar"].cursor() as cursor:
            cursor.execute("TRUNCATE TABLE temp_master_deuda")

        df.columns = ['cod_luna','cod_tipo_identificacion','nro_identificacion','nombre','apellido_paterno','apellido_materno','cod_score_convergente','fecha_registro',
                        'cod_convergencia','cod_agencia_call','cod_agencia_avanzada','cod_rango_deuda','fecha_cambio_gestion','cod_segmento','cod_zonal','cod_estrategia',
                        "add1","add2"]

        for c in df.columns:
            df[c] = df[c].str[:190]


        #Remove duplicated
        df = df.drop_duplicates(subset=["nro_identificacion","cod_luna"] , keep="last")

        num_parts = math.ceil(len(df) / n)
        conn=settings.DATABASES["cartera_movistar"]
        for i in range(num_parts):
            start_idx = i * n
            end_idx = (i + 1) * n
            engine = "mysql://{}:{}@{}:{}/{}?charset=utf8".format(
                conn["USER"],
                quote_plus(conn["PASSWORD"]),
                conn["HOST"],
                conn["PORT"],
                conn["NAME"],
            )
            df.iloc[start_idx:end_idx].to_sql("temp_master_deuda",con=engine, if_exists='append', index=False)


        #Match client information
        df = df[[ 'nro_identificacion', 'nombre','apellido_paterno', 'apellido_materno', 'cod_score_convergente',"cod_convergencia"]]
        clients_qry = Clients.objects.order_by("identification")

        fields_updated = ["name","surname","second_surname","completed_name","identification","cod_convergence"]
        clients = pd.DataFrame(list(clients_qry.values("name","surname","second_surname","completed_name","identification","cod_convergence")))
        clients = clients if len(clients) > 0 else pd.DataFrame(columns = fields_updated)
        clients["model"] =  clients_qry if len(clients) > 0  else  []

        df = df.merge(clients, left_on = "nro_identificacion" , right_on = "identification")

        # filter null or empty names or second names
        for idx,cl in df.iterrows():
            cl.model.name = cl["nombre"]
            cl.model.surname = cl["apellido_paterno"]
            cl.model.second_surname = cl["apellido_materno"]
            completed_name = "{} {} {}".format(cl["nombre"] , cl["apellido_paterno"] ,cl["apellido_materno"])
            cl.model.completed_name = completed_name[:190]
            cl.model.cod_convergence = cl["cod_convergencia"]

        self.bulk_update(df,Clients,fields_updated,"model")









