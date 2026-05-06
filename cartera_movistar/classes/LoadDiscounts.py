from miosv2_etl.Load import Load
from django.utils import timezone
from cartera_movistar.models import Dues, Discounts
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

class LoadDiscounts(Load):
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
        df = pd.read_excel(self.upload.file)

        # Validar
        df_filtrado_errors = df[df['FECHA DE VENCIMIENTO'].isna()].copy()
        df_filtrado_errors["error"] = "FECHA DE VENCIMIENTO No encontrado"
        df_filtrado_errors = pd.concat([df_filtrado_errors, df[df['FRACCIONAMIENTO'].isna()]], ignore_index=True) if len(df[df['FRACCIONAMIENTO'].isna()]) > 0 else df_filtrado_errors
        df_filtrado_errors['error'] = df_filtrado_errors['error'].replace([None], ['FRACCIONAMIENTO No encontrado'])
        df_filtrado_errors = pd.concat([df_filtrado_errors, df[df['DESCUENTO'].isna()]], ignore_index=True) if len(df[df['DESCUENTO'].isna()]) > 0 else df_filtrado_errors
        df_filtrado_errors['error'] = df_filtrado_errors['error'].replace([None], ['DESCUENTO No encontrado'])
        df_filtrado_errors = pd.concat([df_filtrado_errors, df[df['% DE BENEFICIO'].isna()]], ignore_index=True) if len(df[df['% DE BENEFICIO'].isna()]) > 0 else df_filtrado_errors
        df_filtrado_errors['error'] = df_filtrado_errors['error'].replace([None], ['% DE BENEFICIO No encontrado'])

        df = df[df['NRO_CUENTA'].notna()]
        df = df[df['FRACCIONAMIENTO'].notna()]
        df = df[df['DESCUENTO'].notna()]
        df = df[df['% DE BENEFICIO'].notna()]
        df = df[df['FECHA DE VENCIMIENTO'].notna()]

        # * Update
        discounts_to_update = Discounts.objects.filter(due__account_code__in=df['NRO_CUENTA'].to_list())
        discounts_to_update.update(deleted_at = timezone.now())

        # * Insert
        # ~ Asignar due_id de cada address - FOREIGN KEY
        dues_qry = pd.DataFrame(Dues.objects.all().values('id', 'account_code'))

        df['NRO_CUENTA'] = df['NRO_CUENTA'].astype(str)
        df['due_id'] = df['NRO_CUENTA'].map(dues_qry.set_index('account_code')['id'])
        df = df[df['due_id'].notna()]

        nuevas_columns_discounts = {
            '% DE BENEFICIO': 'discount',
            'FECHA DE VENCIMIENTO': 'due_date',
        }
        df = df.rename(columns=nuevas_columns_discounts)
        df['type_discount'] = df.apply(self.assign_value, axis=1)

        # Si DESCUENTO es NO el discount sera 0
        df['DESCUENTO'] = df['DESCUENTO'].str.upper()
        df['FRACCIONAMIENTO'] = df['FRACCIONAMIENTO'].str.upper()
        df.loc[(df['type_discount'] == 'Fraccionamiento') & (df['DESCUENTO'] == 'NO'), 'discount'] = 0

        # Si FRACCIONAMIENTO y DESCUENTO son NO, no se insertan
        filtro = (df['FRACCIONAMIENTO'] == 'NO') & (df['DESCUENTO'] == 'NO')
        df = df[~filtro]

        df = df.drop(columns = ['IDENTIFICACION', 'NRO_CUENTA', 'FRACCIONAMIENTO', 'DESCUENTO'])
        df['created_at'] = timezone.now()
        df['updated_at'] = timezone.now()
        df['due_date'] = df.apply(self.assign_value_date, axis=1)
        df.replace({pd.NaT: None}, inplace=True)

        n = 250000
        num_parts = math.ceil(len(df) / n)
        conn=settings.DATABASES["cartera_movistar"]
        for i in range(num_parts):
            start_idx = i * n
            end_idx = (i + 1) * n
            engine = "mysql://{}:{}@{}:{}/{}".format(
                conn["USER"],
                quote_plus(conn["PASSWORD"]),
                conn["HOST"],
                conn["PORT"],
                conn["NAME"],
            )
            df.iloc[start_idx:end_idx].to_sql("discounts",con=engine, if_exists='append', index=False)

        errors = df_filtrado_errors[["NRO_CUENTA","error"]]
        # print(errors)
        self.save_error_log(errors)


        # Asigna Modelo Dues para actualizar
        dues_list = Dues.objects.all().order_by('account_code')
        dues_df = pd.DataFrame(list(dues_list.values("id"))) if len(list(dues_list.values())) > 0 \
                                    else pd.DataFrame(columns=["id"])
        dues_df["dues_model"] = dues_list
        df_update_dues = df.copy()
        df_update_dues = df_update_dues.rename(columns = {'due_id': 'id'})
        df_update_dues = df_update_dues.merge(dues_df , how="left")

        df_update_dues['campaign'] = df_update_dues.apply(self.assign_value_campaign, axis=1)

        # * Actualizar campos
        columns_to_update = ['campaign']
        for idx,row in df_update_dues.iterrows():
            for column in columns_to_update:
                setattr(row.dues_model, column, row[column])
            row.dues_model.updated_at = timezone.now()

        self.bulk_update(
            df_update_dues,
            Dues,
            columns_to_update + ['updated_at'],
            "dues_model"
        )


    def assign_value(self, row):
        if row['FRACCIONAMIENTO'].upper() == 'SI' and row['DESCUENTO'].upper() == 'SI':
            return 'Fraccionamiento'
        elif row['FRACCIONAMIENTO'].upper() == 'SI' and row['DESCUENTO'].upper() == 'NO':
            return 'Fraccionamiento'
        elif row['FRACCIONAMIENTO'].upper() == 'NO':
            return 'Descuento'
        else:
            return None

    def assign_value_date(self, row):
        try:
            return pd.to_datetime(row['due_date'], format='%d/%m/%Y')
        except (TypeError, ValueError):
            return pd.to_datetime(row['due_date'], unit='D', origin='1899-12-30')

    def assign_value_campaign(self, row):
        return f"{row['type_discount']}_{row['discount']}%"