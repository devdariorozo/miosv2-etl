from miosv2_etl.Load import Load
from django.utils import timezone
import numpy as np
import pandas as pd
import sys
import os
from cartera_entreamigos.models import Clients, Emails, Addresses, Management
from django.core.files.storage import FileSystemStorage
from datetime import date, timedelta
import calendar

# import environ

# env = environ.Env()
# environ.Env.read_env()

class LoadDemograficos(Load):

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
    req_columns = ['Documento', 'Email']
    diff_req = set(req_columns) - set(df.columns.to_list())
    if len(diff_req) > 0:
        raise Exception( 'Error: Columnas Obligatorias - {}'.format(','.join(list(diff_req))))

    ### ~ ERRORS
    df_isna_cedula = df[df['Documento'].isna()].copy()
    df_isna_cedula['error'] = 'CAMPO cedula OBLIGATORIO'

    # Quitar filas que tengan algun valor vacio de las siguientes columnas
    columnas_a_validar = ['Documento']
    df = df.dropna(subset=columnas_a_validar)
    if len(df) == 0:
      self.upload.observations = 'Observacion: No se encontraron Clientes'
      self.upload.visibility_error = True
      self.upload.state = "finalizado"
      self.upload.save()
      return

    df = df.rename(columns={'Documento': 'identification'})

    # Asignar Cliente
    clients_list = Clients.objects.filter(identification__in = df['identification'].unique().tolist()).order_by('identification')
    clients_df = pd.DataFrame(list(clients_list.values('id', "identification"))) if len(list(clients_list.values())) > 0 \
                                else pd.DataFrame(columns=['id', "identification"])
    df = df.merge(clients_df, how="left", left_on="identification", right_on="identification")
    df.rename(columns={"id": "client_id"}, inplace=True)

    df_to_address = df.copy()

    # Quitar clientes duplicados y clientes que no existen
    df = df.dropna(subset=['client_id'])
    if len(df) == 0:
      self.upload.observations = 'Observacion: No se encontraron CLIENTES correspondientes'
      self.upload.visibility_error = True
      self.upload.state = "finalizado"
      self.upload.save()
      return


    # Quitar emails duplicados para el mismo cliente
    df = df.drop_duplicates(subset=['client_id', 'Email'])

    # Validar si ya existe en DB
    emails_list = Emails.objects.filter(email__in = df['Email'].unique().tolist()).order_by('email')
    emails_df = pd.DataFrame(list(emails_list.values('client_id', "email"))) if len(list(emails_list.values())) > 0 \
                                else pd.DataFrame(columns=['client_id', "email"])
    df = df.merge(emails_df, how="left", left_on=["client_id", "Email"], right_on=["client_id", "email"], indicator=True)
    df = df[df['_merge'] == 'left_only']

    # * Guardar Emails
    df_emails = df[['client_id', 'Email']].copy()
    df_emails.rename(columns={"Email": "email"}, inplace=True)
    df_emails['created_at'] = timezone.now()
    df_emails['updated_at'] = timezone.now()
    self.bulk_create(df_emails, Emails, df_emails.columns)


    ### * Adresess
    df_to_address = df_to_address.rename(columns={
      'Direccion': 'direccion',
      'Tipo Direccion': 'tipo_direccion',
      'Ciudad': 'ciudad',
      'Departamento': 'departamento',
      'Pais': 'pais'
    })

    # validar si alguna viene vacio, en tal caso se elimina la fila
    columnas_a_validar = ['direccion', 'tipo_direccion', 'ciudad', 'departamento', 'pais']
    df_to_address = df_to_address.dropna(subset=columnas_a_validar)
    
    df_to_address['created_at'] = timezone.now()
    df_to_address['updated_at'] = timezone.now()
    df_to_address['estado'] = 'ACTIVA'
    df_to_address.drop_duplicates(subset=['client_id', 'direccion'], inplace=True)

    # Validar si ya existe en DB
    addresses_list = Addresses.objects.filter(direccion__in = df_to_address['direccion'].unique().tolist()).order_by('direccion')
    addresses_df = pd.DataFrame(list(addresses_list.values('client_id', "direccion"))) if len(list(addresses_list.values())) > 0 \
                                else pd.DataFrame(columns=['client_id', "direccion"])
    df_to_address = df_to_address.merge(addresses_df, how="left", left_on=["client_id", "direccion"], right_on=["client_id", "direccion"], indicator=True)
    df_to_address = df_to_address[df_to_address['_merge'] == 'left_only']

    # * Guardar Direcciones
    df_to_address.drop(columns=['Email', 'identification', '_merge'], inplace=True)
    self.bulk_create(df_to_address, Addresses, df_to_address.columns)

    ### * Management
    # Si se crearon emails o direcciones se crea una gestion en Managements, 35 Email 36 Direcciones
    df_Managements_E = pd.DataFrame()
    if len(df_emails) > 0:
      for index, row in df_emails.iterrows():
        df_Managements_E.loc[index, 'client_id'] = row['client_id']
        df_Managements_E.loc[index, 'rrhh_id'] = user_id
        df_Managements_E.loc[index, 'user'] = self.upload.user
        df_Managements_E.loc[index, 'management_date'] = timezone.now()
        df_Managements_E.loc[index, 'created_at'] = timezone.now()
        df_Managements_E.loc[index, 'updated_at'] = timezone.now()
        df_Managements_E.loc[index, 'duration'] = '00:00:00'
        df_Managements_E.loc[index, 'status'] = 'creada'
        df_Managements_E.loc[index, 'gestion'] = 34
        df_Managements_E.loc[index, 'contacto'] = ''
        df_Managements_E.loc[index, 'telefono'] = ''
        df_Managements_E.loc[index, 'subtipificacion'] = None
        df_Managements_E.loc[index, 'tipificacion'] = 35
        df_Managements_E.loc[index, 'observations'] = row['email']

      df_Managements_E['gestion'] = df_Managements_E['gestion'].astype(int)
      df_Managements_E['tipificacion'] = df_Managements_E['tipificacion'].astype(int)
      df_Managements_E['subtipificacion'] = df_Managements_E['subtipificacion'].replace(np.nan, None)

      df_Managements_E['other_information'] = df_Managements_E[["gestion", "contacto", "telefono", "tipificacion", "subtipificacion"]] \
      .apply(lambda x: x.to_dict(), axis=1)

    df_Managements_A = pd.DataFrame()
    if len(df_to_address) > 0:
      for index, row in df_to_address.iterrows():
        df_Managements_A.loc[index, 'client_id'] = row['client_id']
        df_Managements_A.loc[index, 'rrhh_id'] = user_id
        df_Managements_A.loc[index, 'user'] = self.upload.user
        df_Managements_A.loc[index, 'management_date'] = timezone.now()
        df_Managements_A.loc[index, 'created_at'] = timezone.now()
        df_Managements_A.loc[index, 'updated_at'] = timezone.now()
        df_Managements_A.loc[index, 'duration'] = '00:00:00'
        df_Managements_A.loc[index, 'status'] = 'creada'
        df_Managements_A.loc[index, 'gestion'] = 34
        df_Managements_A.loc[index, 'contacto'] = ''
        df_Managements_A.loc[index, 'telefono'] = ''
        df_Managements_A.loc[index, 'subtipificacion'] = None
        df_Managements_A.loc[index, 'tipificacion'] = 36
        df_Managements_A.loc[index, 'observations'] = row['direccion'] + ' ' + row['ciudad'] + ' ' + row['departamento'] + ' ' + row['pais']

      df_Managements_A['gestion'] = df_Managements_A['gestion'].astype(int)
      df_Managements_A['tipificacion'] = df_Managements_A['tipificacion'].astype(int)
      df_Managements_A['subtipificacion'] = df_Managements_A['subtipificacion'].replace(np.nan, None)

      df_Managements_A['other_information'] = df_Managements_A[["gestion", "contacto", "telefono", "tipificacion", "subtipificacion"]] \
      .apply(lambda x: x.to_dict(), axis=1)

    # Concat
    df_Managements = pd.concat([
      df_Managements_E,
      df_Managements_A
    ])

    if not df_Managements.empty:
      df_Managements_ins = df_Managements[['client_id', 'rrhh_id', 'user', 'management_date', 'created_at', 'updated_at', 'other_information', 'observations',
        'status', 'duration']]

      self.bulk_create(df_Managements_ins, Management, df_Managements_ins.columns)


    # Guardar errores
    df_errors = pd.concat([
      df_isna_cedula
    ])
    df_errors['----'] = '---'
    self.save_error_log(df_errors[['----', 'Documento', 'Email', 'error']])