from miosv2_etl.Load import Load
from django.utils import timezone
import numpy as np
import pandas as pd
import sys
import os
from cartera_publicar.models import Clients, Emails, Addresses, Phones, Management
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
    req_columns = ['Número de Identificación', 'Teléfono', 'Móvil', 'Correo electrónico']
    diff_req = set(req_columns) - set(df.columns.to_list())
    if len(diff_req) > 0:
        raise Exception( 'Error: Columnas Obligatorias - {}'.format(','.join(list(diff_req))))

    ### ~ ERRORS
    df_isna_cedula = df[df['Número de Identificación'].isna()].copy()
    df_isna_cedula['error'] = 'CAMPO Número de Identificación OBLIGATORIO'

    # Quitar filas que tengan algun valor vacio de las siguientes columnas
    columnas_a_validar = ['Número de Identificación']
    df = df.dropna(subset=columnas_a_validar)
    if len(df) == 0:
      self.upload.observations = 'Observacion: No se encontraron Clientes'
      self.upload.visibility_error = True
      self.upload.state = "finalizado"
      self.upload.save()
      return

    df = df.rename(columns={'Número de Identificación': 'identification'})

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


    ### ~ TELEFONOS
    df_insert_phones = self.manage_phones(df)
    print(len(df_insert_phones))

    ### ~ EMAILS
    df_insert_emails = self.manage_emails(df)
    print(len(df_insert_emails))


    ### * Management
    # Si se crearon emails o phones se crea una gestion en Managements, 35 Email 36 Direcciones
    df_Managements_E = pd.DataFrame()
    if len(df_insert_emails) > 0:
      for index, row in df_insert_emails.iterrows():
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

    df_Managements_P = pd.DataFrame()
    if len(df_insert_phones) > 0:
      for index, row in df_insert_phones.iterrows():
        df_Managements_P.loc[index, 'client_id'] = row['client_id']
        df_Managements_P.loc[index, 'rrhh_id'] = user_id
        df_Managements_P.loc[index, 'user'] = self.upload.user
        df_Managements_P.loc[index, 'management_date'] = timezone.now()
        df_Managements_P.loc[index, 'created_at'] = timezone.now()
        df_Managements_P.loc[index, 'updated_at'] = timezone.now()
        df_Managements_P.loc[index, 'duration'] = '00:00:00'
        df_Managements_P.loc[index, 'status'] = 'creada'
        df_Managements_P.loc[index, 'gestion'] = 34
        df_Managements_P.loc[index, 'contacto'] = ''
        df_Managements_P.loc[index, 'telefono'] = ''
        df_Managements_P.loc[index, 'subtipificacion'] = None
        df_Managements_P.loc[index, 'tipificacion'] = 35
        df_Managements_P.loc[index, 'observations'] = row['telefono']

      df_Managements_P['gestion'] = df_Managements_P['gestion'].astype(int)
      df_Managements_P['tipificacion'] = df_Managements_P['tipificacion'].astype(int)
      df_Managements_P['subtipificacion'] = df_Managements_P['subtipificacion'].replace(np.nan, None)

      df_Managements_P['other_information'] = df_Managements_P[["gestion", "contacto", "telefono", "tipificacion", "subtipificacion"]] \
      .apply(lambda x: x.to_dict(), axis=1)

    # Concat
    df_Managements = pd.concat([
      df_Managements_E,
      df_Managements_P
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
    self.save_error_log(df_errors[['----', 'Número de Identificación', 'Teléfono', 'Móvil', 'Correo electrónico', 'error']])




  def manage_phones(self, df):
    df['Teléfono'] = df['Teléfono'].str.replace(' ', '').str.replace('-', '')
    df['Móvil'] = df['Móvil'].str.replace(' ', '').str.replace('-', '')

    df_numeros = df[['client_id', 'identification', 'Teléfono', 'Móvil']].copy()
    
    # Unificar en una sola columna manteniendo la identificación
    df_numeros = pd.melt(df_numeros, id_vars=['client_id', 'identification'], value_vars=['Teléfono', 'Móvil'], 
                       var_name='Tipo', value_name='Telefono')
    df_numeros = df_numeros.dropna(subset=['Telefono'])

    # Traer telefonos ya existentes en DB por cliente
    phones_list = Phones.objects.filter(client_id__in=df_numeros['client_id'].unique().tolist()).order_by('client_id')
    # Pasar a DataFrame
    df_phones = pd.DataFrame.from_records(phones_list.values())
    if df_phones.empty:
      df_phones = pd.DataFrame(columns=['client_id', 'telefono'])
    else:
      df_phones = df_phones[['client_id', 'telefono']]

    # Cruzar para ver cuales ya existen
    df_phones = df_phones.merge(df_numeros, how="right", left_on=["client_id", "telefono"], right_on=["client_id", "Telefono"], indicator=True)

    df_phones_new = df_phones[df_phones['_merge'] == 'right_only']
    df_phones_new = df_phones_new[['client_id', 'Telefono']].copy()
    df_phones_new.rename(columns={"Telefono": "telefono"}, inplace=True)
    df_phones_new['codigo_pais'] = '57'
    df_phones_new['indicativo'] = '0'
    df_phones_new['estado'] = 'BUENO'
    df_phones_new['created_at'] = timezone.now()
    df_phones_new['updated_at'] = timezone.now()

    # Qutiar duplicados
    df_phones_new = df_phones_new.drop_duplicates(subset=['client_id', 'telefono'])

    self.bulk_create(df_phones_new, Phones, df_phones_new.columns)

    return df_phones_new





  def manage_emails(self, df):
    # Quitar emails duplicados para el mismo cliente
    df_emails = df.drop_duplicates(subset=['client_id', 'Correo electrónico'])
    df_emails['email'] = df_emails['Correo electrónico'].str.strip()
    df_emails = df_emails.dropna(subset=['email'])

    # Validar si ya existe en DB
    emails_list = Emails.objects.filter(email__in = df_emails['email'].unique().tolist()).order_by('email')
    emails_df = pd.DataFrame(list(emails_list.values('client_id', "email"))) if len(list(emails_list.values())) > 0 \
                                else pd.DataFrame(columns=['client_id', "email"])

    df_emails = df_emails.merge(emails_df, how="left", left_on=["client_id", "email"], right_on=["client_id", "email"], indicator=True)
    df_emails = df_emails[df_emails['_merge'] == 'left_only']

    #Quitar duplicados
    df_emails = df_emails.drop_duplicates(subset=['client_id', 'email'])

    self.bulk_create(df_emails[['client_id', 'email']], Emails, ['client_id', 'email'])

    return df_emails
