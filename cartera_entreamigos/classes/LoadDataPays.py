from miosv2_etl.Load import Load
from django.utils import timezone
import numpy as np
import pandas as pd
import sys
import os
from cartera_entreamigos.models import Clients, Pays
from django.core.files.storage import FileSystemStorage
from datetime import date, timedelta
from django.db import transaction
import calendar

# import environ

# env = environ.Env()
# environ.Env.read_env()

class LoadDataPays(Load):

  def load(self):
    try:
      with transaction.atomic(using="cartera_entreamigos"):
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
    req_columns = ["Identificación", "Account\nName",	"Fecha \nRecaudo", "Amount", "Channel", "Saldo\nCapital", "%\nGAC", "Valor\nGAC", "Franja"]
    diff_req = set(req_columns) - set(df.columns.to_list())
    if len(diff_req) > 0:
        raise Exception( 'Error: Columnas Obligatorias - {}'.format(','.join(list(diff_req))))

    # Rename Columns
    df = df.rename(columns={
      'Identificación': 'identification',
      'Account\nName': 'account_name',
      'Fecha \nRecaudo': 'payment_date',
      'Amount': 'payment_amount',
      'Channel': 'channel',
      'Saldo\nCapital': 'capital_balance',
      'Franja': 'franja',
      '%\nGAC': 'percentage_gac',
      'Valor\nGAC': 'value_gac',
    })

    ### ~ ERRORS
    # Columnas obligatorias con sus mensajes de error
    columnas_obligatorias = {
      'identification': 'CAMPO Identificación OBLIGATORIO',
      'account_name': 'CAMPO Account Name OBLIGATORIO',
      'payment_date': 'CAMPO Fecha Recaudo OBLIGATORIO',
      'payment_amount': 'CAMPO Amount OBLIGATORIO',
      'channel': 'CAMPO Channel OBLIGATORIO',
      'capital_balance': 'CAMPO Saldo Capital OBLIGATORIO',
      'franja': 'CAMPO Franja OBLIGATORIO',
      'percentage_gac': 'CAMPO % GAC OBLIGATORIO',
      'value_gac': 'CAMPO Valor GAC OBLIGATORIO',
    }
    # Crear DataFrame de errores para filas con valores vacíos en las columnas obligatorias
    df_errors1 = pd.concat([
      df[df[col].isna()].assign(error=error_msg)
      for col, error_msg in columnas_obligatorias.items()
    ])
    # Quitar filas con valores vacíos en las columnas obligatorias del DataFrame principal
    df = df.dropna(subset=columnas_obligatorias.keys())

    # Validar si hay algun error en las columnas obligatorias
    if not df_errors1.empty:
      print('Errores en columnas obligatorias')
      self.upload.observations = 'Se Encontraron Valores Vacios en Columnas Obligatorias'
      self.upload.visibility_error = True
      self.upload.state = "finalizado"
      self.upload.save()
      return

    # Validar si el DataFrame quedó vacío
    if df.empty:
      print('No hay datos para procesar')
      self.upload.observations = 'No hay datos para procesar'
      self.upload.visibility_error = True
      self.upload.state = "finalizado"
      self.upload.save()
      return


    # Colocar decimales a las columnas numericas con 2 decimales
    columns = ['payment_amount', 'capital_balance', 'value_gac']
    df[columns] = df[columns].apply(pd.to_numeric, errors='coerce')
    df[columns] = df[columns].apply(lambda x: round(x, 2))

    # Format % GAC
    df['percentage_gac'] = df['percentage_gac'].astype(float)
    df['percentage_gac'] = df['percentage_gac'] * 100

    # Format Date
    df['payment_date'] = pd.to_datetime(df['payment_date'], errors='coerce')

    # Validar si hay fechas vacias
    df_errors2 = df[df['payment_date'].isna()].copy()
    # si hay una sola fecha vacia retorna error
    if not df_errors2.empty:
      print('Errores en fechas')
      self.upload.observations = 'Se Encontraron Fechas Con Formato Incorrecto'
      self.upload.visibility_error = True
      self.upload.state = "finalizado"
      self.upload.save()
      return


    # Asignar Cliente
    clients_list = Clients.objects.filter(identification__in = df['identification'].unique().tolist()).order_by('identification')
    clients_df = pd.DataFrame(list(clients_list.values('id', "identification"))) if len(list(clients_list.values())) > 0 \
                                else pd.DataFrame(columns=['id', "identification"])
    df = df.merge(clients_df, how="left", left_on="identification", right_on="identification")
    df.rename(columns={"id": "client_id"}, inplace=True)

    # Quitar clientes duplicados y clientes que no existen
    df_isna_CLIENT = df[df['client_id'].isna()].copy()
    df_isna_CLIENT['error'] = 'CLIENTE NO ENCONTRADO EN DB'
    df = df.dropna(subset=['client_id'])
    if len(df) == 0:
      self.upload.observations = 'Observacion: No se encontraron CLIENTES correspondientes'
      self.upload.visibility_error = True
      self.upload.state = "finalizado"
      self.upload.save()
      return


    # * Guardar Pagos
    df_pays = df[['client_id', 'payment_date', 'payment_amount', 'account_name', 'channel', 'capital_balance', 'franja', 'percentage_gac', 'value_gac']].copy()
    df_pays['created_at'] = timezone.now()
    df_pays['updated_at'] = timezone.now()
    df_pays['state'] = 1
    self.bulk_create(df_pays, Pays, df_pays.columns)


    # Guardar errores
    df_errors = pd.concat([
      df_isna_CLIENT
    ])
    df_errors['----'] = '---'
    self.save_error_log(df_errors[['----', 'identification', 'payment_amount', 'channel', 'error']])
