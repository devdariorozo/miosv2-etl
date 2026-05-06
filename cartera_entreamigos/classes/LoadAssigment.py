from miosv2_etl.Load import Load
from django.utils import timezone
import numpy as np
import pandas as pd
import sys
import os
from cartera_entreamigos.models import Clients, Addresses, Phones, Dues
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
    # * TOMAR DATA DEL .txt
    df = pd.read_csv(self.upload.file, delimiter='|')

    if len(df.columns) < 5:
      self.upload.observations = "El archivo no tiene la estructura correcta o no se encuentra el delimitador |"
      self.upload.visibility_error = True
      self.upload.state = "finalizado"
      self.upload.save()
      return

    ### *** CLIENTS ***
    # ~ Clientes En DB
    clients = pd.DataFrame(Clients.objects.all().values('identification'))

    # ~ Clientes En .txt
    df_clients = df[df.iloc[:,1] == 1]

    # ~ Definir titulos de columnas segun la Tabla para su manejo, indice y tipo no son de la tabla
    columns_clientes_df = ['indice', 'tipo', 'identification', 'entidad', 'sexo', 'estado', 'primer_apellido', 'segundo_apellido',
                          'primer_nombre', 'segundo_nombre', 'fecha_proxima_accion', 'empresa', 'estado_civil', 'fecha_nacimiento',
                          'idioma','ultimo_contacto', 'ocupacion', 'profesion', 'ingresos', 'persona_a_cargo', 'definicion_usuario',
                          'scoring', 'estrategia', 'entra_a_estrategia','salida_de_estrategia', 'tipo_asignacion_estrategia',
                          'fecha_entrada_sistema', 'grupo', 'direcciones', 'telefonos', 'obligaciones', 'lineas_ocupadas',
                          'llamadas_no_contestadas', 'pago_remuneracion', 'total_promesas_rotas', 'promesas_rotas', 'compromisos',
                          'gecha_asignacion_usuario', 'tipo_asignacion', 'fecha_primera_asignacion', 'dia_remuneracion','ultimo_grupo',
                          'ultimo_usuario', 'calificacion', 'estado_asignado', 'gestiones_positivas', 'gestiones_negativas', 'visitas_rotas',
                          'total_visitas_rotas', 'gestiones_contacto_directo']
    df_clients.columns = columns_clientes_df[:df_clients.shape[1]]

    # ~ Quitar columnas que no van en la Tabla (DB)
    df_clients = df_clients.drop(columns = ['tipo', 'indice'])

    df_clients.loc[df_clients["sexo"].isnull(),"sexo"] = "0"

    # ~ Asginar Fechas created_at - updated_at, eliminar caracter de la Identification y Identifications vacias
    df_clients['created_at'] = timezone.now()
    df_clients['updated_at'] = timezone.now()
    df_clients['identification'] = df_clients['identification'].str.replace(r'^.', '', regex=True)

    # ~ Separar identification vacias del sf
    df_clients = df_clients[df_clients['identification'] != ''].replace([np.nan], [None])

    # ~ Quitar duplicados
    df_clients = df_clients.drop_duplicates(subset=['identification'], keep='first')

    # ~ Formatear Fechas
    df_clients['fecha_entrada_sistema'] = pd.to_datetime(df_clients['fecha_entrada_sistema'], format='%d/%m/%Y %H:%M') if 'fecha_entrada_sistema' in df_clients.columns else None
    df_clients['fecha_proxima_accion'] = pd.to_datetime(df_clients['fecha_proxima_accion'], format='%d/%m/%Y %H:%M') if 'fecha_proxima_accion' in df_clients.columns else None
    df_clients['fecha_nacimiento'] = pd.to_datetime(df_clients['fecha_nacimiento'], format='%d/%m/%Y %H:%M') if 'fecha_nacimiento' in df_clients.columns else None
    df_clients['ultimo_contacto'] = pd.to_datetime(df_clients['ultimo_contacto'], format='%d/%m/%Y %H:%M') if 'ultimo_contacto' in df_clients.columns else None
    df_clients['entra_a_estrategia'] = pd.to_datetime(df_clients['entra_a_estrategia'], format='%d/%m/%Y %H:%M') if 'entra_a_estrategia' in df_clients.columns else None
    df_clients['salida_de_estrategia'] = pd.to_datetime(df_clients['salida_de_estrategia'], format='%d/%m/%Y %H:%M') if 'salida_de_estrategia' in df_clients.columns else None
    df_clients['fecha_primera_asignacion'] = pd.to_datetime(df_clients['fecha_primera_asignacion'], format='%d/%m/%Y %H:%M') if 'fecha_primera_asignacion' in df_clients.columns else None
    df_clients['gecha_asignacion_usuario'] = pd.to_datetime(df_clients['gecha_asignacion_usuario'], format='%d/%m/%Y') if 'gecha_asignacion_usuario' in df_clients.columns else None

    # ~ Pasar Datos NaT a None, da error con los NaT
    df_clients.replace({pd.NaT: None}, inplace=True)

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

      # * Columnas que se van a actualizar
      columns_to_update = df_clients_dbtxt.columns.tolist()
      columns_to_update.remove('identification')
      columns_to_update.remove('created_at')

      # * Asignar modelo de cada cliente en DB al DataFrame para actualizar
      client_list = Clients.objects.all().order_by('identification')
      client_df = pd.DataFrame(list(client_list.values("identification"))) if len(list(client_list.values())) > 0 \
                                  else pd.DataFrame(columns=["identification"])
      client_df["clients_model"] = client_list
      df_clients_dbtxt = df_clients_dbtxt.merge(client_df , how="left")

      # * Actualizar campos
      for idx,cliente in df_clients_dbtxt.iterrows():
        for column in columns_to_update:
          setattr(cliente.clients_model, column, cliente[column])
        cliente.clients_model.updated_at = timezone.now()

      self.bulk_update(
        df_clients_dbtxt,
        Clients,
        columns_to_update,
        "clients_model"
      )

    # ~ Insertar Clients
    self.bulk_create(df_clients, Clients, df_clients.columns)

    clients_qry = Clients.objects.filter(identification__in = df_clients['identification'].tolist()).values("id","identification")
    clients_inserted = pd.DataFrame(clients_qry) if clients_qry.count() > 0 else  pd.DataFrame( columns = ["identification","id"])


    ### *** ADDRESSES ***
    # ~ Addresses En .txt
    df_addresses = df[df.iloc[:,1] == 2]
    df_addresses = df_addresses.iloc[:, 0:17]

    # ~ Definir titulos de columnas segun la Tabla para su manejo, indice y tipo no son de la tabla
    columns_addresses_df = ['indice', 'tipo', 'identification', 'entidad', 'direccion', 'secuencia', 'zona', 'ciudad', 'departamento',
                            'tipo_direccion', 'estrato', 'pais', 'codigo_postal', 'estado', 'datos_demograficos', 'direcciones_correspondencia',
                            'calificacion_positiva']
    df_addresses.columns = columns_addresses_df[:df_addresses.shape[1]]


    df_addresses.loc[df_addresses["ciudad"].isnull(),"ciudad"] = ""
    df_addresses.loc[df_addresses["departamento"].isnull(),"departamento"] = ""
    df_addresses.loc[df_addresses["pais"].isnull(),"pais"] = ""


    # ~ Quitar columnas que no van en la Tabla (DB)
    df_addresses = df_addresses.drop(columns = ['tipo', 'indice'])

    # ~ Asginar Fechas created_at - updated_at, eliminar caracter de la Identification y Identifications vacias
    df_addresses['created_at'] = timezone.now()
    df_addresses['updated_at'] = timezone.now()
    df_addresses['identification'] = df_addresses['identification'].str.replace(r'[a-zA-Z]', '', regex=True)
    df_addresses = df_addresses.dropna(subset=['direccion'])

    # ~ Separar identification vacias del sf
    df_addresses = df_addresses[df_addresses['identification'] != ''].replace([np.nan], [None])

    # ~ Quitar duplicados
    df_addresses = df_addresses.drop_duplicates(subset=['identification'], keep='first')

    # ~ Asignar client_id de cada address - FOREIGN KEY
    df_addresses['client_id'] = df_addresses['identification'].map(clients_inserted.set_index('identification')['id'])
    df_addresses = df_addresses.drop(columns = ['identification'])
    df_addresses = df_addresses[df_addresses['client_id'].notna()]
    df_addresses['client_id'] = df_addresses['client_id'].astype(int)

    # ~ Insertar Addresses
    self.bulk_create(df_addresses, Addresses, df_addresses.columns)

    ### *** PHONES ***
    # ~ Phones En .txt
    df_phones = df[df.iloc[:,1] == 3]
    df_phones = df_phones.iloc[:, 0:14]

    # ~ Definir titulos de columnas segun la Tabla para su manejo, indice y tipo no son de la tabla
    columns_phones_df = ['indice', 'tipo', 'identification','entidad','telefono','extension','codigo_pais','indicativo','estado','secuencia','datos_demograficos','tipo_telefono','tipo_direccion','calificacion_positiva']
    df_phones.columns = columns_phones_df[:df_phones.shape[1]]

    df_phones.loc[df_phones["indicativo"].isnull(),"indicativo"] = "0"
    df_phones.loc[df_phones["codigo_pais"].isnull(),"codigo_pais"] = "0"
    df_phones.loc[df_phones["estado"].isnull(),"estado"] = "0"

    # ~ Quitar columnas que no van en la Tabla (DB)
    df_phones = df_phones.drop(columns = ['tipo', 'indice'])

    # ~ Asginar Fechas created_at - updated_at, eliminar caracter de la Identification y Identifications vacias
    df_phones['created_at'] = timezone.now()
    df_phones['updated_at'] = timezone.now()
    df_phones['identification'] = df_phones['identification'].str.replace(r'[a-zA-Z]', '', regex=True)

    # ~ Separar identification vacias del sf
    df_phones = df_phones[df_phones['identification'] != ''].replace([np.nan], [None])
    df_phones = df_phones.dropna(subset=['telefono'])

    # ~ Quitar duplicados
    df_phones = df_phones.drop_duplicates(subset=['identification'], keep='first')

    # ~ Asignar client_id de cada address - FOREIGN KEY
    df_phones['client_id'] = df_phones['identification'].map(clients_inserted.set_index('identification')['id'])
    df_phones = df_phones.drop(columns = ['identification'])
    df_phones = df_phones[df_phones['client_id'].notna()]
    df_phones['client_id'] = df_phones['client_id'].astype(int)

    # ~ Insertar Phones
    self.bulk_create(df_phones, Phones, df_phones.columns)


    ### *** DUES ***
    # ~ Dues En DB
    dues = pd.DataFrame(Dues.objects.all().values('numero_obligacion'))

    # ~ Dues En .txt
    df_dues = df[df.iloc[:,1] == 4]
    df_dues = df_dues.iloc[:, 0:49]

    # ~ Definir titulos de columnas segun la Tabla para su manejo, indice y tipo no son de la tabla
    columns_dues_df = ['indice', 'tipo', 'identification', 'entidad', 'sub_entidad','producto','numero_obligacion','fecha_apertura','dia_ciclo','dia_facturacion',
    'dias_mora','dias_mora_iniciales','fecha_pago','puntaje_credito','puntaje_comportamiento','fecha_vencimiento','frecuencia_pago','fecha_castigo','fecha_actualizacion',
    'estado','estrategia','fecha_prescripcion','oficina','fecha_ingreso','saldo_original','saldo_capital','interese_sobre_saldo','saldo_total','limite_credito',
    'sobregiro','capital_mora','intereses_mora','valor_cuota','cantidad_disputada','saldo_mora','mora_inicial','saldo_inicial','tasa_cambio','fecha_tasa_cambio',
    'moneda','tipo_relacion','valor_seguro','tasa_interes','valor_provisionado','fecha_entrada_estado','causa_estado','fecha_ultima_reestructuracion',
    'datos_calificacion','calificacion_obligacion']
    df_dues.columns = columns_dues_df[:df_dues.shape[1]]


    df_dues.loc[df_dues["numero_obligacion"].isnull(),"numero_obligacion"] = "0"
    df_dues.loc[df_dues["dia_facturacion"].isnull(),"dia_facturacion"] = "0"
    df_dues.loc[df_dues["dias_mora"].isnull(),"dias_mora"] = "0"
    df_dues.loc[df_dues["dias_mora_iniciales"].isnull(),"dias_mora_iniciales"] = "0"

    # ~ Quitar columnas que no van en la Tabla (DB)
    df_dues = df_dues.drop(columns = ['tipo', 'indice','entidad'])

    # ~ Asginar Fechas created_at - updated_at, eliminar caracter de la Identification y Identifications vacias
    df_dues['created_at'] = timezone.now()
    df_dues['updated_at'] = timezone.now()
    df_dues['identification'] = df_dues['identification'].str.replace(r'^.', '', regex=True)

    # ~ Separar identification vacias del sf
    df_dues = df_dues[df_dues['identification'] != ''].replace([np.nan], [None])

    # ~ Quitar duplicados
    df_dues = df_dues.drop_duplicates(subset=['numero_obligacion'], keep='first')

    # ~ Formatear Fechas
    df_dues['fecha_apertura'] = pd.to_datetime(df_dues['fecha_apertura'], format='%d/%m/%Y') if 'fecha_apertura' in df_dues.columns else None
    df_dues['fecha_pago'] = pd.to_datetime(df_dues['fecha_pago'], format='%d/%m/%Y') if 'fecha_pago' in df_dues.columns else None
    df_dues['fecha_vencimiento'] = pd.to_datetime(df_dues['fecha_vencimiento'], format='%d/%m/%Y') if 'fecha_vencimiento' in df_dues.columns else None
    df_dues['fecha_castigo'] = pd.to_datetime(df_dues['fecha_castigo'], format='%d/%m/%Y') if 'fecha_castigo' in df_dues.columns else None
    df_dues['fecha_actualizacion'] = pd.to_datetime(df_dues['fecha_actualizacion'], format='%d/%m/%Y') if 'fecha_actualizacion' in df_dues.columns else None
    df_dues['fecha_prescripcion'] = pd.to_datetime(df_dues['fecha_prescripcion'], format='%d/%m/%Y') if 'fecha_prescripcion' in df_dues.columns else None
    df_dues['fecha_ingreso'] = pd.to_datetime(df_dues['fecha_ingreso'], format='%d/%m/%Y') if 'fecha_ingreso' in df_dues.columns else None
    df_dues['fecha_tasa_cambio'] = pd.to_datetime(df_dues['fecha_tasa_cambio'], format='%d/%m/%Y') if 'fecha_tasa_cambio' in df_dues.columns else None
    df_dues['fecha_entrada_estado'] = pd.to_datetime(df_dues['fecha_entrada_estado'], format='%d/%m/%Y %H:%M') if 'fecha_entrada_estado' in df_dues.columns else None
    df_dues['fecha_ultima_reestructuracion'] = pd.to_datetime(df_dues['fecha_ultima_reestructuracion'], format='%d/%m/%Y') if 'fecha_ultima_reestructuracion' in df_dues.columns else None
    # ~ Pasar Datos NaT a None, da error con los NaT
    df_dues.replace({pd.NaT: None}, inplace=True)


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


    # ~ Asignar client_id de cada address - FOREIGN KEY, ya sea cliente nuevo o no
    clients_qry = pd.DataFrame(Clients.objects.all().values('id', 'identification'))
    df_dues['client_id'] = df_dues['identification'].map(clients_qry.set_index('identification')['id'])
    df_dues = df_dues.drop(columns = ['identification'])
    df_dues = df_dues[df_dues['client_id'].notna()]
    df_dues['client_id'] = df_dues['client_id'].astype(int)


    self.upload.reg_act = len(df_dues)

    # ~ Insertar Dues
    self.bulk_create(df_dues, Dues, df_dues.columns)

    pass