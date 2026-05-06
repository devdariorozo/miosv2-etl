from miosv2_etl.Load import Load
from django.utils import timezone
from cartera_popular_castigo.models import Clients, Dues, GeneralParameters, Parameters, Promises, QuotaPromises, HistoricalPromises
import numpy as np
import pandas as pd
import sys
import os
from django.core.files.storage import FileSystemStorage
from datetime import date, timedelta
import calendar

# import environ

# env = environ.Env()
# environ.Env.read_env()

class LoadStates(Load):

  def __init__(self, *args):
    super().__init__(*args)
    self.errors = pd.DataFrame(columns = ["identificacion","error"])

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
    req_columns = ['CEDULA', 'FECHA_RADICACION', 'FECHA DECISION', 'DECISIÓN', 'ESTAMENTO', 'ESTADO FINAL NEGOCIACION', 'CAUSAL', 'OBSERVACIONES GENERALES']
    diff_req = set(req_columns) - set(df.columns.to_list())
    if len(diff_req) > 0:
        raise Exception( 'Error: Columnas Obligatorias - {}'.format(','.join(list(diff_req))))

    # Columnas obligatorias con sus mensajes de error
    columnas_obligatorias = {
      'CEDULA': 'CAMPO CEDULA OBLIGATORIO',
      'FECHA_RADICACION': 'CAMPO FECHA_RADICACION OBLIGATORIO',
      'FECHA DECISION': 'CAMPO FECHA DECISION OBLIGATORIO',
      'DECISIÓN': 'CAMPO DECISIÓN OBLIGATORIO',
      'ESTAMENTO': 'CAMPO ESTAMENTO OBLIGATORIO',
      'ESTADO FINAL NEGOCIACION': 'CAMPO ESTADO FINAL NEGOCIACION OBLIGATORIO',
      'CAUSAL': 'CAMPO CAUSAL OBLIGATORIO',
      'OBSERVACIONES GENERALES': 'CAMPO OBSERVACIONES GENERALE OBLIGATORIO'
    }
    # Crear DataFrame de errores para filas con valores vacíos en las columnas obligatorias
    df_errors1 = pd.concat([
      df[df[col].isna()].assign(error=error_msg)
      for col, error_msg in columnas_obligatorias.items()
    ])
    # Quitar filas con valores vacíos en las columnas obligatorias del DataFrame principal
    df = df.dropna(subset=columnas_obligatorias.keys())
    # Validar si el DataFrame quedó vacío
    if df.empty:
      print('No hay datos para procesar')
      self.upload.observations = 'No hay datos para procesar'
      return

    ### ~ Cambiar Nombres De Las Columnas
    new_columns = {
      'CEDULA': 'identification',
      'FECHA_RADICACION': 'filing_date',
      'FECHA DECISION': 'decision_date',
      'DECISIÓN': 'decision',
      'ESTAMENTO': 'estate',
      'CAUSAL': 'causal',
      'OBSERVACIONES GENERALES': 'observations',
      'ESTADO FINAL NEGOCIACION': 'final_state_negotiation'
    }
    df = df.rename(columns=new_columns)

    # Format DATEs
    df['filing_date']    = pd.to_datetime(df['filing_date'], errors='coerce').dt.date
    df['decision_date']  = pd.to_datetime(df['decision_date'], errors='coerce').dt.date
    df['filing_date']    = df['filing_date'].replace({pd.NaT: None})
    df['decision_date']  = df['decision_date'].replace({pd.NaT: None})

    df = df[['identification', 'filing_date', 'decision_date', 'decision', 'estate', 'causal', 'observations', 'final_state_negotiation']]
    # Asignar Estado de Parameters
    parameters = Parameters.objects.filter(type='EFN', deleted_at__isnull=True)
    parameters_map = {param.name: param.default_value for param in parameters}
    df['state_id_negotiation'] = df.apply(lambda row : parameters_map.get(str(row['final_state_negotiation']), None), axis=1)

    df_isna_state_id_negotiation = df[df['state_id_negotiation'].isna()].copy()
    df_isna_state_id_negotiation['error'] = 'ESTADO FINAL NEGOCIACION NO ENCONTRADO EN DB'
    df = df[df['state_id_negotiation'].notna()]

    # Guardar errores
    df_errors = pd.concat([
      df_errors1,
      df_isna_state_id_negotiation
    ])
    df_errors['----'] = '---'
    self.save_error_log(df_errors[['----', 'CONSECUTIVO', 'CEDULA', 'error']])
    if df.empty:
      print('No hay datos para procesar.')
      self.upload.observations = 'No hay datos para procesar'
      return
    

    ### ~ Cumplir promesas
    df_a_cumplir = df[df['state_id_negotiation'] == '23']
    self.cumplirPromesas(df_a_cumplir)

    ### ~ Romper promesas
    df_a_romper = df[df['state_id_negotiation'] == '24']
    self.romperPromesas(df_a_romper)

    ### ~ Promesas pendientes
    df_a_pendiente = df[df['state_id_negotiation'] == '22']
    self.pendientePromesas(df_a_pendiente)

    print("Proceso finalizado")


  def cumplirPromesas(self, df):
    print("cumplirPromesas")
    # Obtener clientes y datos relacionados
    identifications = df['identification'].tolist()
    clientes = Clients.objects.filter(identification__in=identifications)
    deudas = Dues.objects.filter(client_id__in=clientes, state__in=[195]) #TODO 186?
    promesas = Promises.objects.filter(client_id__in=clientes, promise_state_id=22)
    quotas_promesas = QuotaPromises.objects.filter(promise_id__in=promesas, quota_state_id=22)
    if len(list(promesas.values())) == 0:
      print('No hay promesas para procesar')
      self.upload.observations = 'No hay promesas para procesar'
      return

    # Asignar Cliente
    clients_df = pd.DataFrame(list(clientes.values('id', "identification"))) if len(list(clientes.values())) > 0 \
                                else pd.DataFrame(columns=['id', "identification"])
    df = df.merge(clients_df, how="left", left_on="identification", right_on="identification")
    df.rename(columns={"id": "client_id"}, inplace=True)
    # Asignar Promesa
    promesas_df = pd.DataFrame(list(promesas.values('id', "client_id"))) if len(list(promesas.values())) > 0 \
                                else pd.DataFrame(columns=['id', "client_id"])
    df['promises_model'] = promesas
    df = df.merge(promesas_df, how="left", left_on="client_id", right_on="client_id")
    df.rename(columns={"id": "promise_id"}, inplace=True)

    # Cumplir cuotas
    quotas_promesas.update(quota_state_id=23)
    # Cumplir promesa
    df = df[df['promises_model'].notna()]
    columns_to_update = ['filing_date', 'decision_date', 'decision', 'estate', 'causal']
    for idx,row in df.iterrows():
      for column in columns_to_update:
        setattr(row.promises_model, column, row[column])
      row.promises_model.updated_at = timezone.now()
      row.promises_model.promise_state_id = 23
      row.promises_model.add_observation = "Se cumple promesa por cargue de estados"
    columns_to_update = columns_to_update + ['updated_at', 'promise_state_id', 'add_observation']
    self.bulk_update( df, Promises, columns_to_update, "promises_model" )
    # Cumplir deudas
    deudas.update(state=188, cancellation_date=timezone.now())

    # INSERT HistoricalPromises
    df['created_at'] = timezone.now()
    df['updated_at'] = timezone.now()
    columns_to_insert = ['promise_id', 'filing_date', 'decision_date', 'decision', 'estate', 'causal', 'observations', 'final_state_negotiation', 'created_at', 'updated_at']
    df = df[columns_to_insert]
    self.bulk_create(df, HistoricalPromises, columns_to_insert)

  def romperPromesas(self, df):
    print("romperPromesas")
    # Obtener clientes y datos relacionados
    identifications = df['identification'].tolist()
    clientes = Clients.objects.filter(identification__in=identifications)
    deudas = Dues.objects.filter(client_id__in=clientes, state__in=[195])
    promesas = Promises.objects.filter(client_id__in=clientes, promise_state_id=22)
    quotas_promesas = QuotaPromises.objects.filter(promise_id__in=promesas, quota_state_id=22) #TODO 23?
    if len(list(promesas.values())) == 0:
      return

    # Asignar Cliente
    clients_df = pd.DataFrame(list(clientes.values('id', "identification"))) if len(list(clientes.values())) > 0 \
                                else pd.DataFrame(columns=['id', "identification"])
    df = df.merge(clients_df, how="left", left_on="identification", right_on="identification")
    df.rename(columns={"id": "client_id"}, inplace=True)
    # Asignar Promesa
    promesas_df = pd.DataFrame(list(promesas.values('id', "client_id"))) if len(list(promesas.values())) > 0 \
                                else pd.DataFrame(columns=['id', "client_id"])
    df['promises_model'] = promesas
    df = df.merge(promesas_df, how="left", left_on="client_id", right_on="client_id")
    df.rename(columns={"id": "promise_id"}, inplace=True)

    # Romper cuotas
    quotas_promesas.update(quota_state_id=24)
    # Romper promesa
    df = df[df['promises_model'].notna()]
    columns_to_update = ['filing_date', 'decision_date', 'decision', 'estate', 'causal']
    for idx,row in df.iterrows():
      for column in columns_to_update:
        setattr(row.promises_model, column, row[column])
      row.promises_model.updated_at = timezone.now()
      row.promises_model.promise_state_id = 24
      row.promises_model.add_observation = "Se rompe promesa por cargue de estados"
    columns_to_update = columns_to_update + ['updated_at', 'promise_state_id', 'add_observation']
    self.bulk_update( df, Promises, columns_to_update, "promises_model" )
    # Activar deudas
    deudas.update(state=186)

    # INSERT HistoricalPromises
    df['created_at'] = timezone.now()
    df['updated_at'] = timezone.now()
    columns_to_insert = ['promise_id', 'filing_date', 'decision_date', 'decision', 'estate', 'causal', 'observations', 'final_state_negotiation', 'created_at', 'updated_at']
    df = df[columns_to_insert]
    self.bulk_create(df, HistoricalPromises, columns_to_insert)

  def pendientePromesas(self, df):
    print("pendientePromesas")
    # Obtener clientes y datos relacionados
    identifications = df['identification'].tolist()
    clientes = Clients.objects.filter(identification__in=identifications)
    deudas = Dues.objects.filter(client_id__in=clientes, state__in=[186])
    promesas = Promises.objects.filter(client_id__in=clientes, promise_state_id=24)
    quotas_promesas = QuotaPromises.objects.filter(promise_id__in=promesas, quota_state_id=24) # TODO se pasa a pendiente?
    if len(list(promesas.values())) == 0:
      return

    # Asignar Cliente
    clients_df = pd.DataFrame(list(clientes.values('id', "identification"))) if len(list(clientes.values())) > 0 \
                                else pd.DataFrame(columns=['id', "identification"])
    df = df.merge(clients_df, how="left", left_on="identification", right_on="identification")
    df.rename(columns={"id": "client_id"}, inplace=True)
    # Asignar Promesa
    promesas_df = pd.DataFrame(list(promesas.values('id', "client_id"))) if len(list(promesas.values())) > 0 \
                                else pd.DataFrame(columns=['id', "client_id"])
    df['promises_model'] = promesas
    df = df.merge(promesas_df, how="left", left_on="client_id", right_on="client_id")
    df.rename(columns={"id": "promise_id"}, inplace=True)

    # Marcar pendiente cuotas
    quotas_promesas.update(quota_state_id=22)
    # Marcar pendiente promesa
    df = df[df['promises_model'].notna()]
    columns_to_update = ['filing_date', 'decision_date', 'decision', 'estate', 'causal']
    for idx,row in df.iterrows():
      for column in columns_to_update:
        setattr(row.promises_model, column, row[column])
      row.promises_model.updated_at = timezone.now()
      row.promises_model.promise_state_id = 22
      row.promises_model.add_observation = "Se marca pendiente promesa por cargue de estados"
    columns_to_update = columns_to_update + ['updated_at', 'promise_state_id', 'add_observation']
    self.bulk_update( df, Promises, columns_to_update, "promises_model" )
    # Marcar pendiente deudas
    deudas.update(state=195)

    # INSERT HistoricalPromises
    df['created_at'] = timezone.now()
    df['updated_at'] = timezone.now()
    columns_to_insert = ['promise_id', 'filing_date', 'decision_date', 'decision', 'estate', 'causal', 'observations', 'final_state_negotiation', 'created_at', 'updated_at']
    df = df[columns_to_insert]
    self.bulk_create(df, HistoricalPromises, columns_to_insert)

