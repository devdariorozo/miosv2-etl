from miosv2_etl.Load import Load
from django.utils import timezone
import numpy as np
import pandas as pd
import sys
import os
from cartera_directv.models import Clients, Addresses, Emails, Phones, Dues
from django.core.files.storage import FileSystemStorage
from datetime import date, timedelta
import calendar


import environ

env = environ.Env()
environ.Env.read_env()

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
            self.upload.observations = "{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) )[0:240]
            print("{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) ))
            self.upload.visibility_error = True
            self.upload.state = "finalizado"
            self.upload.save()

    def process(self):
        df = pd.read_excel( self.upload.file )
        df['error'] = None

        # ! #Verifica campos obligatorios
        req_columns = ["NroCliente","NroWO","WOType","RazonCreacion","ServiceCreacion","SubType","Clasificacion","IRD_MODEM","CodInstalador",
        "NombreInstalador","CodInstaladorPadre","NombreInstaladorPadre","CodDealer","NombreDealer","CodigoDealerPadre","DealerPadre",
        "EstadoWO","FechaCreacionWO","FechaCumplimiento","FechaultimoAgendamiento","FechaultimaAsignacion","Textbox16","Atraso_CT_WO",
        "Atraso_CT_SP","AccionTomada","Fecha_1_Pasaje_Terminada","EstadoCliente","TipoCliente","ApellidoNombre","DNI","DireccionIns",
        "ExtraIns","X","Y","T","CPIns","LocalidadIns","ProvinciaIns","INDICATIVOS","TelefonoParticularIns","TEL REV 1","TelefonoLaboralIns",
        "TEL REV 2","FaxInstalacion","TEL REV 3","Fax2Instalacion","TEL REV 4","Email_Inst","DireccionFac","ExtraFac","CPFac","LocalidadFact",
        "ProvinciaFac","TelefonoParticularFac","TEL REV 5","TelefonoLaboralFac","TEL REV 6","FaxFac","TEL REV 7","Fax2Fac","TEL REV 8",
        "Email_Fact","Observacion","Modelo","NroSerie","NroSC","FODescription","TIPO DE CLIENTE FINAL"]

        df_filtrado = df[df['NroCliente'].isna()]
        df_filtrado["error"] = "NroCliente No encontrado"
        df_filtrado = pd.concat([df_filtrado, df[df['FechaCreacionWO'].isna()]], ignore_index=True) if len(df[df['FechaCreacionWO'].isna()]) > 0 else df_filtrado
        df_filtrado['error'] = df_filtrado['error'].replace([None], ['FechaCreacionWO No encontrado'])
        df_filtrado = pd.concat([df_filtrado, df[df['ApellidoNombre'].isna()]], ignore_index=True) if len(df[df['ApellidoNombre'].isna()]) > 0 else df_filtrado
        df_filtrado['error'] = df_filtrado['error'].replace([None], ['ApellidoNombre No encontrado'])
        df_filtrado = pd.concat([df_filtrado, df[df['DNI'].isna()]], ignore_index=True) if len(df[df['DNI'].isna()]) > 0 else df_filtrado
        df_filtrado['error'] = df_filtrado['error'].replace([None], ['DNI No encontrado'])
        df_filtrado = pd.concat([df_filtrado, df[df['INDICATIVOS'].isna()]], ignore_index=True) if len(df[df['INDICATIVOS'].isna()]) > 0 else df_filtrado
        df_filtrado['error'] = df_filtrado['error'].replace([None], ['INDICATIVOS No encontrado'])
        df_filtrado = pd.concat([df_filtrado, df[df['Modelo'].isna()]], ignore_index=True) if len(df[df['Modelo'].isna()]) > 0 else df_filtrado
        df_filtrado['error'] = df_filtrado['error'].replace([None], ['Modelo No encontrado'])
        df_filtrado = pd.concat([df_filtrado, df[df['NroSerie'].isna()]], ignore_index=True) if len(df[df['NroSerie'].isna()]) > 0 else df_filtrado
        df_filtrado['error'] = df_filtrado['error'].replace([None], ['NroSerie No encontrado'])

        diff_req = set(req_columns) - set(df.columns.to_list())
        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )


        df = df.dropna(subset=['NroCliente', 'FechaCreacionWO', 'ApellidoNombre', 'DNI', 'Modelo', 'NroSerie'])
        df = df.drop(columns=['error'])


        ### *** CLIENTS ***
        # ~ Clientes En DB
        clients = pd.DataFrame(Clients.objects.all().values('client_number', 'identification'))

        df_clients = df[["NroCliente", "DNI", "ApellidoNombre", "TipoCliente", "ProvinciaIns", "EstadoCliente"]]
        nuevas_columns_clients = {
            'DNI': 'identification',
            'NroCliente': 'client_number',
            'ApellidoNombre': 'completed_name',
            'TipoCliente': 'type_client',
            'ProvinciaIns': 'city',
            'EstadoCliente': 'state_client'
        }

        df_clients = df_clients.rename(columns=nuevas_columns_clients)
        df_clients['created_at'] = timezone.now()
        df_clients['updated_at'] = timezone.now()

        # ~ Separar identification vacias del sf
        df_clients = df_clients[df_clients['identification'] != ''].replace([np.nan], [None])
        # ~ Quitar duplicados
        # df_clients = df_clients.drop_duplicates(subset=['identification'], keep='first')

        if len(clients) != 0:
            clients['identification'] = clients['identification'].astype('int64')
            df_clients['client_number'] = df_clients['client_number'].astype(str)
            df_clients = df_clients.merge(clients, how='left', on=['identification', 'client_number'], indicator=True)

            # * Clientes Antiguos para actualizar - df_clients_dbtxt
            df_clients_dbtxt = df_clients[df_clients['_merge'] == 'both']
            df_clients_dbtxt = df_clients_dbtxt.drop(columns=['_merge'])

            # * Clientes Nuevos - df_clients
            df_clients = df_clients[df_clients['_merge'] == 'left_only'].drop(columns=['_merge'])

            # ~ Validar si de los nuevos el client_number y identification son diferentes a los de DB
            df_clients_ident_exist = df_clients.merge(clients['identification'], how='left', on=['identification'], indicator=True)
            df_clients_ident_exist_insert = df_clients_ident_exist
            df_clients_ident_exist = df_clients_ident_exist.rename(columns={'client_number': 'NroCliente'})
            df_clients_ident_exist = df_clients_ident_exist[['NroCliente', '_merge']]
            df_clients_ident_exist = df_clients_ident_exist[df_clients_ident_exist['_merge'] == 'both']
            df_clients_ident_exist['error'] = None


            df_filtrado = df_filtrado[["NroCliente","error"]]
            df_filtrado = pd.concat([df_filtrado, df_clients_ident_exist[["NroCliente","error"]]], ignore_index=True) if len(df_clients_ident_exist[df_clients_ident_exist['_merge'] == 'both']) > 0 else df_filtrado
            df_filtrado['error'] = df_filtrado['error'].replace([None], ['La identificacion ya tiene un Numero de Cliente asginado'])


            df_clients_nclient_exist = df_clients.merge(clients['client_number'], how='left', on=['client_number'], indicator=True)
            df_clients_nclient_exist_insert = df_clients_nclient_exist
            df_clients_nclient_exist = df_clients_nclient_exist.rename(columns={'client_number': 'NroCliente'})
            df_clients_nclient_exist = df_clients_nclient_exist[['NroCliente', '_merge']]
            df_clients_nclient_exist = df_clients_nclient_exist[df_clients_nclient_exist['_merge'] == 'both']
            df_clients_nclient_exist['error'] = None


            merged_df = pd.merge(df_clients_ident_exist_insert, df_clients_nclient_exist_insert, on=['client_number', 'identification', '_merge'], how='inner')
            merged_df = merged_df[merged_df['_merge'] == 'left_only']
            merged_df = merged_df[['client_number', 'identification']]

            df_filtrado = df_filtrado[["NroCliente","error"]]
            df_filtrado = pd.concat([df_filtrado, df_clients_nclient_exist[["NroCliente","error"]]], ignore_index=True) if len(df_clients_nclient_exist[df_clients_nclient_exist['_merge'] == 'both']) > 0 else df_filtrado
            df_filtrado['error'] = df_filtrado['error'].replace([None], ['El Numero Cliente ya esta asignado a otra identificacion'])


            df_clients = df_clients.merge(merged_df, how='left', on=['client_number', 'identification'], indicator=True)
            df_clients = df_clients[df_clients['_merge'] == 'both'].drop(columns=['_merge'])
            df_clients['state_gestion'] = '1'
            df_clients['administrative_status'] = '1'
            df_clients['tiempo_vigente'] = '1'


            # * Columnas que se van a actualizar
            columns_to_update = df_clients_dbtxt.columns.tolist()
            columns_to_update.remove('identification')
            columns_to_update.remove('created_at')

            # * Asignar modelo de cada cliente en DB al DataFrame para actualizar
            client_list = Clients.objects.all().order_by('identification')
            client_df = pd.DataFrame(list(client_list.values("identification"))) if len(list(client_list.values())) > 0 \
                                        else pd.DataFrame(columns=["identification"])
            client_df["clients_model"] = client_list
            df_clients_dbtxt['identification'] = df_clients_dbtxt['identification'].astype(str)

            df_clients_dbtxt = df_clients_dbtxt.merge(client_df, how="left")

            # * Actualizar campos
            for idx, cliente in df_clients_dbtxt.iterrows():
                for column in columns_to_update:
                    setattr(cliente.clients_model, column, cliente[column])
                cliente.clients_model.updated_at = timezone.now()

            self.bulk_update(
                df_clients_dbtxt,
                Clients,
                columns_to_update,
                "clients_model"
            )

        self.bulk_create(
            df_clients,
            Clients,
            df_clients.columns
        )

        clients_qry = Clients.objects.filter(identification__in = df_clients['identification'].tolist()).values("id","identification")
        clients_inserted = pd.DataFrame(clients_qry) if clients_qry.count() > 0 else  pd.DataFrame( columns = ["identification","id"])
        clients_inserted['identification'] = clients_inserted['identification'].astype('int64')

        ### *** ADDRESSES ***
        df_addresses = df[["DNI", "DireccionIns", "ProvinciaIns", 'ExtraIns', 'X', 'Y', 'T', 'LocalidadIns',
        'DireccionFac', 'ExtraFac', 'LocalidadFact', 'ProvinciaFac']]
        # df_addresses = df[["DNI", "DireccionIns", "ExtraIns", "X", "Y", "T", "LocalidadIns", "DireccionFac", "ExtraFac", "LocalidadFact", "ProvinciaFac"]]
        nuevas_columns_addresses = {
            'DNI': 'identification',
            'DireccionIns': 'address',
            'LocalidadIns': 'city',
            'ExtraIns': 'extra_ins',
            'X': 'x',
            'Y': 'y',
            'T': 't',
            'ProvinciaIns': 'province',
            'DireccionFac': 'fac_address',
            'ExtraFac': 'extra_fac',
            'LocalidadFact': 'locality_fac',
            'ProvinciaFac': 'province_fac',
        }

        df_addresses = df_addresses.rename(columns=nuevas_columns_addresses)
        df_addresses['identification'] = df_addresses['identification'].astype('int64')
        df_addresses['created_at'] = timezone.now()

        df_addresses = df_addresses[df_addresses['identification'] != ''].replace([np.nan], [None])
        df_addresses = df_addresses.drop_duplicates(subset=['identification'], keep='first')

        # ~ Asignar client_id de cada address - FOREIGN KEY
        df_addresses['client_id'] = df_addresses['identification'].map(clients_inserted.set_index('identification')['id'])
        df_addresses = df_addresses.drop(columns = ['identification'])
        df_addresses = df_addresses[df_addresses['client_id'].notna()]
        df_addresses['client_id'] = df_addresses['client_id'].astype(int)


        # ~ Insertar Addresses
        self.bulk_create(df_addresses, Addresses, df_addresses.columns)

        ### *** EMAILS ***
        df_emails = df[["DNI", "Email_Inst", "Email_Fact"]]

        nuevas_columns_emails = {
            'DNI': 'identification',
        }
        df_emails = df_emails.rename(columns=nuevas_columns_emails)
        df_emails['created_at'] = timezone.now()

        df_emails = df_emails[df_emails['identification'] != ''].replace([np.nan], [None])
        df_emails = df_emails.drop_duplicates(subset=['identification'], keep='first')
        df_emails['identification'] = df_emails['identification'].astype('int64')

        # ~ Asignar client_id de cada emails - FOREIGN KEY
        df_emails['client_id'] = df_emails['identification'].map(clients_inserted.set_index('identification')['id'])
        df_emails = df_emails.drop(columns = ['identification'])
        df_emails = df_emails[df_emails['client_id'].notna()]
        df_emails['client_id'] = df_emails['client_id'].astype(int)

        df_emails_insert = pd.DataFrame({'email': [None], 'client_id': [None], 'created_at': [None]})
        for index, row in df_emails.iterrows():
            for column in ["Email_Inst", "Email_Fact"]:
                df_emails_insert = pd.concat([df_emails_insert, pd.DataFrame({'email': row[column], 'client_id': [row['client_id']], 'created_at': [row['created_at']]})], ignore_index=True)

        df_emails_insert = df_emails_insert[df_emails_insert['email'].notna()]

        # ~ Insertar Emails
        self.bulk_create(df_emails_insert, Emails, df_emails_insert.columns)


        ### *** PHONES ***

        df_phones = df[["DNI", "INDICATIVOS", "TEL REV 1", "TEL REV 2", "TEL REV 3", "TEL REV 4", "TEL REV 5", "TEL REV 6", "TEL REV 7", "TEL REV 8"]]

        nuevas_columns_phones = {
            'DNI': 'identification',
        }

        df_phones = df_phones.rename(columns=nuevas_columns_phones)
        df_phones['created_at'] = timezone.now()

        df_phones = df_phones[df_phones['identification'] != ''].replace([np.nan], [None])
        df_phones = df_phones.drop_duplicates(subset=['identification'], keep='first')
        df_phones['identification'] = df_phones['identification'].astype('int64')

        # ~ Asignar client_id de cada phones - FOREIGN KEY
        df_phones['client_id'] = df_phones['identification'].map(clients_inserted.set_index('identification')['id'])
        df_phones = df_phones.drop(columns = ['identification'])
        df_phones = df_phones[df_phones['client_id'].notna()]
        df_phones['client_id'] = df_phones['client_id'].astype(int)

        df_phones_insert = pd.DataFrame({'phone': [None], 'city_id': [None], 'client_id': [None], 'created_at': [None]})
        for index, row in df_phones.iterrows():
            for column in ["TEL REV 1", "TEL REV 2", "TEL REV 3", "TEL REV 4", "TEL REV 5", "TEL REV 6", "TEL REV 7", "TEL REV 8"]:
                if len(str(row[column])) > 5:
                    df_phones_insert = pd.concat([df_phones_insert, pd.DataFrame({'phone': row[column], 'city_id': [row['INDICATIVOS']], 'client_id': [row['client_id']], 'created_at': [row['created_at']]})], ignore_index=True)

        df_phones_insert = df_phones_insert[df_phones_insert['phone'].notna()]
        df_phones_insert['phone'] = df_phones_insert['phone'].replace('-', '', regex=True)

        # ~ Insertar Phones
        self.bulk_create(df_phones_insert, Phones, df_phones_insert.columns)


        ### *** DUES ***
        dues = pd.DataFrame(Dues.objects.all().values('dni'))
        dues = dues  if len(dues) > 0 else pd.DataFrame(columns=['dni'])
        dues = dues[dues['dni'] != '']

        df_dues = df[[ 'NroCliente', "DNI", "NroWO", "WOType", "ServiceCreacion", "SubType", "Clasificacion", "IRD_MODEM", "CodInstalador", "NombreInstalador", "CodInstaladorPadre", "NombreInstaladorPadre", "CodDealer", "NombreDealer", "CodigoDealerPadre", "DealerPadre", "EstadoWO", "FechaCreacionWO", "FechaCumplimiento", "FechaultimoAgendamiento", "FechaultimaAsignacion", "Atraso_CT_WO", "Atraso_CT_SP", "AccionTomada", "Fecha_1_Pasaje_Terminada", "EstadoCliente", "ApellidoNombre", "CPIns", "CPFac", "Observacion", "Modelo", "NroSerie", "NroSC", "FODescription", "TIPO DE CLIENTE FINAL"]]

        nuevas_columns_dues = {
            'NroCliente': 'client_number',
            "DNI": 'identification',
            'NroWO': 'number_wo',
            'WOType': 'wot_type',
            'ServiceCreacion': 'service_creation',
            'SubType': 'subtype',
            'Clasificacion': 'classification',
            'IRD_MODEM': 'ird_modem',
            'CodInstalador': 'cod_installer',
            'NombreInstalador': 'name_installer',
            'CodInstaladorPadre': 'father_installer_cod',
            'NombreInstaladorPadre': 'father_installer_name',
            'CodDealer': 'cod_dealer',
            'NombreDealer': 'name_dealer',
            'CodigoDealerPadre': 'father_dealer_cod',
            'DealerPadre': 'dealer_father',
            'EstadoWO': 'status_wo',
            'FechaCreacionWO': 'creation_date_wo',
            'FechaCumplimiento': 'compliance_date',
            'FechaultimoAgendamiento': 'last_scheduling_date',
            'FechaultimaAsignacion': 'last_assignment_date',
            'Atraso_CT_WO': 'delay_ct_wo',
            'Atraso_CT_SP': 'delay_ct_sp',
            'AccionTomada': 'action_taken',
            'Fecha_1_Pasaje_Terminada': 'date_1_passage_completed',
            'EstadoCliente': 'client_status',
            'ApellidoNombre': 'name_lastname',
            'CPIns': 'cp_ins',
            'CPFac': 'cp_fac',
            'Observacion': 'observation',
            'Modelo': 'model',
            'NroSerie': 'serial_number',
            'NroSC': 'sc_number',
            'FODescription': 'fod_description',
            'TIPO DE CLIENTE FINAL': 'end_user_type'
        }
        df_dues = df_dues.rename(columns=nuevas_columns_dues)
        df_dues['created_at'] = timezone.now()
        df_dues['updated_at'] = timezone.now()
        df_dues['assigment_date'] = timezone.now()


        df_dues['creation_date_wo'] = pd.to_datetime(df_dues['creation_date_wo'], format='%d/%m/%Y')
        df_dues['compliance_date'] = pd.to_datetime(df_dues['compliance_date'], format='%d/%m/%Y')
        df_dues['last_scheduling_date'] = None
        df_dues['last_assignment_date'] = None
        df_dues['date_1_passage_completed'] = None

        # ~ Pasar Datos NaT a None, da error con los NaT
        df_dues.replace({pd.NaT: None}, inplace=True)
        registros_actualizados = 0
        # ~ Si hay datos en DB(dues) comparamos info para sacar dues nuevos y continuar
        if len(dues) != 0:
            df_dues = df_dues.rename(columns={'identification': 'dni'})
            df_dues['dni'] = df_dues['dni'].astype(str)
            dues['dni'] = dues['dni'].astype(str)
            df_dues = df_dues.merge(dues, how='left', indicator=True)
            df_dues = df_dues.rename(columns={'dni': 'identification'})

            # * Dues Antiguos para actualizar - df_dues_dbtxt
            df_dues_dbtxt = df_dues[df_dues['_merge'] == 'both']
            df_dues_dbtxt = df_dues_dbtxt.drop(columns=['_merge'])

            # * Dues Nuevos - df_dues
            df_dues = df_dues[df_dues['_merge'] == 'left_only'].drop(columns=['_merge'])

            # * Columnas que se van a actualizar
            columns_to_update = df_dues_dbtxt.columns.tolist()
            columns_to_update.remove('assigment_date')
            columns_to_update.remove('created_at')

            # * Asignar modelo de cada due en DB al DataFrame para actualizar
            dues_list = Dues.objects.all().order_by('dni')
            dues_df = pd.DataFrame(list(dues_list.values("dni"))) if len(list(dues_list.values())) > 0 \
                                        else pd.DataFrame(columns=["dni"])
            dues_df["dues_model"] = dues_list
            df_dues_dbtxt = df_dues_dbtxt.rename(columns={'identification': 'dni'})
            df_dues_dbtxt['dni'] = df_dues_dbtxt['dni'].astype(str)
            dues_df['dni'] = dues_df['dni'].astype(str)

            df_dues_dbtxt = df_dues_dbtxt.merge(dues_df , how="left")
            df_dues_dbtxt = df_dues_dbtxt[df_dues_dbtxt['dues_model'].notna()]

            # * Actualizar campos
            df_dues_dbtxt['status_wo'] = 'pendiente'
            columns_to_update.remove('identification')

            df_clients_dbtxt['client_number'] = df_clients_dbtxt['client_number'].astype(str)
            df_clients_dbtxt = df_clients_dbtxt.drop(columns = ['created_at', 'updated_at'])
            df_clients_dbtxt = df_clients_dbtxt.rename(columns={'identification': 'dni'})
            df_dues_dbtxt['client_number'] = df_dues_dbtxt['client_number'].astype(str)
            df_dues_dbtxt = pd.merge(df_dues_dbtxt, df_clients_dbtxt, on=['client_number', 'dni'], how='inner')


            columns_to_update.remove('client_number')
            df_dues_dbtxt = df_dues_dbtxt.drop(columns = ['client_number'])
            for idx,due in df_dues_dbtxt.iterrows():
                for column in columns_to_update:
                    setattr(due.dues_model, column, due[column])
                due.dues_model.updated_at = timezone.now()

            registros_actualizados = len(df_dues_dbtxt)
            self.bulk_update(
                df_dues_dbtxt,
                Dues,
                columns_to_update,
                "dues_model"
            )


        # ~ Asignar client_id de cada dues - FOREIGN KEY
        clients_qry = pd.DataFrame(Clients.objects.all().values('id', 'identification'))
        df_dues['client_id'] = df_dues['identification'].map(clients_qry.set_index('identification')['id'])
        df_dues = df_dues.rename(columns={'identification': 'dni'})
        df_dues = df_dues[df_dues['client_id'].notna()]
        df_dues['client_id'] = df_dues['client_id'].astype(int)


        df_dues['status_wo'] = 'pendiente'
        df_dues = df_dues.drop(columns = ['client_number'])

        # ~ Insertar Dues
        self.bulk_create(df_dues, Dues, df_dues.columns)


        self.upload.reg_act = len(df_dues) + registros_actualizados
        errors = df_filtrado[["NroCliente","error"]]
        # print(errors)
        self.save_error_log(errors)

        pass
