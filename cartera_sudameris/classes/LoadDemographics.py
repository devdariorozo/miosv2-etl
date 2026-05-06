from miosv2_etl.Load import Load
from django.utils import timezone
from cartera_sudameris.models import Clients, Addresses, Phones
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

class LoadDemographics(Load):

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
    segment_type = self.request.POST.get("segment_type")
    self.upload.segment_type = segment_type

    ### ~ Leer EXCEL
    df = pd.read_excel(self.upload.file, dtype=str, decimal=",")
    df.columns = df.columns.str.strip()

    ### ~ Validar Columnas Obligatorias
    req_columns = [
      "Deudor", "c_direccion_ciudad", "c_direccion_direccion_Ajustada", 
      "FIJO 1", "FIJO 2", "FIJO 3", "FIJO 4", "FIJO 5", "FIJO 6", "FIJO 7", "FIJO 8",
      "CELULAR 1", "CELULAR 2", "CELULAR 3", "CELULAR 4", "CELULAR 5", "CELULAR 7", "CELULAR 8"
    ]
    diff_req = set(req_columns) - set(df.columns.to_list())
    if len(diff_req) > 0:
        raise Exception( 'Error: Columnas Obligatorias - {}'.format(','.join(list(diff_req))))

    ### ~ ERRORS
    df_isna_Identification = df[df['Deudor'].isna()].copy()
    df_isna_Identification['error'] = 'CAMPO Deudor OBLIGATORIO'
    # Quitar filas que tengan algun valor vacio de las siguientes columnas
    columnas_a_validar = ['Deudor']
    df = df.dropna(subset=columnas_a_validar)
    if len(df) == 0:
      self.upload.observations = 'Observacion: Sin data para procesar'
      self.upload.visibility_error = True
      self.upload.state = "finalizado"
      self.upload.save()
      return

    # Rename Columns
    df = df.rename(columns={
      'Deudor': 'identification'
    })
    df['created_at'] = timezone.now()
    df['updated_at'] = timezone.now()

    # Asignar ID de Clients
    clients_DB = Clients.objects.values('identification', 'id')
    clients_DB = pd.DataFrame(list(clients_DB.values('id', "identification"))) if len(list(clients_DB.values())) > 0 \
                                else pd.DataFrame(columns=['id', "identification"])
    df = df.merge(clients_DB, how="left")
    df = df.rename(columns={'id': 'client_id'})

    # Validar si client_id del dataframe es nulo
    df_client_id_null = df[df['client_id'].isna()].copy()
    df_client_id_null['error'] = 'CLIENTE NO EXISTE EN DB'
    # rename identification column to Deudor y drop Duedor column
    df_client_id_null = df_client_id_null.rename(columns={'identification': 'Deudor'})
    df_errors = pd.concat([
      df_isna_Identification,
      df_client_id_null
    ])
    df_errors['----'] = '----'
    self.save_error_log(df_errors[['----', 'Deudor', 'c_direccion_ciudad', 'c_direccion_direccion_Ajustada', 'CELULAR 1', 'error']])

    df = df[df['client_id'].notna()]
    if len(df) == 0:
      self.upload.observations = 'Observacion: Sin data para procesar...'
      self.upload.visibility_error = True
      self.upload.state = "finalizado"
      self.upload.save()
      return

    ### ~ Manage Clients
    self.manage_phones(df)
    self.manage_addresses(df)

    print("Proceso Finalizado 👽👽👽")

  def manage_phones (self, df):
    ### * Insert Phones
    df_phones = df.copy()

    # Tomar celulares
    df_celulares = pd.DataFrame({'client_id': [], 'created_at': [], 'updated_at': [], 'phone': []})
    phone_columns = ["CELULAR 1", "CELULAR 2", "CELULAR 3", "CELULAR 4", "CELULAR 5", "CELULAR 7", "CELULAR 8"]
    for col in phone_columns:
      temp = df_phones[["client_id", 'created_at', 'updated_at', col]]
      temp = temp.loc[:, ~temp.columns.duplicated()]
      temp.columns = ["client_id", 'created_at', 'updated_at', "phone"]
      df_celulares = pd.concat([df_celulares, temp], ignore_index=True)

    # Tomar Fijos del Excel
    df_fijos = pd.DataFrame({'client_id': [], 'created_at': [], 'updated_at': [], 'phone': []})
    phone_columns = ["FIJO 1", "FIJO 2", "FIJO 3", "FIJO 4", "FIJO 5", "FIJO 6", "FIJO 7", "FIJO 8"]
    for col in phone_columns:
      temp = df_phones[["client_id", 'created_at', 'updated_at', col]]
      temp = temp.loc[:, ~temp.columns.duplicated()]
      temp.columns = ["client_id", 'created_at', 'updated_at', "phone"]
      df_fijos = pd.concat([df_fijos, temp], ignore_index=True)

    df_celulares["telephone_type_id"] = 57
    df_fijos["telephone_type_id"] = 58
    # Concatenar celulares y fijos
    df_phones = pd.concat([df_celulares, df_fijos], ignore_index=True)
    df_phones = df_phones[df_phones["phone"].notnull()]

    # Validar duplicacion de telefonos, identificacion y telefono
    df_phones = df_phones.drop_duplicates(subset=['phone', 'client_id'], keep='last')

    # Validar si ya hay telefono en DB
    phones_DB = Phones.objects.all().order_by('client_id')
    phones_df = pd.DataFrame(list(phones_DB.values("client_id", "phone"))) if len(list(phones_DB.values())) > 0 \
                                else pd.DataFrame(columns=["client_id"])
    phones_df["phones_model"] = phones_DB
    df_phones = df_phones.merge(phones_df , how="left")

    df_phones_insert = df_phones[df_phones['phones_model'].isna()]
    df_phones_update = df_phones[df_phones['phones_model'].notna()]
    df_phones_insert = df_phones_insert[df_phones_insert['client_id'].notna()]
    df_phones_insert = df_phones_insert.drop(columns=['phones_model'])

    self.bulk_create(df_phones_insert, Phones, df_phones_insert.columns)

    # Actualizar Phones - Solo dejar null la columna deleted_at
    df_phones_update = df_phones_update.dropna(subset=['phones_model'])
    if len(df_phones_update) == 0:
      return
    for idx, row in df_phones_update.iterrows():
      row.phones_model.deleted_at = None

    self.bulk_update(df_phones_update, Phones, ['deleted_at'], "phones_model")


  def manage_addresses (self, df):
    ### * Insert Addresses
    df_addresses = df.copy()
    df_addresses['place_id'] = 1
    dataAddress= ['c_direccion_ciudad','c_direccion_direccion_Ajustada']
    df_addresses[dataAddress] = df_addresses[dataAddress].fillna('')
    # Rename
    df_addresses = df_addresses.rename(columns={
      'c_direccion_direccion_Ajustada': 'address',
      'c_direccion_ciudad': 'city',
    })
    df_addresses = df_addresses[['address', 'city', 'place_id', 'identification', 'created_at', 'updated_at', 'client_id']]

    # Validar duplicacion de direcciones, identificacion y direccion
    df_addresses = df_addresses.drop_duplicates(subset=['identification', 'address'], keep='first')

    # Validar si ya hay direccion en DB
    addresses_DB = Addresses.objects.all().order_by('client_id')
    adrs_df = pd.DataFrame(list(addresses_DB.values("client_id", "address"))) if len(list(addresses_DB.values())) > 0 \
                                else pd.DataFrame(columns=["client_id"])
    adrs_df["adrs_model"] = addresses_DB
    df_addresses = df_addresses.merge(adrs_df , how="left")
    df_addresses_insert = df_addresses[df_addresses['adrs_model'].isna()]

    df_addresses_insert = df_addresses_insert.drop(columns=['adrs_model'])
    df_addresses_insert = df_addresses_insert[df_addresses_insert['client_id'].notna()]
    df_addresses_insert = df_addresses_insert.drop(columns=['identification'])

    self.bulk_create(df_addresses_insert, Addresses, df_addresses_insert.columns)

