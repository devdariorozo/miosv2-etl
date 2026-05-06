from miosv2_etl.Load import Load
from django.utils import timezone
from cartera_sudameris.models import Clients, Dues, DocumentaProcesses, TypificationActions, TypificationConsequences, TypificationContacts, Managements
from django.db.models import Max, Q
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

class LoadDocProccess(Load):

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
    df = pd.read_excel(self.upload.file, dtype=str, decimal=",")
    df.columns = df.columns.str.strip()

    ### ~ Validar Columnas Obligatorias
    req_columns = [
      "DOCUMENTO","CUENTA","Numero de carpeta","Observaciones","Gaveta","Folios","FUV","Pagare","Carta de instruciones",
      "Seguro de vida","Certificado laboral","Cuenta bancaria","Copia de cedula","Autorizacion tratamiento de datos personales",
      "Autorizacion descuento de nomina","Autorizacion de reporte","Notificacion previa al reporte",
      "Documentos de codeudor","Comprobante de entrega de TC","Referencia laboral"
    ]
    diff_req = set(req_columns) - set(df.columns.to_list())
    if len(diff_req) > 0:
        raise Exception( 'Error: Columnas Obligatorias - {}'.format(','.join(list(diff_req))))
    
    # Validar que no existan valores nulos en las columnas obligatorias
    df_isna = df[df[req_columns].isna().any(axis=1)].copy()
    df = df[df[req_columns].notna().all(axis=1)]
    if not df_isna.empty:
      for col in req_columns:
          if col in df_isna.columns:
              df_isna.loc[df_isna[col].isna(), 'error'] = 'CAMPO {} OBLIGATORIO'.format(col)
    
      df_isna = df_isna.rename(columns = { "DOCUMENTO": "identificacion" })
      self.errors = pd.concat([self.errors, df_isna[['identificacion', 'error']]], ignore_index=True)

    # Obtiene el due_id desde la tabla Dues usando la columna CUENTA
    dues_list = Dues.objects.filter(account_code__in = df['CUENTA'].unique().tolist()).order_by('account_code')
    dues_df = pd.DataFrame(list(dues_list.values('id', "account_code", "client_id"))) if len(list(dues_list.values())) > 0 \
                                else pd.DataFrame(columns=['id', "account_code", "client_id"])
    if dues_df.empty:
      self.upload.observations = 'Observacion: No se encontraron deudas asociadas a las cuentas'
      self.upload.visibility_error = True
      self.upload.state = "finalizado"
      self.upload.save()
      self.save_error_log(self.errors)
      return
    

    # Quitar cuentas repetidas en DF
    df = df.drop_duplicates(subset=["CUENTA"], keep="first")

    # Hacer merge para traer due_id y client_id
    df = df.merge(dues_df, how="left", left_on="CUENTA", right_on="account_code", indicator=True)
    df.rename(columns={"id": "due_id"}, inplace=True)

    df = df[df['_merge'] == 'both']

    df_Docs = df[
    ["DOCUMENTO","due_id","client_id","Numero de carpeta","Observaciones","Gaveta","Folios","FUV","Pagare","Carta de instruciones","Seguro de vida","Certificado laboral",
    "Cuenta bancaria","Copia de cedula","Autorizacion tratamiento de datos personales","Autorizacion descuento de nomina",
    "Autorizacion de reporte","Notificacion previa al reporte","Documentos de codeudor","Comprobante de entrega de TC","Referencia laboral"
    ]].rename(columns = {
        "DOCUMENTO":"identification",
        "Numero de carpeta":"folder_number",
        "Observaciones":"observations",
        "Gaveta":"drawer",
        "Folios":"folios",
        "FUV":"fuv",
        "Pagare":"pagare",
        "Carta de instruciones":"letter_instructions",
        "Seguro de vida":"life_insurance",
        "Certificado laboral":"labor_certificate",
        "Cuenta bancaria":"bank_account",
        "Copia de cedula":"identification_copy",
        "Autorizacion tratamiento de datos personales":"personal_data_authorization",
        "Autorizacion descuento de nomina":"payroll_discount_authorization",
        "Autorizacion de reporte":"report_authorization",
        "Notificacion previa al reporte":"report_notification",
        "Documentos de codeudor":"cosigner_documents",
        "Comprobante de entrega de TC":"proof_tc_delivery",
        "Referencia laboral":"work_reference"
    })
    df_Docs = df_Docs.apply(lambda x: x.str.strip() if x.dtype == "object" else x)

    # Convertir folios (viene como NO, necesitamos convertirlo a 0)
    df_Docs["folios"] = df_Docs["folios"].replace({"NO": 0})
    
    # Convertir valores SI/NO a 1/0 para todas las columnas de documentos
    document_columns = [
        "fuv", "pagare", "letter_instructions", "life_insurance", 
        "labor_certificate", "bank_account", "identification_copy", 
        "personal_data_authorization", "payroll_discount_authorization", 
        "report_authorization", "report_notification", "cosigner_documents", 
        "proof_tc_delivery", "work_reference"
    ]
    df_Docs = self.convert_si_no_to_binary(df_Docs, document_columns)

    df_Docs["created_at"] = timezone.now()
    df_Docs["updated_at"] = timezone.now()
    df_Docs["user_id"] = user_id
    df_Docs = df_Docs.drop(columns = ["identification"])

    df_Docs["folios"] = df_Docs["folios"].replace({np.nan: None})
    df_Docs["folder_number"] = df_Docs["folder_number"].replace({np.nan: None})
    df_Docs["observations"] = df_Docs["observations"].replace({np.nan: None})
    df_Docs["drawer"] = df_Docs["drawer"].replace({np.nan: None})


    # Validar si ya existe un registro de esa deuda en DocumentaProcess
    last_created = (
      DocumentaProcesses.objects.filter(
        due_id__in=df_Docs["due_id"].values,
        deleted_at__isnull=True
      ).values("due_id")
        .annotate(last_created=Max("created_at"))
      )
    # Traer solo los registros que coincidan con esa última fecha
    data_doc_process = DocumentaProcesses.objects.filter(
        Q(deleted_at__isnull=True) &
        Q(due_id__in=[x["due_id"] for x in last_created]) &
        Q(created_at__in=[x["last_created"] for x in last_created])
    )

    # Separar los que ya existen y los que no
    existing_docs = df_Docs[df_Docs["due_id"].isin(data_doc_process.values_list("due_id", flat=True))]
    non_existing_docs = df_Docs[~df_Docs["due_id"].isin(data_doc_process.values_list("due_id", flat=True))]

    # Si ya existen registros, se debe se validar que de fuv hasta work_reference, si en DB esta 1 en el DF cargado no este en 0
    if not existing_docs.empty:
      # Convertir a df data_doc_process
      data_doc_process = pd.DataFrame(list(data_doc_process.values()))
      # Necesito sacar un df nuevo, comparando los valores de fuv a work_reference de DB y del DF cargado, por ejemplo si fuv en DB es 0 y en el df cargado es 1, dejar 1
      comparison_df = pd.merge(
          existing_docs,
          data_doc_process,
          on="due_id",
          suffixes=("_df", "_db"),
          how="left"
      )

      # Aplicar validaciones usando función separada
      for col in ["fuv", "pagare", "letter_instructions", "life_insurance", "labor_certificate", "bank_account", "identification_copy", "personal_data_authorization", "payroll_discount_authorization", "report_authorization", "report_notification", "cosigner_documents", "proof_tc_delivery", "work_reference"]:
        comparison_df[col] = comparison_df.apply(
          lambda row: self.validate_document_column(row, col),
          axis=1
        )

      # Soft Delete
      DocumentaProcesses.objects.filter(
          Q(due_id__in=comparison_df["due_id"].values) &
          Q(deleted_at__isnull=True)
      ).update(deleted_at=timezone.now())

      # Rename colums user_id, folios, folder_number, observations, drawer, created_at, updated_at
      comparison_df = comparison_df.rename(columns={"user_id_df": "user_id", "client_id_df": "client_id", "folios_df": "folios", "folder_number_df": "folder_number", "observations_df": "observations", "drawer_df": "drawer", "created_at_df": "created_at", "updated_at_df": "updated_at"})
      # Eliminar columnas terminadas en _db y _df
      comparison_df = comparison_df.loc[:, ~comparison_df.columns.str.endswith(("_db", "_df"))]
      # Quitar columnas innecesarias
      comparison_df = comparison_df.drop(columns=["id"], errors="ignore")

      ### ~ Insertar los registros actualizados de comparison_df
      comparison_df = self.validate_promissory_status(comparison_df)
      self.bulk_create(comparison_df, DocumentaProcesses, comparison_df.columns)


    if len(non_existing_docs) != 0:
      non_existing_docs = self.validate_promissory_status(non_existing_docs)
      ### ~ Insertar los nuevos registros de non_existing_docs
      self.bulk_create(non_existing_docs, DocumentaProcesses, non_existing_docs.columns)


    if existing_docs.empty and non_existing_docs.empty:
      self.upload.observations = 'Observacion: Sin registros para procesar'
      self.upload.visibility_error = True
      self.upload.state = "finalizado"
      self.upload.save()
      self.save_error_log(self.errors)
      return




    ### * Actualizar estado judicial a Viable si tiene pagare en 1
    concat_list = non_existing_docs['due_id'].unique().tolist() + existing_docs['due_id'].unique().tolist()
    # Traer deudas segun concat_list y judicial_status con valor comercializado y no viable
    dues_for_management = Dues.objects.filter(id__in=concat_list, judicial_status__in=["comercializado", "no_viable"])
    # Trear DocumentProcesses segun esas deudas que tengan el pagare en 1
    doc_process_of_dues = DocumentaProcesses.objects.filter(due_id__in=dues_for_management.values_list("id", flat=True), deleted_at__isnull=True)

    if len(doc_process_of_dues) != 0:
      # Actualizar el estado judicial de esas deudas a "viable" en cuanto tengan pagare en 1 y si es 0 actualizar a no_viable
      doc_process_of_dues_to_viable = doc_process_of_dues.filter(pagare=1)
      if len(doc_process_of_dues_to_viable) != 0:
        due_ids_to_update = list(doc_process_of_dues_to_viable.values_list("due_id", flat=True))
        dues_to_update = Dues.objects.filter(id__in=due_ids_to_update)
        dues_to_update.update(judicial_status="viable")

      doc_process_of_dues_to_no_viable = doc_process_of_dues.filter(pagare=0)
      if len(doc_process_of_dues_to_no_viable) != 0:
        due_ids_to_update = list(doc_process_of_dues_to_no_viable.values_list("due_id", flat=True))
        dues_to_update = Dues.objects.filter(id__in=due_ids_to_update)
        dues_to_update.update(judicial_status="no_viable")




    ### * Crear Gestiones
    # Traer id de TypificationActions, donde actions = CARGUE
    cargue_action = TypificationActions.objects.filter(actions="CARGUE").values_list("id", flat=True).first()
    # Traer id de TypificationConsequences, donde typification_action_id = cargue_action
    cargue_consequence = TypificationConsequences.objects.filter(typification_action_id=cargue_action).values_list("id", flat=True).first()
    # Traer id de TypificationContacts, donde typification_consequence_id = cargue_consequence
    cargue_contact = TypificationContacts.objects.filter(typification_consequence_id=cargue_consequence).values_list("id", flat=True).first()

    # Concat comparison_df y non_existing_docs
    if not existing_docs.empty and not non_existing_docs.empty:
      gestiones_df = pd.concat([comparison_df[['client_id', 'user_id']], non_existing_docs[['client_id', 'user_id']]], ignore_index=True)
    elif not existing_docs.empty:
      gestiones_df = comparison_df[['client_id', 'user_id']].copy()
    else:
      gestiones_df = non_existing_docs[['client_id', 'user_id']].copy()

    # Eliminar duplicados
    gestiones_df = gestiones_df.drop_duplicates(subset=["client_id"], keep="first")

    gestiones_df["action"] = cargue_action
    gestiones_df["consequence"] = cargue_consequence
    gestiones_df["contact"] = cargue_contact
    gestiones_df["contact_type"] = ""

    gestiones_df['user'] = self.upload.user
    gestiones_df['management_date'] = timezone.now()
    gestiones_df['created_at'] = timezone.now()
    gestiones_df['updated_at'] = timezone.now()
    gestiones_df['start_hour'] = '00:00:00'
    gestiones_df['end_hour'] = '00:00:00'
    gestiones_df['type'] = "JURIDICA"

    ### ~ Asignar cuentas de Dues si tiene mas de una cuenta
    dues_list = Dues.objects.filter(client_id__in=gestiones_df['client_id'].unique())
    dues_df = pd.DataFrame(list(dues_list.values('id', 'client_id')))
    dues_grouped = dues_df.groupby('client_id')['id'].apply(list).reset_index()
    gestiones_df = gestiones_df.merge(dues_grouped, how="left", left_on="client_id", right_on="client_id")
    gestiones_df.rename(columns={'id': 'account_code'}, inplace=True)

    # Reemplazar NaN con listas vacías
    gestiones_df['account_code'] = gestiones_df['account_code'].apply(lambda x: x if isinstance(x, list) else [])

    gestiones_df['other_information'] = gestiones_df[["action", "account_code", "contact", "consequence", "contact_type"]] \
    .apply(lambda x: x.to_dict(), axis=1)

    gestiones_df = gestiones_df[['client_id', 'user_id', 'user', 'management_date', 'created_at', 'updated_at', 'start_hour', 'end_hour', 'other_information', 'type']]
    self.bulk_create(gestiones_df, Managements, gestiones_df.columns)


    # Guardar errores
    if not self.errors.empty:
      self.save_error_log(self.errors)


    print("Proceso Finalizado 👽👽👽")


  def validate_document_column(self, row, col):
    """
    Valida el estado de una columna de documento comparando los valores
    del DataFrame con los de la base de datos.
    
    Args:
        row: Fila del DataFrame con los datos a validar
        col: Nombre de la columna a validar
        
    Returns:
        int: 1 si el documento en el DF es 1 y en DB es 0 (nuevo documento),
            caso contrario retorna el valor original del DF
    """
    df_value = row[f"{col}_df"]
    db_value = row[f"{col}_db"]
    
    # Si el documento está marcado como 1 en el DF y como 0 en la DB,
    # es un documento nuevo que debe ser procesado
    if df_value == 1 and db_value == 0:
      return 1
    if df_value == 0 and db_value == 1:
      return db_value
    if df_value == 1 and db_value == 1:
      return df_value
    if df_value == 0 and db_value == 0:
      return 0

    # En cualquier otro caso, mantener el valor original del DataFrame
    return db_value


  def validate_promissory_status(self, df):
    """
    Valida si pagare y letter_instructions son 1, 
    y crea una columna promissory_status con 'pendiente' o None
    """
    # Crear una copia explícita para evitar SettingWithCopyWarning
    df_result = df.copy()
    df_result["promissory_status"] = df_result.apply(
        lambda row: "pendiente" if (row["pagare"] == 1 or row["letter_instructions"] == 1) else None,
        axis=1
    )
    return df_result


  def convert_si_no_to_binary(self, df, columns):
    """
    Convierte valores 'SI'/'NO' a 1/0 en las columnas especificadas del DataFrame.
    
    Args:
        df (pandas.DataFrame): El DataFrame a modificar
        columns (list): Lista de nombres de columnas a convertir
        
    Returns:
        pandas.DataFrame: El DataFrame con las columnas convertidas
    """
    for col in columns:
        if col in df.columns:
            df[col] = df[col].str.upper().replace({"SI": 1, "NO": 0})
    
    return df