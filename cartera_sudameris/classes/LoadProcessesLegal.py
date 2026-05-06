from miosv2_etl.Load import Load
from django.utils import timezone
from cartera_sudameris.models import Clients, ProcessesLegal, Dues, GeneralParameters, GeneralParameterTypes
from django.db.models import Max, Q
import numpy as np
import pandas as pd
import sys
import os
from django.core.files.storage import FileSystemStorage
from datetime import date, timedelta
import calendar

class LoadProcessesLegal(Load):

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

  def _initialize_upload_data(self):
    """Inicializa los datos del upload desde el request"""
    user_id = self.request.POST.get("user_id")
    self.type_id = self.request.POST.get("segment_type")
    self.upload.user_id = user_id

  def _get_general_parameters_type(self):
    """Obtiene el tipo de parámetro general para estados de procesos legales"""
    type_param = GeneralParameterTypes.objects.filter(code='EST_PJ').first()
    if not type_param:
      self._finalize_with_error('Tipo de Parámetro General para Estados de Procesos Legales no encontrado')
      return None
    return GeneralParameters.objects.filter(general_parameter_type_id=type_param.id)

  def _finalize_with_error(self, message):
    """Finaliza el proceso con un mensaje de error"""
    self.upload.observations = message
    self.upload.visibility_error = True
    self.upload.state = "finalizado"
    self.upload.save()
    if not self.errors.empty:
      self.save_error_log(self.errors)

  def _read_and_validate_excel(self):
    """Lee el archivo Excel y valida las columnas obligatorias"""
    df = pd.read_excel(self.upload.file, dtype=str, decimal=",")
    df.columns = df.columns.str.strip()

    req_columns = [
      "IDENTIFICACION", "NOMBRE CLIENTE", "OBLIGACION", "SUBPRODUCTO", "CAPITAL", 
      "DIAS MORA", "CLASIFICACION DIAS", "DIRECCION", "CIUDAD", "DEPARTAMENTO", 
      "NOMBRE CONVENIO", "ESTADO", "ABOGADO"
    ]
    
    # Validar columnas obligatorias
    diff_req = set(req_columns) - set(df.columns.to_list())
    if len(diff_req) > 0:
      raise Exception('Error: Columnas Obligatorias - {}'.format(','.join(list(diff_req))))
    
    # Validar valores nulos
    df_isna = df[df[req_columns].isna().any(axis=1)].copy()
    df = df[df[req_columns].notna().all(axis=1)]
    
    if not df_isna.empty:
      for col in req_columns:
        if col in df_isna.columns:
          df_isna.loc[df_isna[col].isna(), 'error'] = 'CAMPO {} OBLIGATORIO'.format(col)
      df_isna = df_isna.rename(columns={"IDENTIFICACION": "identificacion"})
      self.errors = pd.concat([self.errors, df_isna[['identificacion', 'error']]], ignore_index=True)

    # Limpiar y normalizar datos
    df = df.apply(lambda x: x.str.strip() if x.dtype == "object" else x)
    df['ESTADO'] = df['ESTADO'].str.strip().str.upper()
    df = df.drop_duplicates(subset=["IDENTIFICACION", "OBLIGACION"], keep="first")
    
    return df

  def _validate_and_merge_clients(self, df):
    """Valida y hace merge con la tabla de clientes"""
    clients_list = Clients.objects.filter(identification__in=df['IDENTIFICACION'].unique().tolist()).order_by('identification')
    clients_df = pd.DataFrame(list(clients_list.values('id', 'identification'))) if clients_list.exists() \
                 else pd.DataFrame(columns=['id', 'identification'])
    
    if clients_df.empty:
      self._finalize_with_error('Observacion: No se encontraron clientes asociados a las identificaciones')
      return None

    # Hacer merge
    df = df.merge(clients_df, how="left", left_on="IDENTIFICACION", right_on="identification", indicator=True)
    df.rename(columns={"id": "client_id"}, inplace=True)

    # Registrar errores de clientes no encontrados
    df_not_found = df[df['_merge'] != 'both'].copy()
    if not df_not_found.empty:
      df_not_found['error'] = 'CLIENTE NO ENCONTRADO EN BASE DE DATOS'
      df_not_found = df_not_found.rename(columns={"IDENTIFICACION": "identificacion"})
      self.errors = pd.concat([self.errors, df_not_found[['identificacion', 'error']]], ignore_index=True)

    df = df[df['_merge'] == 'both']
    
    if df.empty:
      self._finalize_with_error('Observacion: Sin registros válidos para procesar')
      return None
    
    return df

  def _validate_and_merge_dues(self, df):
    """Valida y hace merge con la tabla de deudas"""
    dues_list = Dues.objects.filter(account_code__in=df['OBLIGACION'].unique().tolist()).order_by('account_code')
    dues_df = pd.DataFrame(list(dues_list.values('id', 'account_code', 'client_id'))) if dues_list.exists() \
              else pd.DataFrame(columns=['id', 'account_code', 'client_id'])
    
    # Hacer merge
    df = df.merge(dues_df, how="left", left_on="OBLIGACION", right_on="account_code", 
                  suffixes=('', '_due'), indicator='_merge_due')
    df.rename(columns={"id": "due_id"}, inplace=True)

    # Registrar errores de deudas no encontradas
    df_no_due = df[df['_merge_due'] != 'both'].copy()
    if not df_no_due.empty:
      df_no_due['error'] = 'DEUDA NO ENCONTRADA EN BASE DE DATOS PARA LA OBLIGACION'
      df_no_due = df_no_due.rename(columns={"IDENTIFICACION": "identificacion"})
      self.errors = pd.concat([self.errors, df_no_due[['identificacion', 'error']]], ignore_index=True)

    df = df[df['_merge_due'] == 'both']

    # Validar que la deuda corresponda al cliente correcto
    df_wrong_client = df[df['client_id'] != df['client_id_due']].copy()
    if not df_wrong_client.empty:
      df_wrong_client['error'] = 'LA OBLIGACION NO CORRESPONDE AL CLIENTE'
      df_wrong_client = df_wrong_client.rename(columns={"IDENTIFICACION": "identificacion"})
      self.errors = pd.concat([self.errors, df_wrong_client[['identificacion', 'error']]], ignore_index=True)

    df = df[df['client_id'] == df['client_id_due']]

    if df.empty:
      self._finalize_with_error('Observacion: Sin registros válidos para procesar después de validar deudas')
      return None
    
    return df

  def _validate_and_merge_status(self, df, general_params):
    """Valida y hace merge con los estados de GeneralParameters"""
    # Obtener estados desde GeneralParameters
    status_list = GeneralParameters.objects.filter(name__in=df['ESTADO'].unique().tolist()).order_by('name')
    status_df = pd.DataFrame(list(status_list.values('id', 'name'))) if status_list.exists() \
                else pd.DataFrame(columns=['id', 'name'])
    
    # Preparar DataFrame para inserción
    df_processes = df[[
      "client_id", "due_id", "IDENTIFICACION", "NOMBRE CLIENTE", "OBLIGACION", "SUBPRODUCTO", 
      "CAPITAL", "DIAS MORA", "CLASIFICACION DIAS", "DIRECCION", "CIUDAD", "DEPARTAMENTO", 
      "NOMBRE CONVENIO", "ESTADO", "ABOGADO"
    ]].rename(columns={
      "IDENTIFICACION": "identification_number",
      "NOMBRE CLIENTE": "client_name",
      "OBLIGACION": "obligation",
      "SUBPRODUCTO": "subproduct",
      "CAPITAL": "principal_amount",
      "DIAS MORA": "days_past_due",
      "CLASIFICACION DIAS": "classification_days",
      "DIRECCION": "address",
      "CIUDAD": "city",
      "DEPARTAMENTO": "department",
      "NOMBRE CONVENIO": "agreement_name",
      "ESTADO": "status",
      "ABOGADO": "lawyer"
    })

    # Hacer merge para traer status_id
    df_processes = df_processes.merge(status_df, how="left", left_on="status", right_on="name", 
                                       suffixes=('', '_status'), indicator='_merge_status')
    df_processes.rename(columns={"id": "status_id"}, inplace=True)

    # Registrar errores de estados no encontrados
    df_status_not_found = df_processes[df_processes['_merge_status'] != 'both'].copy()
    if not df_status_not_found.empty:
      df_status_not_found['error'] = 'ESTADO "' + df_status_not_found['status'].astype(str) + '" NO ENCONTRADO EN PARAMETROS GENERALES'
      df_status_not_found = df_status_not_found.rename(columns={"identification_number": "identificacion"})
      self.errors = pd.concat([self.errors, df_status_not_found[['identificacion', 'error']]], ignore_index=True)

    df_processes = df_processes[df_processes['_merge_status'] == 'both']
    df_processes = df_processes.drop(columns=['_merge_status', 'name', 'status'])

    if df_processes.empty:
      self._finalize_with_error('Observacion: Sin registros válidos para procesar después de validar estados')
      return None, status_df
    
    return df_processes, status_df

  def _convert_data_types(self, df_processes):
    """Convierte los tipos de datos y reemplaza NaN con None"""
    df_processes["principal_amount"] = pd.to_numeric(df_processes["principal_amount"], errors='coerce')
    df_processes["days_past_due"] = pd.to_numeric(df_processes["days_past_due"], errors='coerce').astype('Int64')
    df_processes["status_id"] = pd.to_numeric(df_processes["status_id"], errors='coerce').astype('Int64')

    # Reemplazar NaN con None
    df_processes["principal_amount"] = df_processes["principal_amount"].replace({np.nan: None})
    df_processes["days_past_due"] = df_processes["days_past_due"].replace({np.nan: None, pd.NA: None})
    df_processes["status_id"] = df_processes["status_id"].replace({np.nan: None, pd.NA: None})
    df_processes["classification_days"] = df_processes["classification_days"].replace({np.nan: None})
    df_processes["address"] = df_processes["address"].replace({np.nan: None})
    df_processes["city"] = df_processes["city"].replace({np.nan: None})
    df_processes["department"] = df_processes["department"].replace({np.nan: None})
    df_processes["agreement_name"] = df_processes["agreement_name"].replace({np.nan: None})
    df_processes["lawyer"] = df_processes["lawyer"].replace({np.nan: None})
    
    return df_processes

  def _validate_status_ids(self, df_processes, status_df, general_params):
    """Valida que los status_id existan en GeneralParameters del tipo correcto"""
    valid_status_ids = status_df['id'].tolist()
    general_params_ids = general_params.values_list('id', flat=True)
    valid_status_ids = [status_id for status_id in valid_status_ids if status_id in general_params_ids]
    
    df_invalid_status = df_processes[~df_processes['status_id'].isin(valid_status_ids)].copy()
    if not df_invalid_status.empty:
      df_invalid_status['error'] = 'STATUS_ID "' + df_invalid_status['status_id'].astype(str) + '" NO ENCONTRADO EN PARAMETROS GENERALES, VALIDAR COLUMNA ESTADO'
      df_invalid_status = df_invalid_status.rename(columns={"identification_number": "identificacion"})
      self.errors = pd.concat([self.errors, df_invalid_status[['identificacion', 'error']]], ignore_index=True)
    
    df_processes = df_processes[df_processes['status_id'].isin(valid_status_ids)]

    if df_processes.empty:
      self._finalize_with_error('Observacion: Sin registros válidos para procesar después de validar status_id')
      return None
    
    return df_processes

  def _separate_new_and_existing(self, df_processes):
    """Separa los registros en nuevos (para insertar) y existentes (para actualizar)"""
    existing_processes = ProcessesLegal.objects.filter(
      identification_number__in=df_processes["identification_number"].values,
      obligation__in=df_processes["obligation"].values
    ).values('id', 'identification_number', 'obligation')

    df_new = df_processes.copy()
    df_existing = pd.DataFrame()

    if existing_processes.exists():
      existing_processes_df = pd.DataFrame(list(existing_processes))
      df_processes['key'] = df_processes['identification_number'] + '_' + df_processes['obligation']
      existing_processes_df['key'] = existing_processes_df['identification_number'] + '_' + existing_processes_df['obligation']

      # Merge para obtener los IDs de los registros existentes
      df_with_ids = df_processes.merge(
        existing_processes_df[['id', 'key']], 
        on='key', 
        how='left',
        suffixes=('', '_existing')
      )

      # Separar en nuevos y existentes
      df_existing = df_with_ids[df_with_ids['id'].notna()].copy()
      df_new = df_with_ids[df_with_ids['id'].isna()].copy()

      # Limpiar columnas auxiliares
      if 'key' in df_new.columns:
        df_new = df_new.drop(columns=['key', 'id'])
      if 'key' in df_existing.columns:
        df_existing = df_existing.drop(columns=['key'])

    return df_new, df_existing

  def process(self):
    """Proceso principal de carga de procesos legales"""
    # 1. Inicializar datos del upload
    self._initialize_upload_data()
    
    # 2. Obtener parámetros generales
    general_params = self._get_general_parameters_type()
    if general_params is None:
      return

    
    # 3. Leer y validar Excel
    df = self._read_and_validate_excel()
    if df is None or df.empty:
      self._finalize_with_error('No hay datos válidos para procesar')
      return
    
    # 4. Validar y hacer merge con clientes
    df = self._validate_and_merge_clients(df)
    if df is None:
      return
    
    # 5. Validar y hacer merge con deudas
    df = self._validate_and_merge_dues(df)
    if df is None:
      return
    
    # 6. Validar y hacer merge con estados
    df_processes, status_df = self._validate_and_merge_status(df, general_params)
    if df_processes is None:
      return
    
    # 7. Convertir tipos de datos
    df_processes = self._convert_data_types(df_processes)
    
    # 8. Validar que los status_id existan en GeneralParameters
    df_processes = self._validate_status_ids(df_processes, status_df, general_params)
    if df_processes is None:
      return
    
    # 9. Renombrar status_id a status y agregar timestamps
    df_processes.rename(columns={"status_id": "status"}, inplace=True)
    df_processes["created_at"] = timezone.now()
    df_processes["updated_at"] = timezone.now()
    df_processes["type_id"] = self.type_id
    
    # 10. Separar registros nuevos y existentes
    df_new, df_existing = self._separate_new_and_existing(df_processes)
    
    # 11. Insertar registros nuevos
    if not df_new.empty:
      self.bulk_create(df_new, ProcessesLegal, df_new.columns)
      print(f"Registros nuevos insertados: {len(df_new)}")
    
    objects_to_update = []
    # 12. Actualizar registros existentes
    if not df_existing.empty:
      # Obtener los objetos existentes para actualizar
      ids_to_update = df_existing['id'].astype(int).tolist()
      existing_objects = ProcessesLegal.objects.filter(id__in=ids_to_update)
      
      # Crear un diccionario para mapear id -> datos actualizados
      update_dict = df_existing.set_index('id').to_dict('index')
      
      # Actualizar los objetos
      for obj in existing_objects:
        data = update_dict.get(obj.id)
        if data:
          obj.client_id = int(data['client_id']) if pd.notna(data['client_id']) else obj.client_id
          obj.due_id = int(data['due_id']) if pd.notna(data['due_id']) else obj.due_id
          obj.identification_number = data['identification_number']
          obj.client_name = data['client_name']
          obj.obligation = data['obligation']
          obj.subproduct = data['subproduct']
          obj.principal_amount = data['principal_amount']
          obj.days_past_due = data['days_past_due']
          obj.classification_days = data['classification_days']
          obj.address = data['address']
          obj.city = data['city']
          obj.department = data['department']
          obj.agreement_name = data['agreement_name']
          
          # Si el status actual es 223 (JUDICIALIZADO), no se permite actualizar el status
          if obj.status != 223:
            obj.status = int(data['status']) if pd.notna(data['status']) else obj.status
          
          obj.lawyer = data['lawyer']
          obj.updated_at = timezone.now()
          obj.type_id = self.type_id
          objects_to_update.append(obj)
      
      # Realizar el bulk_update
      if objects_to_update:
        ProcessesLegal.objects.bulk_update(
          objects_to_update,
          [
            'client_id', 'due_id', 'identification_number', 'client_name', 'obligation',
            'subproduct', 'principal_amount', 'days_past_due', 'classification_days',
            'address', 'city', 'department', 'agreement_name', 'status', 'lawyer',
            'updated_at', 'type_id'
          ],
          batch_size=500
        )
        print(f"Registros actualizados: {len(objects_to_update)}")
    
    # 13. Actualizar judicial_status en Dues para registros con status 223
    due_ids_with_223 = []
    
    # Obtener due_ids de registros nuevos con status 223
    if not df_new.empty:
      df_new_with_223 = df_new[df_new['status'] == 223]
      if not df_new_with_223.empty:
        due_ids_with_223.extend(df_new_with_223['due_id'].dropna().astype(int).tolist())
    
    # Obtener due_ids de registros actualizados con status 223
    if objects_to_update:
      for obj in objects_to_update:
        if obj.status == 223 and obj.due_id:
          due_ids_with_223.append(obj.due_id)
    
    # Actualizar judicial_status en Dues
    if due_ids_with_223:
      due_ids_with_223 = list(set(due_ids_with_223))  # Eliminar duplicados
      dues_to_update = Dues.objects.filter(id__in=due_ids_with_223)
      
      updated_dues = []
      for due in dues_to_update:
        due.judicial_status = 'judicializado'
        due.updated_at = timezone.now()
        updated_dues.append(due)
      
      if updated_dues:
        Dues.objects.bulk_update(updated_dues, ['judicial_status', 'updated_at'], batch_size=500)
        print(f"Deudas actualizadas con judicial_status JUDICIALIZADO: {len(updated_dues)}")
    
    # 14. Guardar errores si existen
    if not self.errors.empty:
      self.save_error_log(self.errors)
    
    print("Proceso Finalizado 👽👽👽")
