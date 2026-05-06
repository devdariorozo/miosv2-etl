from miosv2_etl.Load import Load
from django.utils import timezone
from cartera_movistarpremiun.models import Clients, Dues, Phones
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

class LoadAssigment(Load):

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
    try:
      df = pd.read_csv(self.upload.file, sep='|', dtype=str, encoding='utf-8', on_bad_lines="skip")
    except UnicodeDecodeError:
      try:
        df = pd.read_csv(self.upload.file, sep='|', dtype=str, encoding='latin1', on_bad_lines="skip")
      except UnicodeDecodeError:
        df = pd.read_csv(self.upload.file, sep='|', dtype=str, encoding='ISO-8859-1', on_bad_lines="skip")

    req_columns = ['CLIENTE', 'COD_LUNA', 'RAZON_SOCIAL', 'RESPONSABLE', 'CUENTA', 'NUMERO_SERVICIO', 'MIN_VTO', 'NEGOCIO',
                    'ESTADO_SERVICIO', 'CAMPANIA', 'SISTEMA', 'GESTION_ACTUAL', "TELEF_REFERENCIA_1", "TELEF_REFERENCIA_2"]

    diff_req              = set(req_columns) - set(df.columns.to_list())
    if len(diff_req) > 0:
        raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )

    # Insert Data Uploads
    definitive = self.request.POST.get("definitive")
    self.upload.definitive = definitive
    fecha_vigencia = self.request.POST.get("fecha_vigencia")
    fecha_vigencia = pd.to_datetime(fecha_vigencia, format='%Y/%m/%d')
    self.upload.fecha_vigencia = fecha_vigencia

    # * Quitar CUENTA y COD_LUNA en None
    df_errors_cuenta = df[df['CUENTA'].isna()]
    df_errors_luna = df[df['COD_LUNA'].isna()]
    df = df[df['CUENTA'].notna()]
    df = df[df['COD_LUNA'].notna()]

    df_errors = pd.concat([df_errors_cuenta, df_errors_luna])
    df_errors['error'] = 'Faltan campos obligatorios'

    nuevas_columns_clients = {
      'COD_LUNA': 'cod_luna',
      'RAZON_SOCIAL': 'client',
      'RESPONSABLE': 'responsible',
    }
    df = df.rename(columns=nuevas_columns_clients)
    nuevas_columns_dues = {
      'CLIENTE': 'cod_client',
      'CUENTA': 'account_code',
      'NUMERO_SERVICIO': 'service_number',
      'MIN_VTO': 'account_date',
      'NEGOCIO': 'business',
      'ESTADO_SERVICIO': 'service_state',
      'CAMPANIA': 'campaign',
      'SISTEMA': 'system',
      'GESTION_ACTUAL': 'management_act'
    }
    df = df.rename(columns=nuevas_columns_dues)\

    # Tomar CodCuenta con valores 0 y los que van bien
    df_with_0 = df.copy()
    df_with_0 = df_with_0[df_with_0['account_code'] == '0']
    df_with_0['account_code'] = df_with_0['cod_client'].copy()
    df = df[df['account_code'] != '0']

    df = pd.concat([df, df_with_0], ignore_index=True)

    # Quitar Duplicados
    df = df.drop_duplicates(subset=['account_code'], keep='first')

    df['account_date'] = pd.to_datetime(df['account_date'])
    df['account_date'] = df['account_date'].dt.date
    df = df.applymap(lambda x: None if pd.isna(x) else x)

    # Traer Clients de DB
    dues_with_clients = Dues.objects.select_related('client')
    data = dues_with_clients.values('client__cod_luna', 'account_code')
    df_cod_client_account = pd.DataFrame(list(data)) if len(list(data.values())) > 0 \
                                else pd.DataFrame(columns=["client__cod_luna", "account_code"])
    df_cod_client_account = df_cod_client_account.rename(columns={'client__cod_luna': 'cod_luna'})

    # Validar cuales se insertan y cuales se actualizan
    df = df.merge(df_cod_client_account, how="left", indicator=True)
    df_to_insert = df[df['_merge'] == 'left_only']
    df_to_insert = df_to_insert.drop(columns=['_merge'])
    df_to_update = df[df['_merge'] == 'both']
    df_to_update = df_to_update.drop(columns=['_merge'])

    definitive = self.request.POST.get("definitive")
    if definitive == '1':
      # Colocar deleted_at en DB Clients y Dues
      clients = Clients.objects.all().order_by('cod_luna')
      clients.update(deleted_at = timezone.now())
      dues = Dues.objects.values("account_code")
      dues.update(deleted_at = timezone.now())



    ### ~ Update
    # * Update Clients
    clients_list = Clients.objects.all().order_by('cod_luna')
    clients_df = pd.DataFrame(list(clients_list.values("cod_luna"))) if len(list(clients_list.values())) > 0 \
                                else pd.DataFrame(columns=["cod_luna"])
    clients_df["clients_model"] = clients_list
    df_to_update_clients = df_to_update.merge(clients_df , how="left")
    df_to_update_clients = df_to_update_clients[df_to_update_clients['clients_model'].notna()]
    df_to_update_clients = df_to_update_clients.drop_duplicates(subset=['cod_luna'], keep='last')

    columns_to_update = ['client', 'responsible']
    for idx,row in df_to_update_clients.iterrows():
      for column in columns_to_update:
        setattr(row.clients_model, column, row[column])
      row.clients_model.updated_at = timezone.now()
      row.clients_model.deleted_at = None
    columns_to_update = columns_to_update + ['updated_at', 'deleted_at']
    self.bulk_update( df_to_update_clients, Clients, columns_to_update, "clients_model" )

    # * Update Dues
    dues_list = Dues.objects.all().order_by('account_code')
    dues_df = pd.DataFrame(list(dues_list.values("account_code"))) if len(list(dues_list.values())) > 0 \
                                else pd.DataFrame(columns=["account_code"])
    dues_df["dues_model"] = dues_list
    df_to_update_dues = df_to_update.merge(dues_df , how="left")
    df_to_update_dues = df_to_update_dues[df_to_update_dues['dues_model'].notna()]

    df_to_update_dues['campaign'] = df_to_update_dues['campaign'].replace(np.nan, None)
    columns_to_update = [ 'service_number', 'account_date', 'business', 'service_state', 'campaign', 'system', 'management_act' ]
    for idx,row in df_to_update_dues.iterrows():
      for column in columns_to_update:
        setattr(row.dues_model, column, row[column])
      row.dues_model.updated_at = timezone.now()
      row.dues_model.deleted_at = None

    columns_to_update = columns_to_update + ['updated_at', 'deleted_at']
    self.bulk_update( df_to_update_dues, Dues, columns_to_update, "dues_model" )



    ### ~ Insert
    df_to_insert['created_at'] = timezone.now()
    df_to_insert['upload_date'] = timezone.now()
    df_to_insert['updated_at'] = timezone.now()

    # * Insert Clients
    clients = Clients.objects.values("cod_luna")
    clients_db = pd.DataFrame(clients) if clients.count() > 0 else  pd.DataFrame( columns = ["cod_luna"])
    clients_db['cod_luna'] = clients_db['cod_luna'].astype(str)

    # Validar cuales se insertan en Clients y Dues, y cuales solo en Dues (Solo Deudas)
    df_to_insert = df_to_insert.merge(clients_db, how="left", indicator=True)
    df_insert_dues_only = df_to_insert[df_to_insert['_merge'] == 'both']
    df_insert_dues_only = df_insert_dues_only.drop(columns=['_merge'])
    df_to_insert = df_to_insert[df_to_insert['_merge'] == 'left_only']
    df_to_insert = df_to_insert.drop(columns=['_merge'])


    df_clients = df_to_insert[['cod_luna', 'responsible', 'client', 'created_at', 'upload_date', 'updated_at']].copy()
    df_clients = df_clients.drop_duplicates(subset=['cod_luna'], keep='first')
    self.bulk_create(df_clients, Clients, df_clients.columns)
    
    # Traer ID Clients
    df_to_insert_dues = pd.concat([df_to_insert, df_insert_dues_only], ignore_index=True)
    clients_inserted = Clients.objects.values('cod_luna', 'id')
    clients_inserted = pd.DataFrame(list(clients_inserted.values('cod_luna', 'id'))) if len(list(clients_inserted.values())) > 0 \
                                else pd.DataFrame(columns=['cod_luna', 'id'])


    # * Insert Dues
    df_dues = df_to_insert_dues[['cod_luna', 'cod_client', 'account_code', 'service_number', 'account_date', 'business', 'service_state',
                                'campaign', 'system', 'management_act', 'created_at', 'updated_at']].copy()

    df_dues = df_dues.merge(df_cod_client_account['account_code'], how="left", indicator=True)
    df_error = df_dues[df_dues['_merge'] == 'both']
    df_error = df_error.drop(columns=['_merge'])
    df_dues = df_dues[df_dues['_merge'] == 'left_only']
    df_dues = df_dues.drop(columns=['_merge'])

    df_error = df_error.rename(columns={'account_code': 'CUENTA', 'cod_luna': 'COD_LUNA'})
    df_error['error'] = 'La Cuenta es de otro Cliente'
    df_errors = pd.concat([df_errors, df_error])
    self.save_error_log(df_errors[['CUENTA', 'COD_LUNA', 'error']])

    # Asignar client_id - FOREIGN KEY
    df_dues['client_id'] = df_dues['cod_luna'].map(clients_inserted.set_index('cod_luna')['id'])
    df_dues = df_dues[df_dues['client_id'].notna()]
    df_dues['client_id'] = df_dues['client_id'].astype(int)

    df_dues = df_dues.drop(columns=['cod_luna'])
    df_dues['campaign'] = df_dues['campaign'].replace(np.nan, None)
    self.bulk_create(df_dues, Dues, df_dues.columns)


    # * Insert Phones
    df_phones = df_to_insert[['cod_luna', 'TELEF_REFERENCIA_1', 'TELEF_REFERENCIA_2']].copy()
    # Asignar client_id - FOREIGN KEY
    df_phones['client_id'] = df_phones['cod_luna'].map(clients_inserted.set_index('cod_luna')['id'])
    df_phones = df_phones[df_phones['client_id'].notna()]
    df_phones['client_id'] = df_phones['client_id'].astype(int)
    df_phones = df_phones.drop(columns = ['cod_luna'])

    df_phones_insert = pd.DataFrame({'phone': [None], 'client_id': [None], 'created_at': [None]})
    for index, row in df_phones.iterrows():
        for column in ["TELEF_REFERENCIA_1", "TELEF_REFERENCIA_2"]:
            if len(str(row[column])) > 5:
                df_phones_insert = pd.concat([df_phones_insert, pd.DataFrame({'phone': row[column], 'client_id': [row['client_id']]})], ignore_index=True)

    df_phones_insert = df_phones_insert[df_phones_insert['phone'].notna()]
    df_phones_insert['created_at'] = timezone.now()
    df_phones_insert['telephone_type_id'] = 58

    df_phones_insert = df_phones_insert.drop_duplicates(subset=['client_id', 'phone'], keep='first')
    self.bulk_create(df_phones_insert, Phones, df_phones_insert.columns)

    # Sacar telefonos de los clientes actualizados
    clients = pd.DataFrame(Clients.objects.values("cod_luna", 'id'))
    df_phones_of_update = df_to_update_clients[['cod_luna', 'TELEF_REFERENCIA_1', 'TELEF_REFERENCIA_2']].merge(clients, how="left")
    df_phones_of_update = df_phones_of_update.rename(columns={'id': 'client_id'})

    df_phones_insert = pd.DataFrame({'phone': [None], 'client_id': [None], 'created_at': [None]})
    for index, row in df_phones_of_update.iterrows():
        for column in ["TELEF_REFERENCIA_1", "TELEF_REFERENCIA_2"]:
            if len(str(row[column])) > 5:
                df_phones_insert = pd.concat([df_phones_insert, pd.DataFrame({'phone': row[column], 'client_id': [row['client_id']]})], ignore_index=True)

    df_phones_insert = df_phones_insert[df_phones_insert['phone'].notna()]
    df_phones_insert['created_at'] = timezone.now()
    df_phones_insert['telephone_type_id'] = 58

    phones = pd.DataFrame(Phones.objects.values("phone", 'client_id'))
    df_phones_insert = df_phones_insert.merge(phones, how="left", indicator=True)
    df_phones_insert = df_phones_insert[df_phones_insert['_merge'] == 'left_only']
    df_phones_insert = df_phones_insert.drop(columns = ['_merge'])

    self.bulk_create(df_phones_insert, Phones, df_phones_insert.columns)

