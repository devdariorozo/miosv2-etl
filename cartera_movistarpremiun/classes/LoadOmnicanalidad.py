from miosv2_etl.Load import Load
from django.utils import timezone
from cartera_movistarpremiun.models import Managements, Clients, Dues, DueManagement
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
      df = pd.read_csv(self.upload.file, delimiter='\t', dtype=str, encoding='utf-8', on_bad_lines="skip")
    except UnicodeDecodeError:
      try:
        df = pd.read_csv(self.upload.file, delimiter='\t', dtype=str, encoding='latin1', on_bad_lines="skip")
      except UnicodeDecodeError:
        df = pd.read_csv(self.upload.file, delimiter='\t', dtype=str, encoding='ISO-8859-1', on_bad_lines="skip")

    # Renombrar las columnas eliminando los espacios al final
    nuevos_nombres = {columna: columna.strip() for columna in df.columns}
    df = df.rename(columns=nuevos_nombres)

    req_columns = ['FECHA', 'CORREO', 'ESTADO', 'SUBESTADO', 'FECHA VISUALIZADO', 'HORA CLIC', 'URL', 'NRO CLIC', 'CUENTA', 'RUC']

    diff_req              = set(req_columns) - set(df.columns.to_list())
    if len(diff_req) > 0:
        raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )

    df = df.rename(columns={'CUENTA': 'account_code', 'RUC': 'cod_luna'})

    # Traer Clientes con sus Cuentas
    dues_with_clients = Dues.objects.select_related('client')
    data = dues_with_clients.values('client__cod_luna', 'client__id', 'account_code', 'id', "deleted_at")
    df_cod_client_account = pd.DataFrame(list(data)) if len(list(data.values())) > 0 \
                            else pd.DataFrame(columns=['client__cod_luna', 'client__id', 'account_code', 'id'])
    df_cod_client_account = df_cod_client_account.rename(columns={
      'client__cod_luna': 'cod_luna',
      'client__id': 'client_id',
      'id': 'due_id',
    })

    #  *Validar cuales del cargue son para tipificar y cuales estan mal
    df = df.merge(df_cod_client_account, how="left", indicator=True)
    df_to_tipif = df[df['_merge'] == 'both']
    df_to_tipif = df_to_tipif.drop(columns=['_merge'])

    df_error = df[df['_merge'] == 'left_only']
    df_error = df_error.drop(columns=['_merge'])
    df_error['error'] = 'Cuenta o RUC incorrecto'
    df_error = df_error.rename(columns={'account_code': 'CUENTA', 'cod_luna': 'RUC'})
    self.save_error_log(df_error[['CUENTA', 'RUC', 'error']])

    df_Managements = df_to_tipif.copy()
    user_id = self.request.POST.get("user_id")
    self.upload.user_id = user_id
    df_Managements['user_id'] = user_id
    df_Managements['user'] = self.upload.user

    df_Managements['management_date'] = timezone.now()
    created_at = timezone.now().strftime('%Y-%m-%d %H:%M:%S')
    df_Managements['created_at'] = created_at
    df_Managements['updated_at'] = timezone.now()
    df_Managements['start_hour'] = '00:00:00'
    df_Managements['end_hour'] = '00:00:00'

    df_Managements['action'] = 1
    df_Managements['contact'] = 1
    df_Managements['consequence'] = 13
    df_Managements = df_Managements.rename(columns={'CORREO': 'email'})
    df_Managements['tel_located'] = ''
    df_Managements['reason_no_pay'] = ''


    df_Managements['other_information'] = df_Managements[["action", "contact", "consequence", 'email', "tel_located", "reason_no_pay"]] \
    .apply(lambda x: x.to_dict(), axis=1)

    df_Managements_ins = df_Managements[['client_id', 'user_id', 'account_code', 'user', 'management_date', 'created_at', 'start_hour', 'end_hour', 'other_information']]
    df_Managements = df_Managements[['client_id', 'user_id', 'account_code', 'due_id', 'deleted_at', 'user', 'management_date', 'created_at', 'start_hour', 'end_hour', 'other_information']]

    df_Managements_ins = df_Managements_ins.rename(columns={'account_code': 'account_omnicanalidad'})
    self.bulk_create(df_Managements_ins, Managements, df_Managements_ins.columns)

    latest_managements = Managements.objects.filter(created_at=created_at).values("account_omnicanalidad", "id")
    latest_managements = pd.DataFrame(latest_managements) if latest_managements.count() > 0 else  pd.DataFrame( columns = ["account_omnicanalidad", "id"])
    latest_managements = latest_managements.rename(columns={'id': 'management_id'})


    df_due_manage = df_Managements.copy()
    latest_managements = latest_managements.rename(columns={'account_omnicanalidad': 'account_code'})
    df_due_manage = latest_managements.merge(df_due_manage, how="left")

    ### * Insert DueManagement

    df_due_manage.replace({pd.NaT: None}, inplace=True)
    df_due_manage = df_due_manage[['client_id', 'due_id', 'management_id', 'deleted_at']]
    df_due_manage = df_due_manage[df_due_manage["deleted_at"].isna()]
    df_due_manage = df_due_manage.drop(columns=['deleted_at', 'client_id'])

    df_due_manage['created_at'] = timezone.now()
    df_due_manage['updated_at'] = timezone.now()

    self.bulk_create(df_due_manage, DueManagement, df_due_manage.columns)
