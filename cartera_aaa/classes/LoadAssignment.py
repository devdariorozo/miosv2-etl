from miosv2_etl.Load import Load
import os
import sys
import pandas as pd
from django.utils import timezone
from cartera_aaa.models import Clients, Dues, Phones, Addresses , Agreements
from .LoadStrategy import LoadStrategy
from cartera_aaa.models import Uploads

import environ

env = environ.Env()
environ.Env.read_env()

class LoadAssignment(Load):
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
        

        # Valida encabezados
        req_columns = ['Cuenta','Direccion','Orden','Creada el','Asignada el','ORDER_ACTIVITY_ID','Usuario',
                        'Estado del servicio','Municipio','Barrio','Ciclo de facturacion','Categoria',
                        'Plan de cobro','Edad de deuda','Deuda total','Telefono','Nombre']
        df_excel              = pd.read_excel(self.upload.file)
        df_excel['Cuenta']    = df_excel['Cuenta'].astype(str)
        df_excel['Telefono']  = df_excel['Telefono'].astype(str)
        df_excel["state"]     = "activa"
        diff_req              = set(req_columns) - set(df_excel.columns.to_list())
        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )
        
        
        errors                = pd.DataFrame(columns=["Cuenta","Error"])
        #Descarta cuentas duplicadas y las deja en el log de errores
        nic_duplicated        = df_excel['Cuenta'].duplicated()
        
        #Delete duplicates
        duplicates            = df_excel[nic_duplicated][["Cuenta"]]
        duplicates["Error"]   = "Registro duplicado en la asignación"
        errors                = pd.concat([errors, duplicates], ignore_index=True)
        df_excel              = df_excel[nic_duplicated == False]
        
        #Clients
        df_excel = self.merge_clients(df_excel)
        
        #Dues
        dues_list             = Dues.objects.all()
        df_dues               = pd.DataFrame(list(dues_list.values())) if len(list(dues_list.values())) > 0 \
                                    else pd.DataFrame(columns=["nic","dues_model"])
        df_dues['nic']        = df_dues['nic'].astype(str)
        df_dues["dues_model"] = dues_list
        
        #phones
        phones_list = list(Phones.objects.all().values())
        df_phones = pd.DataFrame(phones_list) if len(phones_list) > 0 \
                        else pd.DataFrame(columns=["client_id","phone"])
        
        #Address
        addresses_list = list(Addresses.objects.all().values())
        df_addresses = pd.DataFrame(addresses_list) if len(addresses_list) > 0 \
                        else pd.DataFrame(columns=["client_id","address"])
        
        df_excel["created"] = timezone.now()
        df_excel["updated"] = timezone.now()
        df_excel["saldo"]   = df_excel["Deuda total"]
        
        #Create unexistent clients
        self.bulk_create(
            df_excel[df_excel["client_model"].isnull()][["Nombre","Cuenta","Municipio","created","updated"]],
            Clients,
            ["completed_name","identification","city","created_at","updated_at"])
        
        #update existing clients
        if(len(df_excel[df_excel["client_model"].notnull()]) > 0):
            df_excel = df_excel \
                        .apply( lambda row: self.modif_client_df(row) ,axis=1 )
            self.bulk_update(
                df_excel[df_excel["client_model"].notnull()], 
                Clients, 
                ["completed_name","city","updated_at"] ,
                "client_model"
                )
        
        df_excel = self.merge_clients(df_excel)
        
        
        #Create unexistent dues
        df_excel = df_excel.merge(df_dues[["nic","dues_model"]] , how="left", left_on = "Cuenta", right_on = "nic" )
        list_file_fields = ['Cuenta','Orden','Creada el','Asignada el','ORDER_ACTIVITY_ID',
                            'Usuario','Estado del servicio','Ciclo de facturacion',
                            'Plan de cobro','Edad de deuda','Deuda total','saldo','state',"client_id","created","updated"]
        list_table_fields = ['nic','orden','fecha_creacion','fecha_asignacion','order_activity_id',
                             'usuario','estado_servicio','ciclo_facturacion','plan_cobro','edad_deuda',
                             'deuda_total','saldo','state',"client_id","created_at","updated_at"]
        
        self.bulk_create(
            df_excel[df_excel["dues_model"].isnull()][list_file_fields],
            Dues,
            list_table_fields)
        
        
        #create unexistent phones
        df_excel = df_excel.merge( df_phones , how="left", left_on=["client_id","Telefono"] , right_on=["client_id" , "phone"] )
        self.bulk_create(
            df_excel[df_excel["phone"].isnull()][["client_id","Telefono","created","updated"]],
            Phones,
            ["client_id","phone","created_at","updated_at"])
        
        #create unexistent address
        df_excel = df_excel.merge( df_addresses , how="left", left_on=["client_id","Direccion"  ] , right_on=["client_id" , "address"] )
        
        
        self.bulk_create(
            df_excel[df_excel["address"].isnull()][["client_id","Direccion","Municipio" , "Barrio","created","updated"]],
            Addresses,
            ["client_id","address","city","neighborhood","created_at","updated_at"])
        
        
        #update existing dues
        if(len(df_excel[df_excel["dues_model"].notnull()]) > 0):
            df_excel = df_excel[df_excel["dues_model"].notnull()] \
                        .apply( lambda row: self.modif_dues_df(row) ,axis=1 )
            self.bulk_update(
                df_excel[df_excel["dues_model"].notnull()], 
                Dues, 
                ['orden','fecha_creacion','fecha_asignacion','order_activity_id','usuario',
                'estado_servicio','ciclo_facturacion','plan_cobro','edad_deuda','deuda_total','saldo','state',"created_at","updated_at"] ,
                "dues_model"
                )
        
        #Crear estrategia
        df_strategy = df_excel[["Cuenta"]]
        df_strategy["Nombre"] = self.request.POST["observations"]
        df_strategy["POLIZA"] = df_strategy["Cuenta"]
        strategy = LoadStrategy()
        strategy.gerate_strategy(df_strategy)

        self.upload.reg_act = len(df_excel)
        self.upload.fecha_vigencia = self.request.POST["fecha_vigencia"]
        self.save_error_log(errors)
        
    def merge_clients(self , df: pd.DataFrame ) -> pd.DataFrame:
        """Merge excel df with clients datbase df

        Args:
            df (pd.DataFrame): Original load dataframe

        Returns:
            pd.DataFrame: merge df
        """
        df                            = df.drop(["identification","client_model","id","client_id"], axis=1, errors='ignore')
        clients_list                  = Clients.objects.all()
        df_clients                    = pd.DataFrame(list(clients_list.values())) if len(list(clients_list.values())) > 0 else pd.DataFrame(columns=["identification","client_model","id"])
        df_clients["client_model"]    = clients_list
        df = df.merge(df_clients[["identification","client_model","id"]] , how="left", left_on = "Cuenta", right_on = "identification" ).rename(columns = {"id":"client_id"})
        return df
    
    
    def modif_dues_df(self , c:pd.Series ) ->pd.Series:
        """Update the client object with dataframe info

        Args:
            c (_type_): client model

        Returns:
            _type_: Modified client model
        """
        c.dues_model.orden=c["Orden"]
        c.dues_model.fecha_creacion=c["Creada el"]
        c.dues_model.fecha_asignacion=c["Asignada el"]
        c.dues_model.order_activity_id=c["ORDER_ACTIVITY_ID"]
        c.dues_model.usuario=c["Usuario"]
        c.dues_model.estado_servicio=c["Estado del servicio"]
        c.dues_model.ciclo_facturacion=c["Ciclo de facturacion"]
        c.dues_model.plan_cobro=c["Plan de cobro"]
        c.dues_model.edad_deuda=c["Edad de deuda"]
        c.dues_model.deuda_total=c["Deuda total"]
        c.dues_model.saldo=c["Deuda total"]
        c.dues_model.updated_at=c["updated"]
        c.dues_model.state="activa"
        return c


    def modif_client_df(self , c:pd.Series) ->pd.Series:
        """Update the client object with dataframe info

        Args:
            c (_type_): client model

        Returns:
            _type_: Modified client model
        """
        c.client_model.completed_name = c.Nombre
        c.client_model.city = c.Municipio
        c.client_model.updated_at = c.updated
        return c
