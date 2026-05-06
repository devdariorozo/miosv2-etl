from miosv2_etl.Load import Load
from django.utils import timezone
import numpy as np
import pandas as pd
import sys
import os
from cartera_experiam.models import Clients, Addresses, Phones, Emails, Dues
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
    req_columns = ['LLAVE', 'NIT', 'RAZON SOCIAL', 'COLLECTOR NAME ADDRESS FINAL', 'FACTURA',
                    'VALOR DE LA FACTURA', 'HONORARIOS CASTIGO', 'TOTAL INTERESES NORMAL', 'TOTAL HONORARIOS',
                    'TOTAL DEUDA', 'FECHA DE EMISIÓN', 'FECHA DE VENCIMENTO', 'ASESOR', 'MEJOR GESTION ULTIMO TRIMESTRE',
                    'DÍAS VENC.', 'VIGENCIA DE LA FACTURA', 'MONEDA', 'MORA MÁXIMA DEL CLIENTE', 'ASIGNACION',
                    'CEDULA REPRESENTANTE LEGAL', 'NOMBRE REPRESENTANTE LEGAL', 'APELLIDO', 'ESTADO DEL CLIENTE',
                    'NO. CONTRATO', 'FECHA DE CONTRATO', 'TIPO CONTRATO ANTIC/VENC.', 'CIUDAD', 'DEPARTAMENTO',
                    'NÚMERO TELEFONO', 'DIRECCION', 'EMAIL']
    diff_req = set(req_columns) - set(df.columns.to_list())
    if len(diff_req) > 0:
        raise Exception( 'Error: Columnas Obligatorias - {}'.format(','.join(list(diff_req))))

    ### ~ ERRORS
    df_isna_cedula = df[df['NIT'].isna()].copy()
    df_isna_cedula['error'] = 'CAMPO Número de Identificación OBLIGATORIO'

    # Quitar filas que tengan algun valor vacio de las siguientes columnas
    columnas_a_validar = ['NIT']
    df = df.dropna(subset=columnas_a_validar)
    if len(df) == 0:
      self.upload.observations = 'Observacion: No se encontraron Clientes'
      self.upload.visibility_error = True
      self.upload.state = "finalizado"
      self.upload.save()
      return

    df_clients = df.copy()
    df_domegraficos = df.copy()


    df_clients = df_clients.rename(columns={
      'LLAVE': 'key',
      'NIT': 'identification',
      'RAZON SOCIAL': 'nombre_completo',
      'COLLECTOR NAME ADDRESS FINAL': 'collector_name_address_final',
      'CEDULA REPRESENTANTE LEGAL': 'legal_representative_id',
      'NOMBRE REPRESENTANTE LEGAL': 'legal_representative_first_name',
      'APELLIDO': 'legal_representative_last_name',
      'ESTADO DEL CLIENTE': 'client_status',
      'NO. CONTRATO': 'contract_number',
      'FECHA DE CONTRATO': 'contract_date',
      'TIPO CONTRATO ANTIC/VENC.': 'contract_type',


      'FACTURA': 'numero_obligacion',
      'VALOR DE LA FACTURA': 'invoice_amount',
      'HONORARIOS CASTIGO': 'write_off_fees',
      'TOTAL INTERESES NORMAL': 'total_regular_interest',
      'TOTAL HONORARIOS': 'total_fees',
      'TOTAL DEUDA': 'total_firmado',
      'TOTAL DEUDA': 'total_firmado',
      'FECHA DE EMISIÓN': 'issue_date',
      'FECHA DE VENCIMENTO': 'due_date',
      'ASESOR': 'advisor',
      'MEJOR GESTION ULTIMO TRIMESTRE': 'best_management_last_quarter',
      'DÍAS VENC.': 'days_overdue',
      'VIGENCIA DE LA FACTURA': 'invoice_validity',
      'MONEDA': 'currency',
      'MORA MÁXIMA DEL CLIENTE': 'max_customer_delay',
      'ASIGNACION': 'assignment',
    })

    # Agregar columna de total_deuda_inicial igual a total_firmado para tener el valor original de la deuda al momento del cargue y no perderlo con los pagos aplicados
    df_clients['total_deuda_inicial'] = df_clients['total_firmado']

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
    df_clients['contract_date'] = pd.to_datetime(df_clients['contract_date'], errors='coerce') if 'contract_date' in df_clients.columns else None

    # ~ Pasar Datos NaT a None, da error con los NaT
    df_clients.replace({pd.NaT: None}, inplace=True)

    # ~ Clientes En DB
    clients = pd.DataFrame(Clients.objects.all().values('identification'))

    columns_clients = [
      'key',
      'identification',
      'nombre_completo',
      'collector_name_address_final',
      'legal_representative_id',
      'legal_representative_first_name',
      'legal_representative_last_name',
      'client_status',
      'contract_number',
      'contract_date',
      'contract_type',
    ]

    # ~ Si hay datos en DB(clients) comparamos info para sacar clientes nuevos y continuar
    if len(clients) != 0:
      df_clients = df_clients.merge(clients, how='outer', indicator=True)

      # * Clientes Antiguos para actualizar - df_clients_dbtxt
      df_clients_dbtxt = df_clients[df_clients['_merge'] == 'both']
      df_clients_dbtxt = df_clients_dbtxt.drop(columns=['_merge'])

      # * Clientes Nuevos - df_clients
      df_clients_new = df_clients[df_clients['_merge'] == 'left_only']
      df_clients_new = df_clients_new.drop(columns=['_merge'])

      # * Clientes en DB pero no en el cargue - actualizar state_gestion a 0
      df_clients_not_in_file = df_clients[df_clients['_merge'] == 'right_only']
      if len(df_clients_not_in_file) > 0:
        df_clients_not_in_file = df_clients_not_in_file.drop(columns=['_merge'])
        client_list_not_in_file = Clients.objects.filter(identification__in=df_clients_not_in_file['identification'].unique().tolist()).order_by('identification')
        client_df_not_in_file = pd.DataFrame(list(client_list_not_in_file.values("identification"))) if len(list(client_list_not_in_file.values())) > 0 else pd.DataFrame(columns=["identification"])
        client_df_not_in_file["clients_model"] = client_list_not_in_file
        df_clients_not_in_file = df_clients_not_in_file.merge(client_df_not_in_file, how="left")
        
        # Actualizar state_gestion a 0
        df_clients_not_in_file['state_gestion'] = 0
        df_clients_not_in_file['updated_at'] = timezone.now()
        for idx, cliente in df_clients_not_in_file.iterrows():
          cliente.clients_model.state_gestion = 0
          cliente.clients_model.updated_at = timezone.now()

        
        self.bulk_update(
          df_clients_not_in_file[['state_gestion', 'updated_at', 'clients_model']],
          Clients,
          ['state_gestion', 'updated_at'],
          "clients_model"
        )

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
        cliente.clients_model.state_gestion = 1

      self.bulk_update(
        df_clients_dbtxt[columns_clients + ['updated_at', 'clients_model']],
        Clients,
        columns_clients + ['state_gestion', 'updated_at'],
        "clients_model"
      )
    else:
      # Si no hay clientes en DB, todos los clientes del archivo son nuevos
      df_clients_new = df_clients.copy()

    # ~ Insertar Clients
    self.bulk_create(df_clients_new[columns_clients + ['created_at', 'updated_at']], Clients, columns_clients + ['created_at', 'updated_at'])


    ### *** DUES ***
    # ~ Dues En DB
    dues = pd.DataFrame(Dues.objects.all().values('numero_obligacion', 'state'))


    # ~ Definir titulos de columnas segun la Tabla para su manejo, indice y tipo no son de la tabla
    columns_dues_df = [
      'identification',
      'numero_obligacion',
      'invoice_amount',
      'write_off_fees',
      'total_regular_interest',
      'total_fees',
      'total_firmado',
      'issue_date',
      'due_date',
      'advisor',
      'best_management_last_quarter',
      'days_overdue',
      'invoice_validity',
      'currency',
      'max_customer_delay',
      'assignment',
      'total_deuda_inicial',
    ]


    # Quitar filas de numero_obligacion vacias
    df_dues = df_dues.dropna(subset=['numero_obligacion'])

    df_dues = df_dues[columns_dues_df]

    # ~ Asginar Fechas created_at - updated_at, eliminar caracter de la Identification y Identifications vacias
    df_dues['created_at'] = timezone.now()
    df_dues['updated_at'] = timezone.now()
    # Quitar espacios a los lados de numero_obligacion
    df_dues['numero_obligacion'] = df_dues['numero_obligacion'].str.strip()

    # ~ Separar identification vacias del sf
    df_dues = df_dues[df_dues['identification'] != ''].replace([np.nan], [None])

    # ~ Quitar duplicados
    df_dues = df_dues.drop_duplicates(subset=['numero_obligacion'], keep='first')
    
    # ~ Resetear índice para evitar problemas en merge
    df_dues = df_dues.reset_index(drop=True)

    # ~ Formatear Fechas
    df_dues['issue_date'] = pd.to_datetime(df_dues['issue_date'], errors='coerce') if 'issue_date' in df_dues.columns else None
    # ~ Pasar Datos NaT a None, da error con los NaT
    df_dues.replace({pd.NaT: None}, inplace=True)

    # Segun la columna assignment asignar el tipo_cartera
    df_dues['tipo_cartera'] = df_dues['assignment'].apply(lambda x: 10 if str(x).strip().upper() == 'CASTIGO' else 9)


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
      # //Nueva columna Kevin Farias 05/03/2026 - HU: actualizar total_firmado para no perder la info de pagos aplicados
      columns_to_update.remove('total_firmado')
      columns_to_update.remove('total_deuda_inicial')

      # * Asignar modelo de cada due en DB al DataFrame para actualizar
      dues_list = Dues.objects.all().order_by('numero_obligacion')
      dues_df = pd.DataFrame(list(dues_list.values("numero_obligacion"))) if len(list(dues_list.values())) > 0 \
                                  else pd.DataFrame(columns=["numero_obligacion"])
      dues_df["dues_model"] = dues_list
      df_dues_dbtxt = df_dues_dbtxt.merge(dues_df , how="left")

      # Tomar solo las deudas con state diferente a 195 y 188
      df_dues_dbtxt = df_dues_dbtxt[~df_dues_dbtxt['state'].isin([195, 188])]

      # * Actualizar campos
      for idx,due in df_dues_dbtxt.iterrows():
        for column in columns_to_update:
          setattr(due.dues_model, column, due[column])
        due.dues_model.updated_at = timezone.now()
        due.dues_model.state = due['state']
        due.dues_model.tipo_cartera = due['tipo_cartera']

      self.bulk_update(
        df_dues_dbtxt,
        Dues,
        columns_to_update + ['updated_at', 'state', 'tipo_cartera'],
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
    df_dues['state'] = 186
    df_dues = df_dues[columns_dues_df + ['client_id', 'state', 'tipo_cartera', 'created_at', 'updated_at']]
    df_dues = df_dues.drop(columns=['identification'])
    self.bulk_create(df_dues, Dues, df_dues.columns)


    ### Demograficos
    ### ADDRESSES
    df_addresses = df_domegraficos.copy()
    df_addresses = df_addresses.rename(columns={
      'NIT': 'identification',
      'DIRECCION': 'direccion',
      'CIUDAD': 'ciudad',
      'DEPARTAMENTO': 'departamento',
    })

    # Quitar filas que tengan algun valor vacio de las siguientes columnas
    columnas_a_validar = ['identification', 'direccion']
    df_addresses = df_addresses.dropna(subset=columnas_a_validar)

    # Si ciudad o departamento es NaN asignar 'NO ESPECIFICADO'
    df_addresses['ciudad'] = df_addresses['ciudad'].fillna('NO ESPECIFICADO')
    df_addresses['departamento'] = df_addresses['departamento'].fillna('NO ESPECIFICADO')

    # ~ Realizar strip a las direcciones, ciudades y departamentos
    df_addresses['direccion'] = df_addresses['direccion'].str.strip()
    df_addresses['ciudad'] = df_addresses['ciudad'].str.strip()
    df_addresses['departamento'] = df_addresses['departamento'].str.strip()
    
    # ~ Asginar Fechas created_at - updated_at y demas
    df_addresses['created_at'] = timezone.now()
    df_addresses['updated_at'] = timezone.now()
    df_addresses['estado'] = 'ACTIVA'

    # ~ Separar identification vacias del sf
    df_addresses = df_addresses[df_addresses['identification'] != ''].replace([np.nan], [None])
    # ~ Quitar duplicados
    df_addresses = df_addresses.drop_duplicates(subset=['identification', 'direccion'], keep='first')
    # ~ Resetear índice para evitar problemas en merge
    df_addresses = df_addresses.reset_index(drop=True)
    # ~ Asignar client_id - FOREIGN KEY
    clients_list = Clients.objects.filter(identification__in = df_addresses['identification'].unique().tolist()).order_by('identification')
    clients_df = pd.DataFrame(list(clients_list.values('id', "identification"))) if len(list(clients_list.values())) > 0 \
                                else pd.DataFrame(columns=['id', "identification"])
    df_addresses = df_addresses.merge(clients_df, how="left", left_on="identification", right_on="identification")
    df_addresses.rename(columns={"id": "client_id"}, inplace=True)

    df_addresses = df_addresses[df_addresses['client_id'].notna()]
    df_addresses['client_id'] = df_addresses['client_id'].astype(int)

    columns_addresses = [
      'client_id',
      'direccion',
      'ciudad',
      'departamento',
      'estado',
      'created_at',
      'updated_at',
    ]


    ### Validar si la direccion ya existe para el cliente y no insertarla
    addresses = pd.DataFrame(Addresses.objects.all().values('client_id', 'direccion'))
    if len(addresses) != 0:
      df_addresses = df_addresses.merge(addresses, how='left', on=['client_id', 'direccion'], indicator=True)
      df_addresses = df_addresses[df_addresses['_merge'] == 'left_only'].drop(columns=['_merge'])

    self.bulk_create(df_addresses[columns_addresses], Addresses, columns_addresses)




    ### Emails
    df_emails = df_domegraficos.copy()
    df_emails = df_emails.rename(columns={
      'NIT': 'identification',
      'EMAIL': 'email',
    })

    # Quitar filas que tengan algun valor vacio de las siguientes columnas
    columnas_a_validar = ['identification', 'email']
    df_emails = df_emails.dropna(subset=columnas_a_validar)
    # ~ Asginar Fechas created_at - updated_at y demas
    df_emails['created_at'] = timezone.now()
    df_emails['updated_at'] = timezone.now()

    # ~ Realizar strip a los emails
    df_emails['email'] = df_emails['email'].str.strip()

    # Si el valor es 0 en email, quitar esa fila
    df_emails = df_emails[df_emails['email'] != '0']

    # ~ Separar identification vacias del sf
    df_emails = df_emails[df_emails['identification'] != ''].replace([np.nan], [None])
    # ~ Quitar duplicados
    df_emails = df_emails.drop_duplicates(subset=['identification', 'email'], keep='first')
    # ~ Resetear índice para evitar problemas en merge
    df_emails = df_emails.reset_index(drop=True)
    # ~ Asignar client_id - FOREIGN KEY
    clients_list = Clients.objects.filter(identification__in = df_emails['identification'].unique().tolist()).order_by('identification')
    clients_df = pd.DataFrame(list(clients_list.values('id', "identification"))) if len(list(clients_list.values())) > 0 \
                                else pd.DataFrame(columns=['id', "identification"])
    df_emails = df_emails.merge(clients_df, how="left", left_on="identification", right_on="identification")
    df_emails.rename(columns={"id": "client_id"}, inplace=True)

    df_emails = df_emails[df_emails['client_id'].notna()]
    df_emails['client_id'] = df_emails['client_id'].astype(int)

    columns_emails = [
      'client_id',
      'email',
      'created_at',
      'updated_at',
    ]
    ### Validar si el email ya existe para el cliente y no insertarlo
    emails = pd.DataFrame(Emails.objects.all().values('client_id', 'email'))
    if len(emails) != 0:
      df_emails = df_emails.merge(emails, how='left', on=['client_id', 'email'], indicator=True)
      df_emails = df_emails[df_emails['_merge'] == 'left_only'].drop(columns=['_merge'])

    self.bulk_create(df_emails[columns_emails], Emails, columns_emails)



    ### Phones
    df_phones = df_domegraficos.copy()
    df_phones = df_phones.rename(columns={
      'NIT': 'identification',
      'NÚMERO TELEFONO': 'telefono',
    })
    # Quitar filas que tengan algun valor vacio de las siguientes columnas
    columnas_a_validar = ['identification', 'telefono']
    df_phones = df_phones.dropna(subset=columnas_a_validar)
    # ~ Asginar Fechas created_at - updated_at y demas
    df_phones['created_at'] = timezone.now()
    df_phones['updated_at'] = timezone.now()
    # ~ Realizar strip a los telefonos
    df_phones['telefono'] = df_phones['telefono'].str.strip()
    # ~ Separar identification vacias del sf
    df_phones = df_phones[df_phones['identification'] != ''].replace([np.nan], [None])
    # ~ Quitar duplicados
    df_phones = df_phones.drop_duplicates(subset=['identification', 'telefono'], keep='first')
    # ~ Resetear índice para evitar problemas en merge
    df_phones = df_phones.reset_index(drop=True)
    # ~ Asignar client_id - FOREIGN KEY\
    clients_list = Clients.objects.filter(identification__in = df_phones['identification'].unique().tolist()).order_by('identification')
    clients_df = pd.DataFrame(list(clients_list.values('id', "identification"))) if len(list(clients_list.values())) > 0 \
                                else pd.DataFrame(columns=['id', "identification"])
    df_phones = df_phones.merge(clients_df, how="left", left_on="identification", right_on="identification")
    df_phones.rename(columns={"id": "client_id"}, inplace=True)
    df_phones = df_phones[df_phones['client_id'].notna()]
    df_phones['client_id'] = df_phones['client_id'].astype(int)

    df_phones['indicativo'] = '0'
    df_phones['codigo_pais'] = '57'
    df_phones['estado'] = 'BUENO'

    # Definir telephone_type_id segun el tamaño del telefono
    df_phones['telefono'] = df_phones['telefono'].str.replace(' ', '').str.replace('-', '')
    df_phones['telefono'] = df_phones['telefono'].str.strip()
    df_phones = df_phones[df_phones['telefono'] != '']
    df_phones['telefono'] = df_phones['telefono'].astype(str)
    df_phones['telefono_length'] = df_phones['telefono'].str.len()
    df_phones['telephone_type_id'] = df_phones['telefono_length'].apply(lambda x: 58 if x <= 7 else 57)
    df_phones = df_phones.drop(columns=['telefono_length'])

    columns_phones = [
      'client_id',
      'telefono',
      'codigo_pais',
      'indicativo',
      'estado',
      'created_at',
      'updated_at',
      'telephone_type_id',
    ]

    ### Validar si el telefono ya existe para el cliente y no insertarlo
    phones = pd.DataFrame(Phones.objects.all().values('client_id', 'telefono'))
    if len(phones) != 0:
      df_phones = df_phones.merge(phones, how='left', on=['client_id', 'telefono'], indicator=True)
      df_phones = df_phones[df_phones['_merge'] == 'left_only'].drop(columns=['_merge'])

    self.bulk_create(df_phones[columns_phones], Phones, columns_phones)