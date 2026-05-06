from miosv2_etl.Load import Load
from django.utils import timezone
from cartera_popular_castigo.models import Managements, Clients, Dues, TypificationActions, TypificationConsequences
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

class LoadOmnicanalidad(Load):

  def __init__(self, *args):
    super().__init__(*args)
    self.errors = pd.DataFrame(columns = ["identificacion","error"])

  def load(self):
    # try:
      self.process()
      self.upload.state = "finalizado"
      self.upload.updated_at = timezone.now()
      self.upload.save()
    # except Exception as e:
    #   exc_type, exc_obj, exc_tb = sys.exc_info()
    #   fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
    #   self.upload.observations = "{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno, str(e))[0:240]
    #   print("{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno, str(e)))
    #   self.upload.visibility_error = True
    #   self.upload.state = "finalizado"
    #   self.upload.save()

  def process(self):
    user_id = self.request.POST.get("user_id")
    self.upload.user_id = user_id

    ### ~ Leer EXCEL
    df = pd.read_excel(self.upload.file, dtype=str)
    df.columns = df.columns.str.strip()

    # Cambiar a minúsculas el encabezado de la primera columna
    df.columns = [df.columns[0].lower()] + list(df.columns[1:])

    ### ~ Validar Columnas Obligatorias
    req_columns = ['cedula', 'TELEFONO O EMAIL', 'ACCION', 'EFECTO', 'OBSERVACIONES']
    diff_req = set(req_columns) - set(df.columns.to_list())
    if len(diff_req) > 0:
        raise Exception( 'Error: Columnas Obligatorias - {}'.format(','.join(list(diff_req))))

    ### ~ ERRORS
    df_isna_cedula = df[df['cedula'].isna()].copy()
    df_isna_cedula['error'] = 'CAMPO cedula OBLIGATORIO'

    # Quitar filas que tengan algun valor vacio de las siguientes columnas
    columnas_a_validar = ['cedula']
    df = df.dropna(subset=columnas_a_validar)
    if len(df) == 0:
      return

    df = df.rename(columns={'cedula': 'identification'})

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
      return


    df_Managements = df.copy()
    df_Managements['user_id'] = user_id
    df_Managements['user'] = self.upload.user

    df_Managements['management_date'] = timezone.now()
    df_Managements['created_at'] = timezone.now()
    df_Managements['updated_at'] = timezone.now()
    df_Managements['start_hour'] = '00:00:00'
    df_Managements['end_hour'] = '00:00:00'
    df_Managements['contact'] = 1
    df_Managements['contact_type'] = df_Managements['TELEFONO O EMAIL']

    ### ~ Asignar cuentas de Dues si tiene mas de una cuenta
    dues_list = Dues.objects.filter(client_id__in=df_Managements['client_id'].unique())
    dues_df = pd.DataFrame(list(dues_list.values('id', 'client_id')))
    dues_grouped = dues_df.groupby('client_id')['id'].apply(list).reset_index()
    df_Managements = df_Managements.merge(dues_grouped, how="left", left_on="client_id", right_on="client_id")
    df_Managements.rename(columns={'id': 'account_code'}, inplace=True)

    # Reemplazar NaN con listas vacías
    df_Managements['account_code'] = df_Managements['account_code'].apply(lambda x: x if isinstance(x, list) else [])

    ### ~ Asignar Action ID
    df_Managements['ACCION'] = df_Managements['ACCION'].str.strip()
    list_typ_actions = TypificationActions.objects.filter(
        actions__in=df_Managements['ACCION'].unique()
    )
    typ_actions_map = {typ_actions.actions: typ_actions.id for typ_actions in list_typ_actions}
    df_Managements['action'] = df_Managements['ACCION'].apply(lambda x: typ_actions_map.get(x) if pd.notna(x) else None)

    df_isna_ACCION = df_Managements[df_Managements['action'].isna()].copy()
    df_isna_ACCION['error'] = 'CAMPO ACCION NO ENCONTRADO EN DB'
    df_Managements = df_Managements.dropna(subset=['action'])
    if len(df_Managements) == 0:
        self.upload.observations = 'Observacion: No se encontraron ACCION correspondientes'
        return

    ### ~ Asignar Consequences ID
    df_Managements['EFECTO'] = df_Managements['EFECTO'].str.strip()
    list_typ_consequen = TypificationConsequences.objects.filter(
        typification_action_id__in=df_Managements['action'].dropna().unique()
    )
    list_typ_consequen_df = pd.DataFrame(list(list_typ_consequen.values('id', 'name', 'typification_action_id')))
    df_Managements = df_Managements.merge(list_typ_consequen_df, how="left", left_on=["action", "EFECTO"], right_on=["typification_action_id", "name"])
    df_Managements = df_Managements.rename(columns={'id': 'consequence'})

    df_isna_EFECTO = df_Managements[df_Managements['consequence'].isna()].copy()
    df_isna_EFECTO['error'] = 'CAMPO EFECTO NO ENCONTRADO EN DB'
    df_errors = pd.concat([
      df_isna_cedula,
      df_isna_CLIENT,
      df_isna_ACCION,
      df_isna_EFECTO
    ])
    df_errors['----'] = '---'
    self.save_error_log(df_errors[['----', 'identification', 'TELEFONO O EMAIL', 'error']])
    #  Quitar action y consequens que no existen
    df_Managements = df_Managements.dropna(subset=['action', 'consequence'])
    if len(df_Managements) == 0:
      self.upload.observations = 'Observacion: No se encontraron EFECTO correspondientes'
      return

    df_Managements = df_Managements.drop(columns=['ACCION', 'EFECTO', 'typification_action_id', 'name'])
    df_Managements['other_information'] = df_Managements[["action", "account_code", "contact", "consequence", "contact_type"]] \
    .apply(lambda x: x.to_dict(), axis=1)

    df_Managements_ins = df_Managements[['client_id', 'user_id', 'user', 'management_date', 'created_at', 'updated_at', 'start_hour', 'end_hour', 'other_information', 'OBSERVACIONES']]

    df_Managements_ins = df_Managements_ins.rename(columns={'OBSERVACIONES': 'comments'})
    self.bulk_create(df_Managements_ins, Managements, df_Managements_ins.columns)
