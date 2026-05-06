from miosv2_etl.Load import Load
from django.utils import timezone
import os
import sys
import pandas as pd
from cartera_propia.models import Clients,ProceduralReviews,GeneralParameters
from cartera_propia.db_selector_middleware import set_db_for_router

import environ

env = environ.Env()
environ.Env.read_env()

class LoadProceduralReview(Load):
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
    req_columns = ['Documento de identidad','Obligación','Ciudad','Ubicación','Estado de cesión','Lugar de revisión',
                    'Estado del proceso','Detalle del proceso']
    df_excel    = pd.read_excel(self.upload.file)
    
    diff_req    = set(req_columns) - set(df_excel.columns.to_list())

    errors      = pd.DataFrame(columns=["Documento de identidad", "Obligación", "error"])
    
    # Error si faltan columnas obligatorias
    if len(diff_req) > 0:
      errors["error"] = "Missing columns {}".format( ",".join(list(diff_req)) )
      self.save_error_log(errors)
      raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )

    #Limpieza de campos
    str_columns = ['Documento de identidad','Obligación','Número de juzgado','Ciudad','Ubicación','Estado de cesión',
                    'Lugar de revisión', 'Número del proceso','Estado del proceso','Detalle del proceso','Confirmación de la cesión']

    for column in str_columns:
      df_excel[column] = df_excel[column].astype(str).str.strip()

    # Validar datos obligatorios en cada fila
    mask_invalid = df_excel[req_columns].applymap(self.is_empty).any(axis=1)

    # Extraemos errores directamente desde las filas inválidas
    errors_invalid = df_excel[mask_invalid].copy()
    errors_invalid["error"] = errors_invalid[req_columns].apply(
      lambda row: "Falta campo obligatorio: " + ", ".join([col for col in req_columns if self.is_empty(row[col])]),
      axis=1
    )
    errors_invalid = errors_invalid[["Documento de identidad", "Obligación", "error"]]

    # Filtramos los válidos
    df_excel = df_excel[~mask_invalid].copy()

    # Se convierte la columna Ciudad a mayúsculas
    df_excel['Ciudad'] = df_excel['Ciudad'].str.upper()

    # Se crea archivo de errores con las ciudades que no cumplen con el formato
    errors_city = df_excel[~df_excel['Ciudad'].str.match(r'^[A-ZÁÉÍÓÚÑÜ ]')][["Documento de identidad", "Obligación"]].copy()
    errors_city["error"] = "Verificar campo ciudad, solo se permiten letras"

    # Se eliminan los registros que no cumplen con el formato de la ciudad
    df_excel = df_excel[df_excel['Ciudad'].str.match(r'^[A-ZÁÉÍÓÚÑÜ ]')]

    # Eliminación de duplicados, manteniendo el último registro 
    df_excel = df_excel.drop_duplicates(subset=['Documento de identidad', 'Número de juzgado'], keep='last')

    df_excel['Documento de identidad'] = df_excel['Documento de identidad'].astype('Int64')
    df_excel['Número del proceso'] = df_excel['Número del proceso'].astype('Int64')
    
    #Clients
    clients_list                    = pd.DataFrame(Clients.objects.values("identification","id").order_by('id')).rename(columns = {"id":"client_id"})
    clients_list['identification']  = clients_list['identification'].astype('Int64')

    df_excel = df_excel.merge(clients_list, left_on="Documento de identidad", right_on="identification", how="left", indicator=True)
    
    # Error si no existe el cliente
    errors_client = df_excel[df_excel["_merge"] == "left_only"]
    errors_client = errors_client[["Documento de identidad", "Obligación"]].copy()
    errors_client["error"] = "Cliente no existe"

    # Quitamos los registros donde el cliente no existe
    df_excel = df_excel[df_excel["_merge"] != "left_only"]
    
    df_excel = df_excel.drop(columns=["_merge"])

    # Obtenemos la información de los campos a validar
    data_value = pd.DataFrame(
      GeneralParameters.objects.filter(general_parameter_type_id__in=[35, 40])
      .values("id", "name", "general_parameter_type_id")
      .order_by('general_parameter_type_id')
    )

    # Separamos los estados de cesión y proceso
    state_process = data_value[data_value["general_parameter_type_id"] == 40]
    assignment_status = data_value[data_value["general_parameter_type_id"] == 35]

    # Validar los estados de cesión y proceso en el DataFrame
    df_excel['state_valid'] = df_excel['Estado del proceso'].isin(state_process['name'])
    df_excel['assignment_valid'] = df_excel['Estado de cesión'].isin(assignment_status['name'])

    # Almacenamos los valores inválidos
    errors_assignment = df_excel[~df_excel['assignment_valid']][["Documento de identidad", "Obligación"]].copy()
    errors_state = df_excel[~df_excel['state_valid']][["Documento de identidad", "Obligación"]].copy()

    # Quitamos los registros inválidos
    df_excel = df_excel[df_excel['assignment_valid'] & df_excel['state_valid']]

    errors_assignment["error"] = "Estado de cesión no coincide"
    errors_state["error"] = "Estado del proceso no coincide"

    # Concatenamos los errores
    errors = pd.concat([errors_assignment, errors_state, errors_client, errors_city, errors_invalid], ignore_index=True)

    # Quitamos columnas innecesarias
    df_excel = df_excel.drop(columns=["state_valid", "assignment_valid"])

    #Procedural reviews
    proc_list             = ProceduralReviews.objects.all().order_by('id')
    proc_df               = pd.DataFrame(list(proc_list.values("client_id","id","process_number"))) if len(list(proc_list.values())) > 0 \
                                else pd.DataFrame(columns=["id","client_id","process_number"])
    proc_df["proc_model"] = proc_list
    
    # Guardar errores si existen
    if not errors.empty:
      self.save_error_log(errors)
    
    # Renombramos las columnas para que coincidan con los nombres de los campos en el modelo ProceduralReviews
    df_excel.rename(columns={
      "Documento de identidad": "identification",
      "Obligación": "Obligation",
      "Ciudad": "city",
      "Ubicación": "location",
      "Estado de cesión": "assignment_status",
      "Lugar de revisión": "where_it_is_reviewed",
      "Estado del proceso": "state_process",
      "Detalle del proceso": "process_detail",
      "Número de juzgado": "court_number",
      "Número del proceso": "process_number",
      "Confirmación de la cesión": "assignment_confirmation"
    }, inplace=True)

    df_excel = df_excel.merge(proc_df, how="left", left_on="client_id", right_on="client_id").rename(columns={"id": "proc_id"})

    # Obtenemos los registros a insertar
    procedural_insert = df_excel[df_excel["proc_id"].isnull()].copy()
    
    # Registros con proc_id y process_number iguales => se deben actualizar
    df_excel["process_number_x"] = df_excel["process_number_x"].astype(str)
    df_excel["process_number_y"] = df_excel["process_number_y"].astype(str)

    procedural_update = df_excel[
        (df_excel["proc_id"].notnull()) &
        (df_excel["process_number_x"] == df_excel["process_number_y"])
    ].copy()

    # Filtrar registros con proc_id pero process_number diferente => se deben insertar
    different_process = df_excel[
        (df_excel["proc_id"].notnull()) & 
        (df_excel["process_number_x"] != df_excel["process_number_y"])
    ].copy()

    # Validar si el process_number ya existe en la base de datos para el cliente
    existing_process_numbers = set(proc_df[["client_id", "process_number"]].apply(tuple, axis=1))

    # Filtrar registros que ya existen en la base de datos
    different_process = different_process[
        ~different_process[["client_id", "process_number_x"]].apply(tuple, axis=1).isin(existing_process_numbers)
    ]

    # Sumamos a procedural_insert los de procesos diferentes
    procedural_insert = pd.concat([procedural_insert, different_process], ignore_index=True)

    procedural_insert["campaign_id"] = 1
    procedural_insert["user_id"] = 1
    procedural_insert["created_at"] = timezone.now()
    procedural_insert["updated_at"] = timezone.now()
    
    procedural_insert = procedural_insert.rename(columns={"process_number_x": "process_number"})
    procedural_insert = procedural_insert.drop(columns=["proc_id", "proc_model", "process_number_y"])

    # Realizamos la inserción masiva de los registros nuevos
    self.bulk_create(procedural_insert, ProceduralReviews, procedural_insert.columns)
    
    procedural_update = procedural_update.drop(columns=["process_number_y", "proc_id"])
    procedural_update = procedural_update.rename(columns={"process_number_x": "process_number"})

    procedural_update = procedural_update.apply(self.modif_procedural_reviews, axis=1)
    procedural_update["updated_at"] = timezone.now()

    self.bulk_update(
        procedural_update,
        ProceduralReviews,
        list(procedural_update.drop("proc_model",axis=1).columns),
        "proc_model"
    )
    
  def modif_procedural_reviews(self , c:pd.Series) ->pd.Series:
    """ 
    Update the client object with dataframe info

    Args:
        c (_type_): client model

    Returns:
        _type_: Modified client model
    """
    c.proc_model.court_number            = c["court_number"]
    c.proc_model.city                    = c["city"]
    c.proc_model.location                = c["location"]
    c.proc_model.assignment_status       = c["assignment_status"]
    c.proc_model.where_it_is_reviewed    = c["where_it_is_reviewed"]
    c.proc_model.process_number          = c["process_number"]
    c.proc_model.state_process           = c["state_process"]
    c.proc_model.process_detail          = c["process_detail"]
    c.proc_model.assignment_confirmation = c["assignment_confirmation"]
    c.proc_model.Obligation              = c["Obligation"]
    c.proc_model.updated_at              = timezone.now()
    
    return c

  def is_empty(self, value):
    """ Check if a value is empty or not
    Args:
        value (_type_): Value to check"""
    if pd.isna(value):
      return True
    try:
      return str(value).strip() == "" or str(value).strip().lower() == "nan"
    except Exception:
      return True