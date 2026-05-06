from miosv2_etl.Load import Load
from django.utils import timezone
import numpy as np
import pandas as pd
import sys
import os
from cartera_entreamigos.models import Clients, Management
from django.core.files.storage import FileSystemStorage
from datetime import date, timedelta
import calendar

# import environ

# env = environ.Env()
# environ.Env.read_env()

class LoadSMS(Load):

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
    user_id = self.request.POST.get("user_id")
    self.upload.user_id = user_id

    ### ~ Leer EXCEL
    df = pd.read_excel(self.upload.file, dtype=str)
    df.columns = df.columns.str.strip()

    ### ~ Validar Columnas Obligatorias
    req_columns = ['SMS', 'Celular', 'Identificacion']
    diff_req = set(req_columns) - set(df.columns.to_list())
    if len(diff_req) > 0:
        raise Exception( 'Error: Columnas Obligatorias - {}'.format(','.join(list(diff_req))))

    ### ~ ERRORS
    df_isna_cedula = df[df['Identificacion'].isna()].copy()
    df_isna_cedula['error'] = 'CAMPO cedula OBLIGATORIO'

    # Quitar filas que tengan algun valor vacio de las siguientes columnas
    columnas_a_validar = ['Identificacion']
    df = df.dropna(subset=columnas_a_validar)
    if len(df) == 0:
      return

    df = df.rename(columns={'Identificacion': 'identification'})
    df = df.rename(columns={'Celular': 'telefono'})
    df = df.rename(columns={'SMS': 'observations'})

    # Asignar Cliente
    clients_list = Clients.objects.filter(identification__in = df['identification'].unique().tolist()).order_by('identification')
    clients_df = pd.DataFrame(list(clients_list.values('id', "identification"))) if len(list(clients_list.values())) > 0 \
                                else pd.DataFrame(columns=['id', "identification"])
    df = df.merge(clients_df, how="left", left_on="identification", right_on="identification")
    df.rename(columns={"id": "client_id"}, inplace=True)

    # Quitar clientes duplicados y clientes que no existen
    df = df.drop_duplicates(subset=['client_id'])
    df_isna_CLIENT = df[df['client_id'].isna()].copy()
    df_isna_CLIENT['error'] = 'CLIENTE NO ENCONTRADO EN DB'
    df = df.dropna(subset=['client_id'])
    if len(df) == 0:
      self.upload.observations = 'Observacion: No se encontraron CLIENTES correspondientes'
      return


    df_Managements = df.copy()
    df_Managements['rrhh_id'] = user_id
    df_Managements['user'] = self.upload.user

    df_Managements['management_date'] = timezone.now()
    df_Managements['created_at'] = timezone.now()
    df_Managements['updated_at'] = timezone.now()
    df_Managements['duration'] = '00:00:00'
    df_Managements['status'] = 'creada'
    df_Managements['gestion'] = 33
    df_Managements['contacto'] = 4
    df_Managements['tipificacion'] = 33
    df_Managements['subtipificacion'] = None

    df_errors = pd.concat([
      df_isna_cedula,
      df_isna_CLIENT
    ])
    df_errors['----'] = '---'
    self.save_error_log(df_errors[['----', 'identification', 'telefono', 'error']])

    df_Managements['other_information'] = df_Managements[["gestion", "contacto", "telefono", "tipificacion", "subtipificacion"]] \
    .apply(lambda x: x.to_dict(), axis=1)

    # Limitar texto de observations a 1024 caracteres
    df_Managements['observations'] = df_Managements['observations'].str.slice(0, 1024)

    df_Managements_ins = df_Managements[['client_id', 'rrhh_id', 'user', 'management_date', 'created_at', 'updated_at', 'other_information', 'observations',
      'status', 'duration']]

    self.bulk_create(df_Managements_ins, Management, df_Managements_ins.columns)