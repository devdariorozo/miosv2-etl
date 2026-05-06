from miosv2_etl.Load import Load
from django.utils import timezone
from cartera_popular_castigo.models import Clients, Dues, ListProducts, GeneralParameters, Parameters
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

    ### ~ Leer EXCEL
    df = pd.read_excel(self.upload.file, dtype=str)
    df.columns = df.columns.str.strip()

    ### ~ Validar Columnas Obligatorias
    req_columns = ['MODALIDAD', 'CEDULA', 'NUM_PRODUCTO', 'SALDO_TOTAL', 'SALDO_CAPITAL']
    diff_req = set(req_columns) - set(df.columns.to_list())
    if len(diff_req) > 0:
        raise Exception( 'Error: Columnas Obligatorias - {}'.format(','.join(list(diff_req))))

    ### ~ ERRORS
    df_isna_MODALIDAD = df[df['MODALIDAD'].isna()].copy()
    df_isna_MODALIDAD['error'] = 'CAMPO MODALIDAD OBLIGATORIO'
    df_isna_CEDULA = df[df['CEDULA'].isna()].copy()
    df_isna_CEDULA['error'] = 'CAMPO CEDULA OBLIGATORIO'
    df_isna_NUM_PRODUCTO = df[df['NUM_PRODUCTO'].isna()].copy()
    df_isna_NUM_PRODUCTO['error'] = 'CAMPO NUM_PRODUCTO OBLIGATORIO'
    df_isna_SALDO_TOTAL = df[df['SALDO_TOTAL'].isna()].copy()
    df_isna_SALDO_TOTAL['error'] = 'CAMPO SALDO_TOTAL OBLIGATORIO'
    df_isna_SALDO_CAPITAL = df[df['SALDO_CAPITAL'].isna()].copy()
    df_isna_SALDO_CAPITAL['error'] = 'CAMPO SALDO_CAPITAL OBLIGATORIO'

    ### ~ Asignar ListProducts ID
    list_products = ListProducts.objects.filter(
        code__in=df['NUM_PRODUCTO'].unique()
    )
    products_map = {product.code: product for product in list_products}
    df['num_product_id'] = df['NUM_PRODUCTO'].apply(
        lambda x: products_map.get(int(x)) if pd.notna(x) else None
    )

    df_isna_num_product_id = df[df['num_product_id'].isna()].copy()
    df_isna_num_product_id['error'] = 'EL VALOR DE NUM_PRODUCTO NO EXISTE EN DB'
    df_errors = pd.concat([
      df_isna_MODALIDAD,
      df_isna_CEDULA,
      df_isna_NUM_PRODUCTO,
      df_isna_SALDO_TOTAL,
      df_isna_SALDO_CAPITAL,
      df_isna_num_product_id
    ])
    df_errors['----'] = '==='
    self.save_error_log(df_errors[['----', 'CEDULA', 'NUM_CUENTA', 'NOMBRE', 'error']])
    # Quitar filas que tengan algun valor vacio de las siguientes columnas
    columnas_a_validar = ['MODALIDAD', 'CEDULA', 'NUM_PRODUCTO', 'SALDO_TOTAL', 'SALDO_CAPITAL', 'num_product_id']
    df = df.dropna(subset=columnas_a_validar)
    if len(df) == 0:
      return

    ### ~ Cambiar Nombres De Las Columnas
    new_columns = {
      'CEDULA': 'identification',
      'NOMBRE': 'completed_name',
      'FEC_CUMPLE': 'birthday_date',
      # 'FEC_ULT_CONTACTO_ACT': 'fec_ult_contacto_act',
      'ME_CONTACTO_ACT': 'me_contacto_act',

      'NUM_CUENTA': 'account_code',
      'FEC_PROCESO': 'process_date',
      'MODALIDAD': 'mode',
      'NUM_PRODUCTO': 'num_product_code',
      'FEC_ASIGNACION': 'assigment_date',
      'TIPO_ASIGNACION': 'type_assigment',
      'ESTADO_INICIAL_CARTERA': 'initial_status',
      'FEC_CASTIGO': 'punishment_date',
      'SALDO_TOTAL': 'total_balance',
      'SALDO_CAPITAL': 'capital_balance',
      'FEC_ULT_PAGO': 'date_ult_pay',
      'DIAS_MORA_INICIAL': 'days_overdue_initial',
      'ESTRATEGIA_ACTUAL': 'current_strategy',
      'WAS_IS_FINAL': 'was_is_final',
      'GROUP_ID': 'group_id',
      'PROV_TOTAL_ULT_CIERRE': 'prov_total_ult_cierre',

      'FEC_LIMITE_PAGO': 'paydate_deadline',  # dues
      'TIPO_PRODUCTO': 'type_product',       # dues
      'GAC': 'gac',                          # dues
      'VLR_GAC': 'value_gac',                # dues
      'FECHA_RADICACION': 'filing_date',     # dues
      'NEGOCIADOR': 'negotiator',            # dues
      'FECHA_DECISION': 'decision_date',     # dues
      'DECISION': 'decision',               # dues
      'CAPITAL_RECUPERADO': 'capital_recovered',  # dues
      'ESTADO_FINAL_NEGOCIACION': 'final_status_negotiation',  # dues
      'CAMPAÑA': 'campaign',                 # clients
      'VALOR_PROMESA': 'promise_value',      # dues
      'FEC_ULT_PROMESA': 'date_last_promise',# dues
      'ESTADO_PROMESA': 'status_promise',    # dues
      'EFECTO': 'effect',                    # dues
      'CONTACTO': 'contact',                 # clients
      'DIR_NORMALIZACION': 'normalization_dir',  # clients
      'CLIENTE_UNICO': 'unique_client',      # clients
      'OBLIG_UNICA': 'unique_oblig'          # dues
    }
    df = df.rename(columns=new_columns)
    # Reemplazar NaN por '' (Vacio)
    df = df.fillna('')
    # Format DATEs
    df['birthday_date']         = pd.to_datetime(df['birthday_date']).dt.date
    df['date_last_promise']  = pd.to_datetime(df['date_last_promise']).dt.date
    df['decision_date']  = pd.to_datetime(df['decision_date']).dt.date
    df['filing_date']  = pd.to_datetime(df['filing_date']).dt.date
    df['paydate_deadline']  = pd.to_datetime(df['paydate_deadline']).dt.date
    df['gac'] = pd.to_numeric(df['gac'], errors='coerce').fillna(0).astype(float)
    df['value_gac'] = pd.to_numeric(df['value_gac'], errors='coerce').fillna(0).astype(float)
    df['capital_recovered'] = pd.to_numeric(df['capital_recovered'], errors='coerce').fillna(0).astype(float)
    df['promise_value'] = pd.to_numeric(df['promise_value'], errors='coerce').fillna(0).astype(float)
    df['capital_balance'] = pd.to_numeric(df['capital_balance'], errors='coerce').fillna(0).astype(int)


    ### ~ Calcular Saldo Capital
    parameters = Parameters.objects.filter(type='GAC')
    parameters_map = {param.foreign_value_id: param.default_value for param in parameters}
    df['value_total'] = df.apply(lambda row : self.calcularValueTotal(row, parameters_map), axis=1)

    ### ~ Manage Clients
    self.manage_clients(df)
    self.manage_dues(df)


  def manage_clients(self, df):
    df['created_at'] = timezone.now()
    df['updated_at'] = timezone.now()
    df['active']     = 1
    ### ~ Concatenar Nombre
    # df['completed_name'] = df.apply(lambda row: f"{row['PRIMER_NOMBRE']} {row['SEGUNDO_NOMBRE']} {row['PRIMER_APELLIDO']} {row['SEGUNDO_APELLIDO']}".strip(), axis=1)

    ### ~ Traer Clients de DB
    clientsDB       =  Clients.objects.filter(identification__in = df['identification'].unique().tolist()).values('identification')
    df_clients_db   =  pd.DataFrame(list(clientsDB)) if len(clientsDB) != 0 else pd.DataFrame(columns=["identification"])

    ### ~ Tomar Nuevos Y Antiguos Clients
    df_clients_all  = df_clients_db.merge(df, how="right", indicator=True)
    df_clients_news = df_clients_all[df_clients_all['_merge'] == 'right_only']
    df_clients_olds = df_clients_all[df_clients_all['_merge'] == 'both']
    df_clients_news = df_clients_news.drop(columns=['_merge'])
    df_clients_olds = df_clients_olds.drop(columns=['_merge'])

    ### ~ Update
    clients_list = Clients.objects.filter(identification__in = df['identification'].unique().tolist()).order_by('identification')
    clients_df = pd.DataFrame(list(clients_list.values("identification"))) if len(list(clients_list.values())) > 0 \
                                else pd.DataFrame(columns=["identification"])
    clients_df["clients_model"] = clients_list
    df_update_clients = df_clients_olds.merge(clients_df , how="left")
    df_update_clients = df_update_clients[df_update_clients['clients_model'].notna()]
    df_update_clients = df_update_clients.drop_duplicates(subset=['identification'], keep='first')

    columns_to_update = ['birthday_date', 'completed_name', 'me_contacto_act', 'active']
    for idx,row in df_update_clients.iterrows():
      for column in columns_to_update:
        setattr(row.clients_model, column, row[column])
      row.clients_model.updated_at = timezone.now()

    columns_to_update = columns_to_update + ['updated_at']
    self.bulk_update( df_update_clients, Clients, columns_to_update, "clients_model" )

    ### ~ Insert
    # df_clients_news = df_clients_news[['identification', 'birthday_date', 'completed_name', 'fec_ult_contacto_act', 'me_contacto_act', 'active', 'created_at', 'updated_at']].copy()
    df_clients_news = df_clients_news[['identification','birthday_date','completed_name','me_contacto_act','campaign','contact','normalization_dir','unique_client','active','created_at','updated_at']].copy()
    df_clients_news = df_clients_news.drop_duplicates(subset=['identification'], keep='first')
    self.bulk_create(df_clients_news, Clients, df_clients_news.columns)


  def manage_dues(self, df):
    # Inactivar Duedas que no vienen en el cargue (deleted_at)
    existing_accounts_DB = Dues.objects.select_related('client').exclude(
      client__identification__in=df['identification'].unique().tolist(),
      account_code__in=df['account_code'].unique().tolist(),
    )
    accounts_DB_NO_Cargue = existing_accounts_DB.filter(state=186, deleted_at__isnull=True)
    accounts_DB_NO_Cargue.update(deleted_at=timezone.now())

    ### ~ Dues
    # df_dues = df[['identification', 'account_code', 'process_date', 'mode', 'num_product_id', 'num_product_code', 'assigment_date', 'type_assigment',
    #               'initial_status', 'punishment_date', 'total_balance', 'value_total', 'capital_balance', 'date_ult_pay', 'days_overdue_initial',
    #               'current_strategy', 'was_is_final', 'group_id', 'prov_total_ult_cierre']].copy()
    df_dues = df[['identification', 'account_code', 'process_date', 'mode', 'num_product_id', 'num_product_code', 'assigment_date', 'type_assigment',
              'initial_status', 'punishment_date', 'total_balance', 'value_total', 'capital_balance', 'date_ult_pay', 'days_overdue_initial',
              'current_strategy', 'was_is_final', 'group_id', 'prov_total_ult_cierre',
              'paydate_deadline', 'type_product', 'gac', 'value_gac', 'filing_date', 'negotiator',
              'decision_date', 'decision', 'capital_recovered', 'final_status_negotiation',
              'promise_value', 'date_last_promise', 'status_promise', 'effect', 'unique_oblig']].copy()
    df_dues['created_at']       = timezone.now()
    df_dues['updated_at']       = timezone.now()
    df_dues["state"]            = GeneralParameters.objects.get(id = 186)
    df_dues['process_date']     = pd.to_datetime(df_dues['process_date'], errors='coerce').dt.date
    df_dues['assigment_date']   = pd.to_datetime(df_dues['assigment_date'], errors='coerce').dt.date
    df_dues['punishment_date']  = pd.to_datetime(df_dues['punishment_date'], errors='coerce').dt.date
    df_dues['date_ult_pay']     = pd.to_datetime(df_dues['date_ult_pay'], errors='coerce').dt.date
    df_dues['process_date']     = df_dues['process_date'].replace({pd.NaT: None})
    df_dues['assigment_date']   = df_dues['assigment_date'].replace({pd.NaT: None})
    df_dues['punishment_date']  = df_dues['punishment_date'].replace({pd.NaT: None})
    df_dues['date_ult_pay']     = df_dues['date_ult_pay'].replace({pd.NaT: None})

    # Asignar Cliente
    clients_list = Clients.objects.filter(identification__in = df['identification'].unique().tolist()).order_by('identification')
    clients_df = pd.DataFrame(list(clients_list.values('id', "identification"))) if len(list(clients_list.values())) > 0 \
                                else pd.DataFrame(columns=['id', "identification"])
    df_dues = df_dues.merge(clients_df, how="left", left_on="identification", right_on="identification")
    df_dues.rename(columns={"id": "client_id"}, inplace=True)

    ### Consultar las cuentas existentes
    existing_accounts = Dues.objects.select_related('client').filter(
      client_id__in=df_dues['client_id'],
      account_code__in=df_dues['account_code']
    )
    dues_df = pd.DataFrame(list(existing_accounts)) if existing_accounts.exists() \
        else pd.DataFrame(columns=["client_id", "account_code"])

    df_dues = df_dues.drop(columns=['identification', 'num_product_code'])

    if len(dues_df) == 0:
      # INSERT
      self.bulk_create(df_dues, Dues, df_dues.columns)
      return

    # Asignar modelo de Dues
    dues_map = {(dues.client_id, dues.account_code): dues for dues in existing_accounts}
    df_dues['dues_model'] = df_dues.apply(
      lambda row: dues_map.get((row['client_id'], row['account_code'])), axis=1
    )

    # INSERT
    df_dues_ins = df_dues[df_dues['dues_model'].isna()]
    df_dues_ins = df_dues_ins.drop(columns=['dues_model'])
    self.bulk_create(df_dues_ins, Dues, df_dues_ins.columns)

    # UPDATE
    df_dues = df_dues.dropna(subset=['dues_model'])
    df_dues['state_id'] = df_dues['dues_model'].apply(lambda x: x.state.id)
    df_dues_upd = df_dues[df_dues['state_id'] != 195]
    df_dues_upd = df_dues_upd[df_dues_upd['dues_model'].notna()]
    columns_to_update = ['num_product_id', 'process_date', 'mode', 'assigment_date', 'type_assigment', 'initial_status', 'punishment_date',
                      'total_balance', 'value_total', 'capital_balance', 'date_ult_pay', 'days_overdue_initial', 'current_strategy', 'was_is_final', 'group_id',
                      'prov_total_ult_cierre', 'state']
    for idx,row in df_dues_upd.iterrows():
      for column in columns_to_update:
        setattr(row.dues_model, column, row[column])
      row.dues_model.updated_at = timezone.now()
      row.dues_model.deleted_at = None
      row.dues_model.cancellation_date = None

    columns_to_update = columns_to_update + ['updated_at','deleted_at', 'cancellation_date']
    self.bulk_update( df_dues_upd, Dues, columns_to_update, "dues_model" )


  def calcularValueTotal(self, row, parameters_map):
    gac                 = row['gac']
    capital_balance     = row['capital_balance']

    return round(capital_balance + (capital_balance * gac))