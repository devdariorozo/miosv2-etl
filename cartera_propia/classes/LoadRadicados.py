from miosv2_etl.Load import Load
from django.utils import timezone
import os
import sys
import pandas as pd
from cartera_propia.models import Clients
from cartera_propia.db_selector_middleware import set_db_for_router
import environ

env = environ.Env()
environ.Env.read_env()

class LoadRadicados(Load):
  def load(self):
    try:
      set_db_for_router(self.request.POST.get("cartera"))
      self.process()
      self.upload.state = "finalizado"
      self.upload.updated_at = timezone.now()
      self.upload.save()
    except Exception as e:
      exc_type, exc_obj, exc_tb = sys.exc_info()
      fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
      self.upload.observations = "{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) )[0:240]
      print("{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) ))
      self.upload.visibility_error = True
      self.upload.state = "finalizado"
      self.upload.save()
  def process(self):
    # Columnas obligatorias
    ### ~ Leer EXCEL
    df = pd.read_excel(self.upload.file, dtype=str)
    df.columns = df.columns.str.strip().str.upper()

    ### ~ Validar Columnas Obligatorias
    req_columns = ["CEDULA", "NUMERO RADICADO"]
    diff_req = set(req_columns) - set(df.columns.to_list())
    if len(diff_req) > 0:
        raise Exception( 'Error: Columnas Obligatorias - {}'.format(','.join(list(diff_req))))

    # Limpiar datos
    df['CEDULA'] = df['CEDULA'].str.strip()
    df['NUMERO RADICADO'] = df['NUMERO RADICADO'].str.strip()

    # Validar y eliminar registros con valores vacíos en ambas columnas
    mask_empty = df['CEDULA'].apply(self.is_empty) | df['NUMERO RADICADO'].apply(self.is_empty)
    df = df[~mask_empty].copy()

    # Eliminar clientes duplicados en el archivo, manteniendo el primero
    df = df.drop_duplicates(subset=['CEDULA'], keep='first')
    
    # Convertir CEDULA a entero para comparar con la BD
    df['CEDULA'] = df['CEDULA'].astype('Int64')
    
    # Obtener clientes de la base de datos
    clients_list = pd.DataFrame(Clients.objects.values("identification", "id", "filing_number")).rename(columns={"id": "client_id"})
    clients_list['identification'] = clients_list['identification'].astype('Int64')
    
    # Hacer merge para identificar clientes que existen y los que no
    df = df.merge(clients_list, left_on="CEDULA", right_on="identification", how="left", indicator=True)
    
    # Dataframe de errores: clientes que no existen en la BD
    errors = pd.DataFrame(columns=["CEDULA", "NUMERO RADICADO", "error"])
    errors_not_found = df[df["_merge"] == "left_only"][["CEDULA", "NUMERO RADICADO"]].copy()
    errors_not_found["error"] = "Cliente no existe en la base de datos"
    
    # Clientes que SI existen en la BD
    df_exists = df[df["_merge"] == "both"].copy()
    
    # De los que existen, filtrar solo los que tienen filing_number NULL
    df_to_update = df_exists[df_exists["filing_number"].isna()].copy()
    
    # Clientes que existen pero ya tienen radicado asignado
    errors_already_assigned = df_exists[df_exists["filing_number"].notna()][["CEDULA", "NUMERO RADICADO"]].copy()
    errors_already_assigned["error"] = "Cliente ya tiene numero de radicado asignado"
    
    # Concatenar todos los errores
    errors = pd.concat([errors_not_found, errors_already_assigned], ignore_index=True)
    
    # Guardar archivo de errores si hay registros
    if not errors.empty:
      self.save_error_log(errors)
    
    # Si no hay registros para actualizar, terminar
    if df_to_update.empty:
      self.upload.observations = 'Observacion: No hay registros para actualizar'
      self.upload.visibility_error = True
      self.upload.state = "finalizado"
      self.upload.save()
      print("No hay registros para actualizar 🦖")
      return
    
    # Obtener los modelos de los clientes a actualizar
    clients_to_update = Clients.objects.filter(id__in=df_to_update['client_id'].tolist())
    clients_dict = {client.id: client for client in clients_to_update}
    
    # Actualizar el filing_number en los objetos del modelo
    df_to_update['client_model'] = df_to_update['client_id'].apply(lambda x: clients_dict.get(x))
    df_to_update = df_to_update.apply(self.update_filing_number, axis=1)
    df_to_update['updated_at'] = timezone.now()
    
    # Realizar bulk update
    self.bulk_update(
        df_to_update,
        Clients,
        ['filing_number', 'updated_at'],
        'client_model'
    )
    
    print(f"Se actualizaron {len(df_to_update)} clientes con número de radicado 🦖")
  
  def update_filing_number(self, row: pd.Series) -> pd.Series:
    """Actualiza el filing_number en el objeto del cliente

    Args:
        row: Serie de pandas con la información del cliente
    
    Returns:
        Serie de pandas con el modelo actualizado
    """
    if row['client_model'] is not None:
        row['client_model'].filing_number = row['NUMERO RADICADO']
        row['client_model'].updated_at = timezone.now()
    return row
  
  def is_empty(self, value):
    """Verifica si un valor está vacío o no
    
    Args:
        value: Valor a verificar
    
    Returns:
        True si está vacío, False en caso contrario
    """
    if pd.isna(value):
        return True
    try:
        return str(value).strip() == "" or str(value).strip().lower() == "nan"
    except Exception:
        return True