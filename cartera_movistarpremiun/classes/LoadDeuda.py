from miosv2_etl.Load import Load
from django.utils import timezone
from cartera_movistarpremiun.models import Clients, Dues, Invoices, Addresses
import numpy as np
import pandas as pd
import sys
import os
import math
from django.core.files.storage import FileSystemStorage
from datetime import date, timedelta
import calendar

# import environ

# env = environ.Env()
# environ.Env.read_env()

class LoadDeuda(Load):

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
      df = pd.read_csv( self.upload.file , sep="|" , dtype=str , encoding='utf-8' , on_bad_lines="skip", header=None)
    except UnicodeDecodeError:
      try:
        df = pd.read_csv( self.upload.file , sep="|" , dtype=str , encoding='latin1' , on_bad_lines="skip", header=None)
      except UnicodeDecodeError:
        df = pd.read_csv( self.upload.file , sep="|" , dtype=str , encoding='ISO-8859-1' , on_bad_lines="skip", header=None)

    columns_df = ['COD_CLIENTE', 'COD_CUENTA', 'COD_CLIENTE_SF', 'CLIENTE', 'TIPO_DOC_IDENT', 'NRO_DOC_IDENT', 'COD_DEUDA',
      'COD_EMPRESA', 'COD_SISTEMA', 'SISTEMA', 'DOC_FISCAL_ID', 'TIPO_DOC_FISCAL', 'NRO_DOC_FISCAL', 'FECHA_DEUDA', 'FECHA_CREACION',
      'FECHA_EMISION', 'ANIO_MES_EMI', 'NUM_MES_EMI', 'ANIO_EMI', 'FECHA_VENCIMIENTO', 'ANIO_MES_VEN', 'NUM_MES_VEN', 'ANIO_VEN', 'DIAS_ATRASO', 
      'RANGO_MORA', 'RANGO_DEUDA', 'PRIORIDAD_ATENCION', 'MONEDA', 'MONTO_FACTURADO', 'MONTO_AJUSTADO', 'MONTO_PAGADO', 'MONTO_RECLAMADO', 
      'MONTO_SALDO', 'MONTO_EXIGIBLE', 'GRUPO_CARGO', 'CANTIDAD_SERVICIOS', 'VACIO', 'TIPO_SERVICIO', 'NUMEROSERVICIO', 'ESTADO_SERVICIO', 
      'VACIO1', 'VACIO2', 'VALORFIJODEB2B', 'SEGMENTO_PAIS', 'SEGMENTO', 'SUB_SEGMENTO', 'VACIO3', 'VACIO4', 'ESTADO_AFILIACION_RD',
      'FECHA_AFILIACION_RD', 'COB_SUPERVISOR', 'COB_COORDINADOR', 'COB_GESTOR', 'COB_LIDER', 'EJECUTIVO_COMERCIAL', 'ESTADO_AFILIACION_DEBITO',
      'CAMPAÑA', 'INTOCABLE', 'SCORE_ID', 'SCORE_CONVERGENTE', 'COD_SERVICIO', 'TIPO_DOCUMENTO', 'GRUPO', 'TIPO_CLIENTE', 'DES_MOTIVO_DETA',
      'DES_MOTIVO_COFA', 'NOM_DIRECCION', 'DEPARTAMENTO', 'PROVINCIA', 'DISTRITO', 'ID_GESTION', 'NCPA_DOCU_FUEN', 'NCPA_COD_SERI_FUEN',
      'NCPA_NUM_DOC_FUEN', 'NCPA_CARGO', 'NCPA_ABONO', 'NCPA_TIP_SERV', 'NCPA_DES_TIP_SERV', 'NCPA_DES_AGRU_COBR', 'NCPA_ESTADO_DOCUMENTO',
      'FLAG_SALDO_FAVOR', 'FAMILIA', 'TIPO', 'LOB', 'CLUSTER', 'SERVICIO', 'IND_DOCU_DETR', 'MON_TOTA_DETR_SOLE', 'MON_TOTA_DETR_DOLA', 
      'PRODUCTO_ID', 'PRODUCTO_NOMBRE', 'LINK', 'CONCA', 'dias_m']
    df.columns = columns_df

    df_errors_luna = df[df['COD_CLIENTE'].isna()]
    df_errors_idt = df[df['NRO_DOC_IDENT'].isna()]
    df_errors_deuda = df[df['COD_DEUDA'].isna()]
    df_errors = pd.concat([df_errors_luna, df_errors_idt, df_errors_deuda])
    df_errors['error'] = 'Faltan campos obligatorios'
    self.save_error_log(df_errors[['COD_CUENTA', 'COD_CLIENTE', 'COD_DEUDA', 'NRO_DOC_IDENT', 'error']])

    df = df[df['COD_CUENTA'] != '0']
    df = df[df['COD_CLIENTE'].notna()]
    df = df[df['NRO_DOC_IDENT'].notna()]
    df = df[df['COD_DEUDA'].notna()]

    df['MONTO_EXIGIBLE'] = df['MONTO_EXIGIBLE'].replace(np.nan, 0)
    df = df.applymap(lambda x: None if pd.isna(x) else x)

    df_clients = df[['COD_CLIENTE', 'COD_CUENTA', 'COD_CLIENTE_SF', 'CLIENTE', 'TIPO_DOC_IDENT', 'NRO_DOC_IDENT']]
    nuevas_columns_clients = {
      'COD_CLIENTE': 'cod_client',
      'COD_CUENTA': 'account_code',
      'COD_CLIENTE_SF': 'cod_client_sf',
      'CLIENTE': 'client',
      'TIPO_DOC_IDENT': 'type_identification',
      'NRO_DOC_IDENT': 'identification',
    }
    nuevas_columns_dues = {
      'COD_SISTEMA': 'system',
      'TIPO_SERVICIO': 'type_service',
      'NUMEROSERVICIO': 'service_number',
      'ESTADO_SERVICIO': 'service_state',
      'CAMPAÑA': 'campaign',
      'COD_SERVICIO': 'service_code',
      'CLUSTER': 'cluster',
      'CONCA': 'conca',
      'FECHA_VENCIMIENTO': 'account_date',
    }
    nuevas_columns_adr = {
      'NOM_DIRECCION': 'address',
      'DEPARTAMENTO': 'department',
      'PROVINCIA': 'city',
      'DISTRITO': 'district',
    }
    nuevas_columns_invoices = {
      'COD_DEUDA': 'debt_code',
      'DOC_FISCAL_ID': 'doc_fiscal_id',
      'TIPO_DOC_FISCAL': 'type_doc_fiscal',
      'NRO_DOC_FISCAL': 'num_doc_fiscal',
      'FECHA_DEUDA': 'debt_date',
      'FECHA_CREACION': 'creation_date',
      'FECHA_EMISION': 'broadcast_date',
      'MONEDA': 'currency',
      'MONTO_FACTURADO': 'amount_invoiced',
      'MONTO_AJUSTADO': 'amount_adjusted',
      'MONTO_PAGADO': 'amount_paid',
      'MONTO_RECLAMADO': 'amount_reclaimed',
      'MONTO_SALDO': 'amount_balance',
      'MONTO_EXIGIBLE': 'amount_required',
      'GRUPO_CARGO': 'cargo_group',
      'LINK': 'link',
    }
    df_clients = df_clients.rename(columns=nuevas_columns_clients)
    df = df.rename(columns=nuevas_columns_clients)
    df = df.rename(columns=nuevas_columns_dues)
    df = df.rename(columns=nuevas_columns_adr)
    df = df.rename(columns=nuevas_columns_invoices)
    df['cod_luna'] = df['identification'].copy()
    df['due_date'] = df['account_date'].copy()


    # Tomar CodCuenta con valores NULL y los que van bien
    df_with_na = df.copy()
    df_with_na = df_with_na[df_with_na['account_code'].isna()]
    df_with_na['account_code'] = df_with_na['cod_client'].copy()
    df = df[df['account_code'].notnull()]
    df = pd.concat([df, df_with_na], ignore_index=True)

    dues_with_clients = Dues.objects.select_related('client')
    data = dues_with_clients.values('client__cod_luna', 'account_code')
    df_cod_client_account = pd.DataFrame(list(data))
    df_cod_client_account = df_cod_client_account.rename(columns={'client__cod_luna': 'cod_luna'})
    df_cod_client_account['account_code'] = df_cod_client_account['account_code'].astype(str)
    df_cod_client_account['cod_luna'] = df_cod_client_account['cod_luna'].astype(str)


    # * Quitar del DF los que ya estan en DB
    df['account_code'] = df['account_code'].astype(str)
    df['cod_luna'] = df['cod_luna'].astype(str)
    df_clients_merge = df.merge(df_cod_client_account, how="left", indicator=True)
    # df_clients_to_error = df_clients_merge[df_clients_merge['_merge'] != 'both']
    # df_clients_to_error = df_clients_to_error.drop(columns=['_merge'])

    # df_clients_to_error['error'] = 'No tiene Asignacion'
    # self.save_error_log(df_clients_to_error[['cod_luna', 'account_code', 'error']])

    # ~ Clients y Dues a actualizar
    df_clients_dues_update = df_clients_merge[df_clients_merge['_merge'] == 'both']

    clients_list = Clients.objects.all().order_by('cod_luna')
    clients_df = pd.DataFrame(list(clients_list.values("cod_luna"))) if len(list(clients_list.values())) > 0 \
                                else pd.DataFrame(columns=["cod_luna"])
    clients_df["clients_model"] = clients_list
    clients_df['cod_luna'] = clients_df['cod_luna'].astype(str)
    df_clients_dues_update = df_clients_dues_update.merge(clients_df , how="left")
    df_clients_dues_update = df_clients_dues_update[df_clients_dues_update['clients_model'].notna()]


    # * Update
    columns_to_update = ['cod_client_sf', 'client', 'type_identification', 'identification']
    for idx,cli in df_clients_dues_update.iterrows():
      for column in columns_to_update:
        setattr(cli.clients_model, column, cli[column])
      cli.clients_model.updated_at = timezone.now()
      cli.clients_model.deleted_at = None

    df_clients_update = df_clients_dues_update.drop_duplicates(subset=['cod_luna'], keep='first')
    self.bulk_update(
      df_clients_update,
      Clients,
      columns_to_update + ['updated_at', 'deleted_at'],
      "clients_model"
    )


    ### * Insert Addresses
    df_addresses = df_clients_update.copy()
    if '_merge' in df_addresses.columns:
      df_addresses.drop(columns=['_merge'], inplace=True)
    df_addresses = df_addresses[['address', 'department', 'city', 'district', 'cod_luna']]
    df_addresses['cod_luna'] = df_addresses['cod_luna'].astype(str)

    # Asignar ID de CLients
    clients_DB = pd.DataFrame(Clients.objects.values('cod_luna', 'id'))
    clients_DB['cod_luna'] = clients_DB['cod_luna'].astype(str)
    df_addresses = df_addresses.merge(clients_DB, how="left", indicator=True)
    
    df_addresses = df_addresses.drop_duplicates(subset=['cod_luna'], keep='first')
    df_addresses = df_addresses[['address', 'department', 'city', 'district', 'id']]
    df_addresses = df_addresses.rename(columns={'id': 'client_id'})

    # Validar si ya hay direccion en DB
    addresses_DB = Addresses.objects.all().order_by('client_id')
    adrs_df = pd.DataFrame(list(addresses_DB.values("client_id"))) if len(list(addresses_DB.values())) > 0 \
                                else pd.DataFrame(columns=["client_id"])
    adrs_df["adrs_model"] = addresses_DB
    adrs_df['client_id'] = adrs_df['client_id'].astype(int)
    df_addresses = df_addresses.merge(adrs_df , how="left")

    df_addresses_insert = df_addresses[df_addresses['adrs_model'].isna()]
    df_addresses_insert = df_addresses_insert.drop(columns=['adrs_model'])
    df_addresses_insert = df_addresses_insert.drop_duplicates(subset=['client_id'], keep='first')
    df_addresses_insert['created_at'] = timezone.now()
    df_addresses_insert['updated_at'] = timezone.now()
    df_addresses_insert = df_addresses_insert[df_addresses_insert['client_id'].notna()]
    self.bulk_create(df_addresses_insert, Addresses, df_addresses_insert.columns)

    df_addresses_update = df_addresses[df_addresses['adrs_model'].notna()]
    # * Update
    columns_to_update = ['address', 'department', 'city', 'district', 'client_id']
    for idx,row in df_addresses_update.iterrows():
      for column in columns_to_update:
        setattr(row.adrs_model, column, row[column])
      row.adrs_model.updated_at = timezone.now()

    self.bulk_update(
      df_addresses_update,
      Addresses,
      columns_to_update + ['updated_at'],
      "adrs_model"
    )


    ### ~ DUES
    df_dues = df_clients_dues_update.copy()
    if '_merge' in df_dues.columns:
      df_dues.drop(columns=['_merge'], inplace=True)
    df_dues = df_dues[['account_code', 'system', 'type_service', 'service_number', 'service_state', 'campaign', 'service_code',
                  'cluster', 'conca', 'account_date',]]

    # ~ Asignar dues_model
    dues_list = Dues.objects.all().order_by('account_code')
    dues_df = pd.DataFrame(list(dues_list.values("account_code"))) if len(list(dues_list.values())) > 0 \
                                else pd.DataFrame(columns=["account_code"])
    dues_df["dues_model"] = dues_list
    dues_df['account_code'] = dues_df['account_code'].astype(str)
    df_dues = df_dues.merge(dues_df , how="left")
    df_dues = df_dues[df_dues['dues_model'].notna()]

    # * Update Dues deleted_at y actualizar los que vienen en el cargue
    Dues.objects.exclude(account_code__in = df_dues["account_code"].to_list()).update(deleted_at = timezone.now())

    columns_to_update = ['system', 'type_service', 'service_number', 'service_state', 'campaign', 'cluster', 'conca', 'account_date']
    for idx,due in df_dues.iterrows():
      for column in columns_to_update:
        setattr(due.dues_model, column, due[column])
      due.dues_model.updated_at = timezone.now()
      due.dues_model.deleted_at = None

    df_dues = df_dues.drop_duplicates(subset=['account_code'], keep='first')
    self.bulk_update(
      df_dues,
      Dues,
      columns_to_update + ['updated_at', 'deleted_at'],
      "dues_model"
    )


    ### ~ INVOICES
    df_invoices = df_clients_dues_update.copy()
    if '_merge' in df_invoices.columns:
      df_invoices.drop(columns=['_merge'], inplace=True)
    df_invoices = df_invoices[['account_code', 'debt_code', 'doc_fiscal_id', 'type_doc_fiscal', 'num_doc_fiscal',
                  'debt_date', 'creation_date', 'broadcast_date', 'due_date', 'currency', 'amount_invoiced', 'amount_adjusted',
                  'amount_paid', 'amount_reclaimed', 'amount_balance', 'amount_required', 'cargo_group', 'link']]

    # ~ Pasar Datos NaT a None, da error con los NaT
    df_invoices.replace({pd.NaT: None}, inplace=True)
    df_invoices['link'] = df_invoices['link'].fillna('')

    # Traer ID de Dues para el due_id de invoice
    dues_qry = Dues.objects.values("account_code", "id")
    dues_DB = pd.DataFrame(dues_qry) if dues_qry.count() > 0 else  pd.DataFrame( columns = ["account_code","id"])


    invoices_DB = pd.DataFrame(Invoices.objects.values("debt_code"))
    if len(invoices_DB) != 0:
      df_invoices = df_invoices.merge(invoices_DB, how="left", indicator=True)
      df_invoices_insert = df_invoices[df_invoices['_merge'] != 'both']
      df_invoices_update = df_invoices[df_invoices['_merge'] == 'both']
      df_invoices_insert = df_invoices_insert.drop(columns=['_merge'])
      df_invoices_update = df_invoices_update.drop(columns=['_merge'])
    else:
      df_invoices_insert = df_invoices.copy()

    # * Insert
    # ~ Asignar due_id de - FOREIGN KEY
    dues_DB['account_code'] = dues_DB['account_code'].astype(str)
    df_invoices_insert['account_code'] = df_invoices_insert['account_code'].astype(str)
    df_invoices_insert['due_id'] = df_invoices_insert['account_code'].map(dues_DB.set_index('account_code')['id'])
    df_invoices_insert = df_invoices_insert[df_invoices_insert['due_id'].notna()]
    df_invoices_insert['due_id'] = df_invoices_insert['due_id'].astype(int)

    df_invoices_insert['created_at'] = timezone.now()
    df_invoices_insert['updated_at'] = timezone.now()
    df_invoices_insert = df_invoices_insert.drop(columns=['account_code'])

    df_invoices_insert = df_invoices_insert.drop_duplicates(subset=['debt_code'], keep='first')
    self.bulk_create(df_invoices_insert, Invoices, df_invoices_insert.columns)

    if len(invoices_DB) != 0:
      # * Update
      # invoices_DB = pd.DataFrame(Invoices.objects.values("debt_code"))
      df_invoices_update = invoices_DB.merge(df_invoices_update, how="left", indicator=True)
      df_invoices_update = df_invoices_update[['debt_code', '_merge']]

      df_invoices_update_data = df_invoices_update[df_invoices_update['_merge'] == 'both']
      df_invoices_update_data = df_invoices_update_data.drop(columns=['_merge'])
      df_invoices_update_deleted_at = df_invoices_update[df_invoices_update['_merge'] != 'both']
      df_invoices_update_deleted_at = df_invoices_update_deleted_at.drop(columns=['_merge'])

      # ~ Update Data
      df_invoices = df_invoices.drop(columns=['_merge']) if '_merge' in df_invoices.columns else df_invoices
      df_invoices_update_data = df_invoices.merge(df_invoices_update_data, on='debt_code', how="left", indicator=True)
      df_invoices_update_data = df_invoices_update_data[df_invoices_update_data['_merge'] == 'both']
      df_invoices_update_data = df_invoices_update_data.drop(columns=['_merge'])


      invoices_list = Invoices.objects.all().order_by('debt_code')
      invoices_df = pd.DataFrame(list(invoices_list.values("debt_code"))) if len(list(invoices_list.values())) > 0 \
                                  else pd.DataFrame(columns=["debt_code"])
      invoices_df["invoices_model"] = invoices_list
      df_invoices_update_data = df_invoices_update_data.merge(invoices_df , how="left")
      df_invoices_update_data = df_invoices_update_data[df_invoices_update_data['invoices_model'].notna()]

      columns_to_update = df_invoices_update_data.columns.to_list()
      columns_to_update.remove('account_code')
      columns_to_update.remove('invoices_model')
      valores_a_eliminar = ['cargo_group', 'currency', 'debt_date', 'creation_date', 'broadcast_date', 'debt_code']
      columns_to_update = [x for x in columns_to_update if x not in valores_a_eliminar]
      df_invoices_update_data = df_invoices_update_data.drop_duplicates(subset=['account_code', 'debt_code'], keep='last')
      for idx,row in df_invoices_update_data.iterrows():
        for column in columns_to_update:
          setattr(row.invoices_model, column, row[column])
        row.invoices_model.updated_at = timezone.now()
        row.invoices_model.deleted_at = None
        
      columns_to_update = columns_to_update + ['updated_at', 'deleted_at']
      self.bulk_update(
        df_invoices_update_data,
        Invoices,
        columns_to_update,
        "invoices_model"
      )
      # ~ Update DeletedAt
      invoices_update_deleted = df_invoices_update_deleted_at['debt_code'].to_list()
      if len(invoices_update_deleted) > 0:
        chunk = math.ceil(len(invoices_update_deleted))
        for x in range(0,chunk , 100000):
          Invoices.objects \
          .filter(debt_code__in = invoices_update_deleted[x:x+100000], deleted_at__isnull=True) \
          .update(updated_at = timezone.now(), deleted_at = timezone.now())

    ### * Update due balance
    # Asignar due_id a cada invoice
    if len(invoices_DB) != 0:
      df_invoices_update_data['account_code'] = df_invoices_update_data['account_code'].astype(str)
      df_invoices_update_data['due_id'] = df_invoices_update_data['account_code'].map(dues_DB.set_index('account_code')['id'])
      df_invoices_update_data = df_invoices_update_data[df_invoices_update_data['due_id'].notna()]
      df_invoices_update_data['due_id'] = df_invoices_update_data['due_id'].astype(int)
    else:
      df_invoices_update_data = df_invoices_insert.iloc[0:0]

    df_concatenated = pd.concat([df_invoices_insert, df_invoices_update_data], ignore_index=True)
    df_to_balance = df_concatenated[['due_id', 'amount_required']]
    df_to_balance = df_to_balance.drop_duplicates(subset=['due_id'], keep='first')

    # Traer de DB el amount_required para calcular el balance
    inv_qry = Invoices.objects.filter(due_id__in=df_to_balance['due_id'].to_list(), deleted_at__isnull=True).values('due_id', 'amount_required')
    invoices_DB_to_balanceDue = pd.DataFrame(inv_qry) if inv_qry.count() > 0 else pd.DataFrame( columns = ['due_id', 'amount_required'])

    invoices_DB_to_balanceDue["amount_required"] = pd.to_numeric(invoices_DB_to_balanceDue["amount_required"])
    balance   = invoices_DB_to_balanceDue.groupby(['due_id'])["amount_required"].sum().reset_index()

    # Traer model para hacer el Update de balance (Dues)
    dues_list = Dues.objects.all().order_by('id')
    dues_df = pd.DataFrame(list(dues_list.values("id"))) if len(list(dues_list.values())) > 0 \
                                else pd.DataFrame(columns=["id"])
    dues_df["dues_model"] = dues_list
    dues_df['id'] = dues_df['id'].astype(int)
    balance = balance.rename(columns={'due_id': 'id'})
    balance['id'] = balance['id'].astype(int)
    balance = balance.merge(dues_df , how="left")
    balance = balance[balance['dues_model'].notna()]

    for idx,row in balance.iterrows():
      row.dues_model.balance = row.amount_required

    self.bulk_update(
      balance,
      Dues,
      ["balance"],
      "dues_model"
    )
