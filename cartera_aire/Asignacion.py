from cartera_aire.models import Clients,Dues,Addresses,Phones,Strategies,Assignments,Uploads
from miosv2_etl.Load import Load
from django.utils import timezone
import pandas as pd
import sys
import os

class Asignacion(Load):
    def load( self):
        try:
            df = pd.read_excel( self.upload.file )
            
            # check requierd excel columns
            req_columns = ['ID_CAMPANA','TERRITORIAL','ZONA','PLAN','ALIADO_COMERCIAL','FECHA_ENTREGA','FECHA_CREACION','FECHA_ACTUALIZADO'
                           ,'NIC','NIS','NIF','CLIENTE','ESTADO_SUMINISTRO','TARIFA','CODLOCAL','ITINERARIO','MUNICIPIO','CORREGIMIENTO',
                           'LOCALIDAD','DIRECCION','TIPO_MEDIDA','MEDIDO','MULTIFAM','NUM_MEDIDOR','MARCA_MEDIDOR','DEUDA_ENERGIA','DEUDA_TERCEROS',
                           'DEUDA_IRREG','TOTAL_FACTURAS','DEUDA_FINANCIADA_ENERGIA','DESC_PAGO_CONTADO','DESC_PAGO_FINANCIADO','TELEFONO',"TELEFONO 2",
                           "TELEFONO 3",'META_RECAUDO','TIPO_SUSPENSION','LINEA_ACCION','BACKOFFICE']
            diff_req = set(req_columns) - set(df.columns.to_list()) 
            if len(diff_req) > 0:
                self.upload.observations = "Missing excel columns {}".format( ",".join(list(diff_req)) )
                self.upload.state = "finalizado"
                self.upload.save()
                return

            #Check required post variables
            req_post = ["observations" ,"user_id","campaign_id","fecha_vigencia"]
            diff_req = set(req_post) - set(list(self.request.POST.keys())) 
            if len(diff_req) > 0:
                self.upload.observations = "Missing columns {}".format( ",".join(list(diff_req)) )
                self.upload.state = "finalizado"
                self.upload.save()
                return
            
            #Remove not integers and empty nics and generate file errors
            file_error_name         = "result_{}.csv".format(self.upload.id)
            filter_errors           = (df["NIC"].astype(str).str.isnumeric() != False) & (df["NIC"].notnull())
            df[ ~filter_errors].to_csv("cartera_aire/error_files/{}".format(file_error_name))
            self.upload.visibility_error = True if len(df[ ~filter_errors]) > 0 else False
            self.upload.file_errors      = file_error_name
            df                      = df[ filter_errors]
            df["NIC"]               = df["NIC"].astype("string")
            df["FECHA_ENTREGA"]     = pd.to_datetime(df["FECHA_ENTREGA"] ,format='%d/%m/%Y')
            df["FECHA_CREACION"]    = pd.to_datetime(df["FECHA_CREACION"] ,format='%d/%m/%Y')
            df["FECHA_ACTUALIZADO"] = pd.to_datetime(df["FECHA_ACTUALIZADO"] ,format='%d/%m/%Y')

            df      = df.drop_duplicates(subset=['NIC'])
            df      = df.fillna("")
            clients = Clients.objects.all()
            dues    = Dues.objects.all()


            #Get dt from databases
            df_dues    = pd.DataFrame(list(dues.values()))
            df_clients = pd.DataFrame(list(clients.values()))
            df_address = pd.DataFrame(list(Addresses.objects.all().values()))
            df_phones  = pd.DataFrame(list(Phones.objects.all().values()))
            

            #Creación de dataframes temporales si las tablas están vacías, para poder hacer los cruces
            df_clients  = pd.DataFrame({"identification":[] , "client_model":[]}) if df_clients.empty else  df_clients
            df_dues     = pd.DataFrame({"nic":[] , "due_model":[]}) if df_dues.empty else  df_dues
            df_phones   = pd.DataFrame({"phone":[] , "client_id":[]}) if df_phones.empty else  df_phones
            df_address  = pd.DataFrame({"address":[] , "client_id":[]}) if df_address.empty else  df_address
            
            
            # Save strategies
            strategy                  = Strategies()
            strategy.user_id          = self.request.POST.get("user_id")
            strategy.name             = self.request.POST.get("observations")
            strategy.campaign_id      = self.request.POST.get("campaign_id")
            strategy.strategy_type_id = 40
            strategy.fecha_vigencia   = self.request.POST.get("fecha_vigencia")
            strategy.created_at       = timezone.now()
            strategy.updated_at       = timezone.now()
            strategy.save()

            #Clients
            df_clients["client_model"]  =list(clients)
            df_clients["identification"] = df_clients["identification"].astype("string")
            df = df.merge( df_clients[["identification","client_model"]] , how = "left" , left_on = "NIC" , right_on = "identification" )
            self.insert_clients(df)
            df = df.drop(columns=["identification","client_model"])


            #Actualiza el df de clientes y hace el cruce con el cargue
            clients                      = Clients.objects.all()
            df_clients                   = pd.DataFrame(list(clients.values()))
            df_clients["identification"] = df_clients["identification"].astype("string")
            df                           = df.merge( df_clients[["identification","id"]] , how = "left" , left_on = "NIC" , right_on = "identification" )
            df                           = df.rename(columns = {"id":"client_id"})
            


            #Dues
            df_dues["due_model"]  =list(dues)
            df_dues["nic"]        = df_dues["nic"].astype("string")
            df                    = df.merge( df_dues[["nic","due_model"]] , how = "left" , left_on = "NIC" , right_on = "nic" )
            self.insert_dues(df ,self.request.POST.get("fecha_vigencia") )

            #phones
            df_phones["phone"]            = df_phones["phone"].astype("string")
            phone_list_columns            = ["TELEFONO","TELEFONO 2","TELEFONO 3"]
            for fld in phone_list_columns:
                df[fld]                       = df[fld].astype("string")
                df_ins_phones                 = df.merge( 
                                                    df_phones[["client_id","phone"]],
                                                    how      = "left",
                                                    left_on  = [fld,"client_id"],
                                                    right_on = ["phone","client_id"] )
                df_ins_phones                 = df_ins_phones[df_ins_phones["phone"].isnull()] \
                                                    [["client_id" ,fld ]].rename(columns = {fld:"phone"})
                df_ins_phones["user"]         = self.upload.user
                df_ins_phones["observations"] = "Asignación cliente"
                df_ins_phones["created_at"]   = timezone.now()
                df_ins_phones["updated_at"]   = timezone.now()
                
                Load.bulk_create( self, df_ins_phones,Phones , df_ins_phones.columns )

            

            #Address
            df_address["address"] = df_address["address"].astype("string")
            df["DIRECCION"]       = df["DIRECCION"].astype("string")
            df                    = df.merge( df_address[["client_id","address"]] , how = "left" , left_on = ["DIRECCION","client_id"] , right_on = ["address","client_id"] )
            self.insert_address(df , self.upload.user)

            #Assignments
            self.insert_assignments(df,strategy.id)
            self.upload.reg_act = len(df)
            self.upload.state = "finalizado"
            self.upload.save()
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]

            self.upload.observations = "{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) )
            self.upload.visibility_error = True
            self.upload.state = "finalizado"
            self.upload.save()


        
    
    def insert_clients(self , df ):
        data_list = []
        for index, data in df[df["identification"].isnull()].iterrows():
            if len(data_list) > 1000:
                print("Inserta!")
                Clients.objects.bulk_create(data_list)
                data_list = []

            tmp = Clients(
                completed_name   = data["CLIENTE"],
                identification   = data["NIC"],
                city             = data["MUNICIPIO"],
                created_at       = timezone.now(),
                updated_at       = timezone.now()
            )
            data_list.append( tmp )

        Clients.objects.bulk_create(data_list)


        data_list = []
        for index, data in df[df["identification"].notnull()].iterrows():
            if len(data_list) > 1000:    
                print("Actualiza!")
                Clients.objects.bulk_update(data_list , ["completed_name","city"])
                data_list = []
            tmp                = data["client_model"]
            tmp.completed_name = data["CLIENTE"]
            tmp.city           = data["MUNICIPIO"]
            data_list.append( tmp )

        Clients.objects.bulk_update(data_list , ["completed_name","city"])
            
    def insert_dues(self , df , fecha_vigencia):
        data_list = []
        list_update = ["campana","plan","aliado_comercial","fecha_entrega","fecha_creacion","fecha_actualizado","nis","nif","estado_suministro",
                    "tarifa","codlocal","itinerario","tipo_medida","medido","multifam","num_medidor","marca_medidor","deuda_energia","saldo","deuda_terceros",
                    "deuda_irreg","total_facturas","deuda_financiada_energia","desc_pago_contado","desc_pago_financiado","meta_recaudo","tipo_suspension",
                    "linea_accion","backoffice","fecha_vigencia","updated_at","deleted_at","state"]
        for index, data in df[df["due_model"].isnull()].iterrows():
            if len(data_list) > 1000:
                print("Inserta!")
                Dues.objects.bulk_create(data_list)
                data_list = []

            
            tmp = Dues(
                client_id                = data["client_id"],
                campana                  = data["ID_CAMPANA"] if data["ID_CAMPANA"] != "" else 0,
                plan                     = data["PLAN"],
                aliado_comercial         = data["ALIADO_COMERCIAL"],
                fecha_entrega            = data["FECHA_ENTREGA"],
                fecha_creacion           = data["FECHA_CREACION"],
                fecha_actualizado        = data["FECHA_ACTUALIZADO"],
                nic                      = data["NIC"],
                nis                      = data["NIS"],
                nif                      = data["NIF"],
                estado_suministro        = data["ESTADO_SUMINISTRO"],
                tarifa                   = data["TARIFA"],
                codlocal                 = data["CODLOCAL"],
                itinerario               = data["ITINERARIO"],
                tipo_medida              = data["TIPO_MEDIDA"],
                medido                   = data["MEDIDO"],
                multifam                 = data["MULTIFAM"],
                num_medidor              = data["NUM_MEDIDOR"],
                marca_medidor            = data["MARCA_MEDIDOR"],
                deuda_energia            = data["DEUDA_ENERGIA"],
                saldo                    = data["DEUDA_ENERGIA"],
                deuda_terceros           = data["DEUDA_TERCEROS"],
                deuda_irreg              = data["DEUDA_IRREG"],
                total_facturas           = data["TOTAL_FACTURAS"],
                deuda_financiada_energia = data["DEUDA_FINANCIADA_ENERGIA"],
                desc_pago_contado        = data["DESC_PAGO_CONTADO"] if data["DESC_PAGO_CONTADO"] != "" else 0,
                desc_pago_financiado     = data["DESC_PAGO_FINANCIADO"] if data["DESC_PAGO_FINANCIADO"] != "" else 0,
                meta_recaudo             = data["META_RECAUDO"],
                tipo_suspension          = data["TIPO_SUSPENSION"],
                linea_accion             = data["LINEA_ACCION"],
                backoffice               = data["BACKOFFICE"],
                state                    = "activa",
                fecha_vigencia           = fecha_vigencia,
                created_at               = timezone.now(),
                updated_at               = timezone.now()
            )
            data_list.append( tmp )

        Dues.objects.bulk_create(data_list)


        data_list = []
        for index, data in df[df["due_model"].notnull()].iterrows():
            if len(data_list) > 1000:    
                print("Actualiza!")
                Dues.objects.bulk_update(data_list , list_update )
                data_list = []

            tmp                          = data["due_model"]
            tmp.campana                  = data["ID_CAMPANA"] if data["ID_CAMPANA"] != "" else 0
            tmp.plan                     = data["PLAN"]
            tmp.aliado_comercial         = data["ALIADO_COMERCIAL"]
            tmp.fecha_entrega            = data["FECHA_ENTREGA"]
            tmp.fecha_creacion           = data["FECHA_CREACION"]
            tmp.fecha_actualizado        = data["FECHA_ACTUALIZADO"]
            tmp.nis                      = data["NIS"]
            tmp.nif                      = data["NIF"]
            tmp.estado_suministro        = data["ESTADO_SUMINISTRO"]
            tmp.tarifa                   = data["TARIFA"]
            tmp.codlocal                 = data["CODLOCAL"]
            tmp.itinerario               = data["ITINERARIO"]
            tmp.tipo_medida              = data["TIPO_MEDIDA"]
            tmp.medido                   = data["MEDIDO"]
            tmp.multifam                 = data["MULTIFAM"]
            tmp.num_medidor              = data["NUM_MEDIDOR"]
            tmp.marca_medidor            = data["MARCA_MEDIDOR"]
            tmp.deuda_energia            = data["DEUDA_ENERGIA"]
            tmp.saldo                    = data["DEUDA_ENERGIA"]
            tmp.deuda_terceros           = data["DEUDA_TERCEROS"]
            tmp.deuda_irreg              = data["DEUDA_IRREG"]
            tmp.total_facturas           = data["TOTAL_FACTURAS"]
            tmp.deuda_financiada_energia = data["DEUDA_FINANCIADA_ENERGIA"]
            tmp.desc_pago_contado        = data["DESC_PAGO_CONTADO"] if data["DESC_PAGO_CONTADO"] != "" else 0 
            tmp.desc_pago_financiado     = data["DESC_PAGO_FINANCIADO"] if data["DESC_PAGO_FINANCIADO"] != "" else 0
            tmp.meta_recaudo             = data["META_RECAUDO"]
            tmp.tipo_suspension          = data["TIPO_SUSPENSION"]
            tmp.linea_accion             = data["LINEA_ACCION"]
            tmp.backoffice               = data["BACKOFFICE"]
            tmp.fecha_vigencia           = fecha_vigencia
            tmp.updated_at               = timezone.now()
            tmp.deleted_at               = None
            tmp.state                    = "activa"
            data_list.append( tmp )

        
        Dues.objects.bulk_update(data_list , list_update)
    
    def insert_phones( self,df , user ):
        data_list = []
        for index, data in df[df["phone"].isnull()].iterrows():
            if len(data_list) > 1000:
                print("Inserta!")
                Phones.objects.bulk_create(data_list)
                data_list = []

            tmp = Phones(
                client_id    = data["client_id"],
                phone        = data["TELEFONO"],
                user         = user,
                observations = "Asignación cliente",
                created_at   = timezone.now(),
                updated_at   = timezone.now()
            )
            data_list.append( tmp )

        Phones.objects.bulk_create(data_list)

    def insert_address(self,df , user):
        data_list = []
        for index, data in df[df["address"].isnull()].iterrows():
            if len(data_list) > 1000:
                print("Inserta!")
                Addresses.objects.bulk_create(data_list)
                data_list = []

            tmp = Addresses(
                client_id        = data["client_id"],
                address          = data["DIRECCION"],
                localidad_id     = data["LOCALIDAD"],
                corregimiento_id = data["CORREGIMIENTO"],
                municipio_id     = data["MUNICIPIO"],
                territorial_id   = data["TERRITORIAL"],
                user             = user,
                created_at       = timezone.now(),
                updated_at       = timezone.now()
            )
            data_list.append( tmp )

        Addresses.objects.bulk_create(data_list)
    
    def insert_assignments(self,df,strategy_id):
        data_list = []
        for index, data in df.iterrows():
            if len(data_list) > 1000:
                print("Inserta!")
                Assignments.objects.bulk_create(data_list)
                data_list = []

            tmp = Assignments(
                obligation         = data["NIC"],
                strategy_id        = strategy_id,
                client_id          = data["client_id"],
                state_id           = 147,
                created_at         = timezone.now(),
                updated_at         = timezone.now()
            )
            data_list.append( tmp )

        Assignments.objects.bulk_create(data_list)