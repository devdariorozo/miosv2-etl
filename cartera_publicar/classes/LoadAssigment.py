from miosv2_etl.Load import Load
from django.utils import timezone
import numpy as np
import pandas as pd
import sys
import os
from cartera_publicar.models import Clients, Addresses, Phones, Dues
from django.core.files.storage import FileSystemStorage
from datetime import date, timedelta
import calendar

# import environ

# env = environ.Env()
# environ.Env.read_env()

class LoadAssigment(Load):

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
    req_columns = ['Código de país', 'Número Identificación', 'Id cliente', 'Nombre Cliente', 'Cuenta_Viva',
      'Canal', 'Tipo suscripción', 'Estado Suscripción', 'Motivo Pausado', 'Medio de pago', 'Campaña', 'Habito de pago mes anterior',
      'Segmento finaciero', 'Tramo Max mes anterior', 'Color mes anterior', 'Fecha Venc. Min', 'Total Cartera', 'Fecha factura Min', 'Tramo Min', 'Tramo Max',
      'Habito', 'Color', 'Días de mora', 'Vivo', 'Segmento financiero', 'Asignación cobranza', 'META CARTERA', 'META CLIENTES',
      'PAUTA VIVA',
      'Número', 'Fecha de Factura/Recibo', 'Fecha de vencimiento', 'Stage', 'Subscription Template', 'Total firmado', 'Importe adeudado firmado',
      'Convenio', 'Suscripción/Tipo de Pertenencia', 'Partner/Tipo de Atención', 'Conteo_Identificaciones', 'Saldos menores', 'Días Vencidos',
      'Tramo Factura', 'Valor_Mensual_Ml']
    diff_req = set(req_columns) - set(df.columns.to_list())
    if len(diff_req) > 0:
        raise Exception( 'Error: Columnas Obligatorias - {}'.format(','.join(list(diff_req))))

    ### ~ ERRORS
    df_isna_cedula = df[df['Número Identificación'].isna()].copy()
    df_isna_cedula['error'] = 'CAMPO Número de Identificación OBLIGATORIO'

    # Quitar filas que tengan algun valor vacio de las siguientes columnas
    columnas_a_validar = ['Número Identificación']
    df = df.dropna(subset=columnas_a_validar)
    if len(df) == 0:
      self.upload.observations = 'Observacion: No se encontraron Clientes'
      self.upload.visibility_error = True
      self.upload.state = "finalizado"
      self.upload.save()
      return

    df_clients = df.copy()

    df_clients = df_clients.rename(columns={
      'Código de país': 'codigo_pais',
      'Número Identificación': 'identification',
      'Id cliente': 'id_num_cliente',
      'Nombre Cliente': 'nombre_completo',
      'Cuenta_Viva': 'cuenta_viva',
      'Canal': 'canal',
      'Tipo suscripción': 'tipo_suscripcion',
      'Estado Suscripción': 'estado',
      'Motivo Pausado': 'motivo_pausado',
      'Medio de pago': 'medio_pago',
      'Campaña': 'campana',
      'Habito de pago mes anterior': 'habito_pago_mes_anterior',
      'Segmento finaciero': 'segmento_financiero',
      'Tramo Max mes anterior': 'tramo_max_mes_anterior',
      'Color mes anterior': 'color_mes_anterior',
      'Fecha Venc. Min': 'fecha_venc_minima',
      'Total Cartera': 'total_cartera',
      'Fecha factura Min': 'fecha_factura_min',
      'Tramo Min': 'tramo_min',
      'Tramo Max': 'tramo_max',
      'Habito': 'habito',
      'Color': 'color',
      'Días de mora': 'dias_mora',
      'Vivo': 'vivo',
      'Segmento financiero': 'segmento_financiero_ii',
      'Asignación cobranza': 'asignacion_cobranza',
      'META CARTERA': 'meta_cartera',
      'META CLIENTES': 'meta_clientes',
      'PAUTA VIVA': 'pauta_viva',

      'Número': 'numero_obligacion', 
      'Fecha de Factura/Recibo': 'fecha_factura_recibo', 
      'Fecha de vencimiento': 'fecha_vencimiento', 
      'Stage': 'stage', 
      'Subscription Template': 'subscription_template', 
      'Total firmado': 'total_firmado', 
      'Importe adeudado firmado': 'importe_adeudado_firmado',
      'Convenio': 'convenio', 
      'Suscripción/Tipo de Pertenencia': 'sub_tipo_pertenencia', 
      'Partner/Tipo de Atención': 'partner_tipo_atencion', 
      'Conteo_Identificaciones': 'conteo_indentificadores', 
      'Saldos menores': 'saldos_menores', 
      'Días Vencidos': 'dias_vencidos',
      'Tramo Factura': 'tramo_factura', 
      'Valor_Mensual_Ml': 'valor_mensual_ml'
    })

    df_dues = df_clients.copy()

    # ~ Asginar Fechas created_at - updated_at eliminar caracter de la Identification y Identifications vacias
    df_clients['created_at'] = timezone.now()
    df_clients['updated_at'] = timezone.now()

    # ~ Separar identification vacias del sf
    df_clients = df_clients[df_clients['identification'] != ''].replace([np.nan], [None])

    # ~ Quitar duplicados
    df_clients = df_clients.drop_duplicates(subset=['identification'], keep='first')
    
    # ~ Resetear índice para evitar problemas en merge
    df_clients = df_clients.reset_index(drop=True)

    # ~ Formatear Fechas
    df_clients['fecha_venc_minima'] = pd.to_datetime(df_clients['fecha_venc_minima'], format='%Y-%m-%d %H:%M:%S') if 'fecha_venc_minima' in df_clients.columns else None
    df_clients['fecha_factura_min'] = pd.to_datetime(df_clients['fecha_factura_min'], format='%Y-%m-%d %H:%M:%S') if 'fecha_factura_min' in df_clients.columns else None
    df_clients['fecha_factura_recibo'] = pd.to_datetime(df_clients['fecha_factura_recibo'], format='%Y-%m-%d %H:%M:%S') if 'fecha_factura_recibo' in df_clients.columns else None
    df_clients['fecha_vencimiento'] = pd.to_datetime(df_clients['fecha_vencimiento'], format='%Y-%m-%d %H:%M:%S') if 'fecha_vencimiento' in df_clients.columns else None


    # ~ Pasar Datos NaT a None, da error con los NaT
    df_clients.replace({pd.NaT: None}, inplace=True)

    # ~ Clientes En DB
    clients = pd.DataFrame(Clients.objects.all().values('identification'))

    columns_clients = [
      'codigo_pais',
      'identification',
      'id_num_cliente',
      'nombre_completo',
      'cuenta_viva',
      'canal',
      'tipo_suscripcion',
      'estado',
      'motivo_pausado',
      'medio_pago',
      'campana',
      'habito_pago_mes_anterior',
      'segmento_financiero',
      'tramo_max_mes_anterior',
      'color_mes_anterior',
      'fecha_venc_minima',
      'total_cartera',
      'fecha_factura_min',
      'tramo_min',
      'tramo_max',
      'habito',
      'color',
      'dias_mora',
      'vivo',
      'segmento_financiero_ii',
      'asignacion_cobranza',
      'meta_cartera',
      'meta_clientes',
      'pauta_viva'
    ]

    # ~ Si hay datos en DB(clients) comparamos info para sacar clientes nuevos y continuar
    if len(clients) != 0:
      df_clients = df_clients.merge(clients, how='left', indicator=True)

      # * Clientes Antiguos para actualizar - df_clients_dbtxt
      df_clients_dbtxt = df_clients[df_clients['_merge'] == 'both']
      df_clients_dbtxt = df_clients_dbtxt.drop(columns=['_merge'])

      # * Clientes Nuevos - df_clients
      df_clients = df_clients[df_clients['_merge'] == 'left_only'].drop(columns=['_merge'])

      # ~ Actualizar Clientes, state_gestion = 0
      Clients.objects.all().update(state_gestion = 0)
      Clients.objects.filter(identification__in=df_clients_dbtxt['identification'].tolist()).update(state_gestion = 1)

      # * Asignar modelo de cada cliente en DB al DataFrame para actualizar
      client_list = Clients.objects.all().order_by('identification')
      client_df = pd.DataFrame(list(client_list.values("identification"))) if len(list(client_list.values())) > 0 \
                                  else pd.DataFrame(columns=["identification"])
      client_df["clients_model"] = client_list
      df_clients_dbtxt = df_clients_dbtxt.merge(client_df , how="left")

      # * Actualizar campos
      for idx,cliente in df_clients_dbtxt.iterrows():
        for column in columns_clients:
          setattr(cliente.clients_model, column, cliente[column])
        cliente.clients_model.updated_at = timezone.now()

      self.bulk_update(
        df_clients_dbtxt[columns_clients + ['updated_at', 'clients_model']],
        Clients,
        columns_clients + ['updated_at'],
        "clients_model"
      )

    # ~ Insertar Clients
    df_clients['state_gestion'] = 1
    self.bulk_create(df_clients[columns_clients + ['state_gestion', 'created_at', 'updated_at']], Clients, columns_clients + ['state_gestion','created_at', 'updated_at'])




    ### *** DUES ***
    # ~ Dues En DB
    dues = pd.DataFrame(Dues.objects.all().values('numero_obligacion'))


    # ~ Definir titulos de columnas segun la Tabla para su manejo, indice y tipo no son de la tabla
    columns_dues_df = [
      'identification',
      'numero_obligacion', 
      'fecha_factura_recibo', 
      'fecha_vencimiento', 
      'stage', 
      'subscription_template', 
      'total_firmado', 
      'importe_adeudado_firmado',
      'convenio', 
      'sub_tipo_pertenencia', 
      'partner_tipo_atencion', 
      'conteo_indentificadores', 
      'saldos_menores', 
      'dias_vencidos',
      'tramo_factura', 
      'valor_mensual_ml'
    ]


    df_dues.loc[df_dues["numero_obligacion"].isnull(),"numero_obligacion"] = "0"

    df_dues = df_dues[columns_dues_df]

    # #~ Quitar columnas que no van en la Tabla (DB)
    # df_dues = df_dues.drop(columns = ['tipo', 'indice','entidad'])

    # ~ Asginar Fechas created_at - updated_at, eliminar caracter de la Identification y Identifications vacias
    df_dues['created_at'] = timezone.now()
    df_dues['updated_at'] = timezone.now()
    # Quitar espacios a los lados de numbero de obligacion
    df_dues['numero_obligacion'] = df_dues['numero_obligacion'].str.strip()

    # ~ Separar identification vacias del sf
    df_dues = df_dues[df_dues['identification'] != ''].replace([np.nan], [None])

    # ~ Quitar duplicados
    df_dues = df_dues.drop_duplicates(subset=['numero_obligacion'], keep='first')
    
    # ~ Resetear índice para evitar problemas en merge
    df_dues = df_dues.reset_index(drop=True)

    # ~ Formatear Fechas
    df_dues['fecha_factura_recibo'] = pd.to_datetime(df_dues['fecha_factura_recibo'], format='%Y-%m-%d %H:%M:%S') if 'fecha_factura_recibo' in df_dues.columns else None
    df_dues['fecha_vencimiento'] = pd.to_datetime(df_dues['fecha_vencimiento'], format='%Y-%m-%d %H:%M:%S') if 'fecha_vencimiento' in df_dues.columns else None
    # ~ Pasar Datos NaT a None, da error con los NaT
    df_dues.replace({pd.NaT: None}, inplace=True)


    df_dues_dbtxt_count = 0
    # ~ Si hay datos en DB(dues) comparamos info para sacar dues nuevos y continuar
    if len(dues) != 0:
      df_dues = df_dues.merge(dues, how='left', indicator=True)

      # * Dues Antiguos para actualizar - df_dues_dbtxt
      df_dues_dbtxt = df_dues[df_dues['_merge'] == 'both']
      df_dues_dbtxt = df_dues_dbtxt.drop(columns=['_merge'])

      # * Dues Nuevos - df_dues
      df_dues = df_dues[df_dues['_merge'] == 'left_only'].drop(columns=['_merge'])

      # * Columnas que se van a actualizar
      columns_to_update = df_dues_dbtxt.columns.tolist()
      columns_to_update.remove('numero_obligacion')
      columns_to_update.remove('identification')
      columns_to_update.remove('created_at')

      # * Asignar modelo de cada due en DB al DataFrame para actualizar
      dues_list = Dues.objects.all().order_by('numero_obligacion')
      dues_df = pd.DataFrame(list(dues_list.values("numero_obligacion"))) if len(list(dues_list.values())) > 0 \
                                  else pd.DataFrame(columns=["numero_obligacion"])
      dues_df["dues_model"] = dues_list
      df_dues_dbtxt = df_dues_dbtxt.merge(dues_df , how="left")

      # * Actualizar campos
      for idx,due in df_dues_dbtxt.iterrows():
        for column in columns_to_update:
          setattr(due.dues_model, column, due[column])
        due.dues_model.updated_at = timezone.now()

      self.bulk_update(
        df_dues_dbtxt,
        Dues,
        columns_to_update,
        "dues_model"
      )

      df_dues_dbtxt_count = len(df_dues_dbtxt)


    # ~ Asignar client_id - FOREIGN KEY
    clients_list = Clients.objects.filter(identification__in = df_dues['identification'].unique().tolist()).order_by('identification')
    clients_df = pd.DataFrame(list(clients_list.values('id', "identification"))) if len(list(clients_list.values())) > 0 \
                                else pd.DataFrame(columns=['id', "identification"])
    df_dues = df_dues.merge(clients_df, how="left", left_on="identification", right_on="identification")
    df_dues.rename(columns={"id": "client_id"}, inplace=True)
    df_dues = df_dues[df_dues['client_id'].notna()]
    df_dues['client_id'] = df_dues['client_id'].astype(int)


    self.upload.reg_act = len(df_dues) + df_dues_dbtxt_count

    # ~ Insertar Dues
    df_dues = df_dues.drop(columns=['identification'])
    self.bulk_create(df_dues, Dues, df_dues.columns)

    pass