from miosv2_etl.Load import Load
from django.utils import timezone
from cartera_sudameris.models import Clients, Dues, GeneralParameters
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
    user_id = self.request.POST.get("user_id")
    self.upload.user_id = user_id
    segment_type = self.request.POST.get("segment_type")
    self.upload.segment_type = segment_type

    ### ~ Leer EXCEL
    df = pd.read_excel(self.upload.file, dtype=str, decimal=",")
    df.columns = df.columns.str.strip()

    ### ~ Validar Columnas Obligatorias
    req_columns = [
      "fecha", "DeudorMigracionGNBCO", "Deudor", "NombreDeudor", "CuentaMigracionGNBCO", 
      "Operacion", "Operacion Enmascarada", "GrupoP", "Producto", "Usuario Inicial", 
      "Usuario Final", "Usuario Actualizado", "Saldo Ini", "Saldo Act", "Capital Ini", 
      "Capital Act", "Dias Mora Ini", "Ciclo Mora Ini", "Dias Mora Fin", "CICLO Mora Act", 
      "Camp_ini", "Id_camp_ini", "Camp_fin", "Id_camp_fin", "fecha_pago_minimo", 
      "Pago Minimo", "Estado cuenta", "Estado credito", "Fecha Pago", "Ultimo Pago", 
      "Estado Juridico", "cantidad_pagos", "pago_fecha_pago", "pago_fecha_aplicacion", 
      "pago_total", "pago_total_sin_honorarios", "CAMPAÑA", "CASA ASIGNADA POR USUARIO", 
      "FECHA CASTIGO", "CIUDAD F", "DEPARTAMENTO F"
    ]
    diff_req = set(req_columns) - set(df.columns.to_list())
    if len(diff_req) > 0:
        raise Exception( 'Error: Columnas Obligatorias - {}'.format(','.join(list(diff_req))))

    ### ~ ERRORS
    df_isna_Deudor = df[df['Deudor'].isna()].copy()
    df_isna_Deudor['error'] = 'CAMPO Deudor OBLIGATORIO'
    df_isna_NombreDeudor = df[df['NombreDeudor'].isna()].copy()
    df_isna_NombreDeudor['error'] = 'CAMPO NombreDeudor OBLIGATORIO'
    df_isna_Operacion = df[df['Operacion'].isna()].copy()
    df_isna_Operacion['error'] = 'CAMPO Operacion OBLIGATORIO'
    df_isna_Operacion_Enmascarada = df[df['Operacion Enmascarada'].isna()].copy()
    df_isna_Operacion_Enmascarada['error'] = 'CAMPO Operacion Enmascarada OBLIGATORIO'
    df_isna_fecha = df[df['fecha'].isna()].copy()
    df_isna_fecha['error'] = 'CAMPO fecha OBLIGATORIO'
    df_errors = pd.concat([
      df_isna_Deudor,
      df_isna_NombreDeudor,
      df_isna_Operacion,
      df_isna_Operacion_Enmascarada,
      df_isna_fecha
    ])
    df_errors['----'] = '----'
    self.save_error_log(df_errors[['----', 'Deudor', 'NombreDeudor', 'Operacion', 'Operacion Enmascarada', 'error']])
    # Quitar filas que tengan algun valor vacio de las siguientes columnas
    columnas_a_validar = ['Deudor', 'NombreDeudor', 'Operacion', 'Operacion Enmascarada', 'fecha']
    df = df.dropna(subset=columnas_a_validar)
    if len(df) == 0:
      self.upload.observations = 'Observacion: Sin data para procesar'
      self.upload.visibility_error = True
      self.upload.state = "finalizado"
      self.upload.save()
      return

    # Format Date
    df['fecha'] = pd.to_datetime(df['fecha'], errors='coerce')
    # Validar si hay fechas vacias
    df_errors2 = df[df['fecha'].isna()].copy()
    if not df_errors2.empty:
      print('Errores en fechas')
      self.upload.observations = 'Se Encontraron Fechas Con Formato Incorrecto'
      self.upload.visibility_error = True
      self.upload.state = "finalizado"
      self.upload.save()
      return


    ### ~ Cambiar Nombres De Las Columnas
    new_columns = {
      'Deudor': 'identification',
      'NombreDeudor': 'completed_name',
      'DeudorMigracionGNBCO': 'debtor_migration_gibco',
      'CIUDAD F': 'city',
      'DEPARTAMENTO F': 'department',

      'Operacion': 'account_code',
      'Operacion Enmascarada': 'account_mask',
      'fecha': 'date_assigment',
      'CuentaMigracionGNBCO': 'account_migration_gnbco',
      'GrupoP': 'group_p',
      'Producto': 'product',
      'Usuario Final': 'final_user',
      'Usuario Actualizado': 'updated_user',
      'Saldo Ini': 'initial_balance',
      'Saldo Act': 'balance_act',
      'Capital Ini': 'inicial_capital',
      'Capital Act': 'capital_act',
      'Dias Mora Ini': 'days_overdue_initial',
      'Ciclo Mora Ini': 'cycle_overdue_initial',
      'Dias Mora Fin': 'days_overdue',
      'CICLO Mora Act': 'cycle_overdue_final',
      'Camp_ini': 'camp_ini',
      'Id_camp_ini': 'id_camp_ini',
      'Camp_fin': 'camp_fin',
      'Id_camp_fin': 'id_camp_fin',
      'fecha_pago_minimo': 'payment_date_min',
      'Pago Minimo': 'payment_min',
      'Estado cuenta': 'statement',
      'Fecha Pago': 'payment_date',
      'Ultimo Pago': 'payment_ult',
      'Estado Juridico': 'legal_status',
      'pago_fecha_pago': 'payment_date_pay',
      'pago_fecha_aplicacion': 'aplication_payment_date',
      'pago_total': 'full_payment',
      'pago_total_sin_honorarios': 'full_payment_without_fees',
      'CAMPAÑA': 'segment',
      'CASA ASIGNADA POR USUARIO': 'assigment_house_user',
      'FECHA CASTIGO': 'punishment_date',
    }
    df = df.rename(columns=new_columns)

    # Validar hay cliente y cuentas repetidas (identification, account_code)
    df_repeated = df.groupby(['identification', 'account_code']).size().reset_index(name='count')
    df_repeated = df_repeated[df_repeated['count'] > 1]

    if not df_repeated.empty:
      self.upload.observations = 'Se Encontraron Clientes Con Cuentas Repetidas'
      self.upload.visibility_error = True
      self.upload.state = "finalizado"
      self.upload.save()
      # Guardar errores
      df_errors3 = df_repeated.copy()
      df_errors3['error'] = 'CLIENTE CON CUENTA REPETIDA'
      df_errors3['----'] = '----'
      self.save_error_log(df_errors3[['----', 'identification', 'account_code', 'error']])
      return

    ### ~ Manage Clients
    self.manage_clients(df)
    self.manage_dues(df, segment_type)


  def manage_clients(self, df):
    df['created_at'] = timezone.now()
    df['updated_at'] = timezone.now()
    df['active']     = 1

    ### ~ Traer Clients de DB
    clientsDB       =  Clients.objects.filter(identification__in = df['identification'].unique().tolist()).values('identification')
    df_clients_db   =  pd.DataFrame(list(clientsDB)) if len(clientsDB) != 0 else pd.DataFrame(columns=["identification"])

    ### ~ Tomar Nuevos Y Antiguos Clients
    df_clients_all  = df_clients_db.merge(df, how="right", indicator=True)
    df_clients_news = df_clients_all[df_clients_all['_merge'] == 'right_only']
    df_clients_olds = df_clients_all[df_clients_all['_merge'] == 'both']
    df_clients_news = df_clients_news.drop(columns=['_merge'])
    df_clients_olds = df_clients_olds.drop(columns=['_merge'])

    ### ~ Insert
    df_clients_news = df_clients_news[['identification', 'completed_name', 'debtor_migration_gibco', 'city', 'department', 'created_at', 'updated_at', 'active']].copy()
    df_clients_news = df_clients_news.drop_duplicates(subset=['identification'], keep='first')
    df_clients_news = df_clients_news.where(pd.notnull(df_clients_news), None)
    self.bulk_create(df_clients_news, Clients, df_clients_news.columns)


  def manage_dues(self, df, segment_type):
    # Asignar Cliente
    clients_list = Clients.objects.filter(identification__in = df['identification'].unique().tolist()).order_by('identification')
    clients_df = pd.DataFrame(list(clients_list.values('id', "identification"))) if len(list(clients_list.values())) > 0 \
                                else pd.DataFrame(columns=['id', "identification"])
    df = df.merge(clients_df, how="left", left_on="identification", right_on="identification")
    df.rename(columns={"id": "client_id"}, inplace=True)

    # Inactivar Duedas que no vienen en el cargue (deleted_at), Solo para el segmento cargado
    existing_accounts_DB = Dues.objects.exclude(
      client_id__in=df['client_id'].unique().tolist(),
      account_code__in=df['account_code'].unique().tolist(),
    )

    accounts_DB_NO_Cargue = existing_accounts_DB.filter(state=186, segment_id=segment_type, deleted_at__isnull=True)
    accounts_DB_NO_Cargue.update(deleted_at=timezone.now())

    df['info_legal'] = None

    ### ~ Dues
    if segment_type == "215":
      # Rename Columns
      df = df.rename(
        columns={
          "ETAPA JURIDICA": "legal_stage",
          "SUB-ETAPA JURIDICA": "sub_legal_stage",
          "Abogado": "lawyer",
          "Juzgado": "court",
          "Expediente": "file_number",
          "FECHA ACT ETAPA": "stage_update_date",
          "FECHA ACT INVENTARIO": "inventory_update_date",
          "DIAS POR ETAPA": "days_per_stage",
          "VAR FECHA ACT - FECHA INV": "date_variation",
          "ESTADO PROCESO JURIDICO": "legal_process_status",
          "garantia": "warranty",
          "tipo": "type",
          "valor_estimado": "estimated_value",
          "ubicacion": "location",
          "estado": "status",
          "descripcion": "description"
        }
      )
      df_dues = df[['identification','client_id','account_code','account_mask','date_assigment','account_migration_gnbco','group_p',
                  'product','final_user','updated_user','initial_balance','balance_act','inicial_capital',
                  'capital_act','days_overdue_initial','cycle_overdue_initial','days_overdue','cycle_overdue_final',
                  'camp_ini','id_camp_ini','camp_fin','id_camp_fin','payment_date_min','payment_min','statement',
                  'payment_date','payment_ult','legal_status','payment_date_pay','aplication_payment_date','full_payment',
                  'full_payment_without_fees','segment','assigment_house_user','punishment_date', "legal_stage",
                  "sub_legal_stage", "lawyer", "court", "file_number", "stage_update_date", "inventory_update_date",
                  "days_per_stage", "date_variation", "legal_process_status", "warranty", "type",
                  "estimated_value", "location", "status", "description"]].copy()
    else:
      df_dues = df[['identification','client_id','account_code','account_mask','date_assigment','account_migration_gnbco','group_p',
                  'product','final_user','updated_user','initial_balance','balance_act','inicial_capital',
                  'capital_act','days_overdue_initial','cycle_overdue_initial','days_overdue','cycle_overdue_final',
                  'camp_ini','id_camp_ini','camp_fin','id_camp_fin','payment_date_min','payment_min','statement',
                  'payment_date','payment_ult','legal_status','payment_date_pay','aplication_payment_date','full_payment',
                  'full_payment_without_fees','segment','assigment_house_user','punishment_date']].copy()


    df_dues['created_at'] = timezone.now()
    df_dues['updated_at'] = timezone.now()
    df_dues["state"]      = 186
    df_dues["segment_id"] = segment_type

    # Format DATEs
    df_dues['date_assigment'] = pd.to_datetime(df_dues['date_assigment'], errors='coerce').dt.date
    df_dues['payment_date'] = pd.to_datetime(df_dues['payment_date'], errors='coerce')
    df_dues['payment_date_min'] = pd.to_datetime(df_dues['payment_date_min'], errors='coerce')
    df_dues['payment_date_pay'] = pd.to_datetime(df_dues['payment_date_pay'], errors='coerce').dt.date
    df_dues['aplication_payment_date'] = pd.to_datetime(df_dues['aplication_payment_date'], errors='coerce').dt.date
    df_dues['punishment_date'] = pd.to_datetime(df_dues['punishment_date'], errors='coerce').dt.date
    # Pasar Fechas NaT a None
    df_dues['date_assigment'] = df_dues['date_assigment'].replace({pd.NaT: None})
    df_dues['payment_date'] = df_dues['payment_date'].replace({pd.NaT: None})
    df_dues['payment_date_min'] = df_dues['payment_date_min'].replace({pd.NaT: None})
    df_dues['payment_date_pay'] = df_dues['payment_date_pay'].replace({pd.NaT: None})
    df_dues['aplication_payment_date'] = df_dues['aplication_payment_date'].replace({pd.NaT: None})
    df_dues['punishment_date'] = df_dues['punishment_date'].replace({pd.NaT: None})

    # Format Numerics
    df_dues['initial_balance'] = df_dues['initial_balance'].astype(float)
    df_dues['balance_act'] = df_dues['balance_act'].astype(float)
    df_dues['inicial_capital'] = df_dues['inicial_capital'].astype(float)
    df_dues['capital_act'] = df_dues['capital_act'].astype(float)
    df_dues['payment_min'] = df_dues['payment_min'].astype(float)
    df_dues["payment_ult"] = df_dues["payment_ult"].astype(float)


    ### Consultar las cuentas existentes
    existing_accounts = Dues.objects.filter(
      client_id__in=df_dues['client_id'],
      account_code__in=df_dues['account_code']
    )
    dues_df = pd.DataFrame(list(existing_accounts)) if existing_accounts.exists() \
        else pd.DataFrame(columns=["client_id", "account_code"])

    df_dues = df_dues.drop(columns=['identification'])
    # INSERT - replace NaN with None
    df_dues = df_dues.where(pd.notnull(df_dues), None)
    df_dues = df_dues.replace({np.nan: None})

    if len(dues_df) == 0:
      if segment_type == "215":
        # Json con info_legal
        columns_to_info_legal = ["legal_stage", "sub_legal_stage", "lawyer", "court", "file_number", "stage_update_date",
                  "inventory_update_date", "days_per_stage", "date_variation", "legal_process_status",
                  "warranty", "type", "estimated_value", "location", "status", "description"]
        df_dues[columns_to_info_legal] = df_dues[columns_to_info_legal].fillna('')
        df_dues['info_legal'] = df_dues[columns_to_info_legal] \
        .apply(lambda x: x.to_dict(), axis=1)
        # Romove columns
        df_dues = df_dues.drop(columns=columns_to_info_legal)
      self.bulk_create(df_dues, Dues, df_dues.columns)
      return

    # Asignar modelo de Dues
    dues_map = {(dues.client_id, dues.account_code): dues for dues in existing_accounts}
    df_dues['dues_model'] = df_dues.apply(
      lambda row: dues_map.get((row['client_id'], row['account_code'])), axis=1
    )

    # INSERT
    if segment_type == "215":
      # Json con info_legal
      columns_to_info_legal = ["legal_stage", "sub_legal_stage", "lawyer", "court", "file_number", "stage_update_date",
                "inventory_update_date", "days_per_stage", "date_variation", "legal_process_status",
                "warranty", "type", "estimated_value", "location", "status", "description"]
      df_dues[columns_to_info_legal] = df_dues[columns_to_info_legal].fillna('')
      df_dues['info_legal'] = df_dues[columns_to_info_legal] \
      .apply(lambda x: x.to_dict(), axis=1)
      # Romove columns
      df_dues = df_dues.drop(columns=columns_to_info_legal)


    df_dues_ins = df_dues[df_dues['dues_model'].isna()]
    df_dues_ins = df_dues_ins.drop(columns=['dues_model'])
    df_dues_ins = df_dues_ins.where(pd.notnull(df_dues_ins), None)
    df_dues_ins = df_dues_ins.replace({np.nan: None})

    self.bulk_create(df_dues_ins, Dues, df_dues_ins.columns)

    # UPDATE
    df_dues = df_dues.dropna(subset=['dues_model'])
    df_dues_upd = df_dues[df_dues['dues_model'].notna()]
    for idx, row in df_dues_upd.iterrows():
      row.dues_model.initial_balance = row.initial_balance
      row.dues_model.balance_act = row.balance_act
      row.dues_model.inicial_capital = row.inicial_capital
      row.dues_model.capital_act = row.capital_act
      row.dues_model.days_overdue = row.days_overdue
      row.dues_model.segment_id = segment_type
      row.dues_model.updated_at = timezone.now()
      row.dues_model.deleted_at = None
      row.dues_model.punishment_date = row.punishment_date
      # If segment_type is 215 update info_legal
      if segment_type == "215":
        row.dues_model.info_legal = row.info_legal
      else:
        row.dues_model.info_legal = row.dues_model.info_legal

    self.bulk_update(df_dues_upd, Dues, ['days_overdue', 'initial_balance','balance_act','inicial_capital', 'capital_act', 'segment_id', 'punishment_date', 'info_legal', 'updated_at', 'deleted_at'], "dues_model")