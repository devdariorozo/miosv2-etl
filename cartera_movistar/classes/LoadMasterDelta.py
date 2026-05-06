from miosv2_etl.Load import Load
from django.utils import timezone
from cartera_movistar.models import TempMasterDelta, Dues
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

class LoadMasterDelta(Load):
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
        df = pd.read_csv(self.upload.file, delimiter='|')

        n = 250000
        with connections["cartera_movistar"].cursor() as cursor:
            cursor.execute("TRUNCATE TABLE temp_master_delta")

        df.columns = ['cod_sistema', 'cod_cliente', 'cod_cuenta', 'cod_servicio', 'cod_estado']
        # registros_con_none = df[df['cod_estado'].isnull()]

        df = df[df['cod_sistema'].notna()]
        df = df[df['cod_cliente'].notna()]
        df = df[df['cod_cuenta'].notna()]
        df = df[df['cod_servicio'].notna()]
        df = df[df['cod_estado'].notna()]

        num_parts = math.ceil(len(df) / n)
        conn=settings.DATABASES["cartera_movistar"]
        for i in range(num_parts):
            print(f"{i}/{num_parts}")
            start_idx = i * n
            end_idx = (i + 1) * n
            engine = "mysql://{}:{}@{}:{}/{}".format(
                conn["USER"],
                quote_plus(conn["PASSWORD"]),
                conn["HOST"],
                conn["PORT"],
                conn["NAME"],
            )
            df.iloc[start_idx:end_idx].to_sql("temp_master_delta",con=engine, if_exists='append', index=False)


        #
        df = df[[ 'cod_cuenta', 'cod_estado' ]]
        duess_qry = Dues.objects.order_by("account_code")

        fields_updated = ["account_statements_id"]
        dues = pd.DataFrame(list(duess_qry.values("account_code"))) if duess_qry.count() > 0 \
                    else pd.DataFrame(columns = fields_updated)


        dues["model"] = duess_qry
        df["cod_cuenta"] = df["cod_cuenta"].astype(str)
        df = df.merge(dues, left_on = "cod_cuenta" , right_on = "account_code")

        for idx,cl in df.iterrows():
            cl.model.account_statements_id = cl["cod_estado"]

        self.bulk_update(df, Dues, fields_updated, "model")

        # errors = df_filtrado[["NroWO","error"]]
        # self.save_error_log(errors)
