from miosv2_etl.Load import Load
from django.utils import timezone
from datetime import datetime
import numpy as np
import pandas as pd
import sys
import os
from cartera_directv.models import Clients, Addresses, Emails, Phones, Dues, Agreements
from django.core.files.storage import FileSystemStorage
from datetime import date, timedelta
import calendar
import re

import environ

env = environ.Env()
environ.Env.read_env()

class LoadSiebel(Load):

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

    def assign_value_date(self, row):
        try:
            return pd.to_datetime(row['Fecha de finalizacion'], format='%d/%m/%Y')
        except (TypeError, ValueError):
            return pd.to_datetime(row['Fecha de finalizacion'], unit='D', origin='1899-12-30')

    def process(self):
        df = pd.read_excel( self.upload.file )

        # * Validar
        df_filtrado_errors = df[df['Numero de serie IRD'].isna()].copy()
        df_filtrado_errors["error"] = "Numero de serie IRD No encontrado"
        df_filtrado_errors = pd.concat([df_filtrado_errors, df[df['Fecha de finalizacion'].isna()]], ignore_index=True) if len(df[df['Fecha de finalizacion'].isna()]) > 0 else df_filtrado_errors
        df_filtrado_errors['error'] = df_filtrado_errors['error'].replace([None], ['Fecha de finalizacion No encontrado'])
        df_filtrado_errors = pd.concat([df_filtrado_errors, df[df['N de cliente'].isna()]], ignore_index=True) if len(df[df['N de cliente'].isna()]) > 0 else df_filtrado_errors
        df_filtrado_errors['error'] = df_filtrado_errors['error'].replace([None], ['N de cliente No encontrado'])

        df = df[df['Numero de serie IRD'].notna()]
        df = df[df['Fecha de finalizacion'].notna()]
        df = df[df['N de cliente'].notna()]
        
        # * Tomar Fecha Finalizacion
        df['Fecha de finalizacion'] = df.apply(self.assign_value_date, axis=1)
        df.replace({pd.NaT: None}, inplace=True)

        # * Buscar dues en DB que estan en el CSV
        list_NCliente = df["N de cliente"].tolist()
        list_SERIE = df["Numero de serie IRD"].tolist()

        due_to_update = pd.DataFrame(Dues.objects.filter(serial_number__in=list_SERIE).values('id', 'client_id', 'serial_number'))
        merged_df = pd.merge(due_to_update, df, left_on='serial_number', right_on='Numero de serie IRD', how='inner')
        list_Client_ID = due_to_update["client_id"].tolist()
        clients_of_dues = pd.DataFrame(Clients.objects.filter(id__in=list_Client_ID).values('id', 'client_number'))
        clients_of_dues = clients_of_dues.rename(columns={'id': 'idCliente'})

        merged_df = pd.merge(merged_df, clients_of_dues, left_on='client_id', right_on='idCliente', how='inner')

        merged_df['coincide'] = merged_df.apply(self.coincide_client_number, axis=1)
        merged_df = merged_df[merged_df['coincide'] == 'yes']
        duesInCSVDB = Dues.objects.filter(id__in=merged_df['id'].to_list())

        # * Asignar Model para actualizar
        merged_df["dues_model"] = duesInCSVDB

        arrDuesModelID = []
        # * Actualizar campos
        for index, due in merged_df.iterrows():
            due.dues_model.status_wo = "entregado"
            due.dues_model.end_date = due['Fecha de finalizacion']
            # Tomar IDs de Dues que se actualizaran para actualizar en Agreements
            arrDuesModelID.append(due.dues_model.id)

        Agreements.objects.filter(due_id__in=arrDuesModelID).update(estado='entregado')

        self.bulk_update(
            merged_df,
            Dues,
            ["status_wo", "end_date"],
            "dues_model"
        )

        self.upload.reg_act = len(merged_df)

        errors = df_filtrado_errors[["Numero de serie IRD","error"]]
        # print(errors)
        self.save_error_log(errors)

        pass

    def coincide_client_number(self, row):
        if int(row['N de cliente']) == int(row['client_number']):
            return 'yes'
        else:
            return 'no'