from cartera_aire.models import Uploads, Dues, Agreements,Pays
import pandas as pd
from django.utils import timezone
import math
import sys
import os

class Pagos :
    def cargue( self , params , upload : Uploads ):
        
        df = pd.read_excel( upload.file )

        try:
            # check requierd excel columns
            req_columns = ['NIC','Valor Liquidado','Fecha Maxima de Pago']
            diff_req = set(req_columns) - set(df.columns.to_list()) 
            if len(diff_req) > 0:
                upload.observations = "Missing excel columns {}".format( ",".join(list(diff_req)) )
                upload.state = "finalizado"
                upload.save()
                return

            #Get database data
            dues = Dues.objects.all()
            agreements = Agreements.objects.filter(estado = "pendiente")
            
            df_dues    = pd.DataFrame(list(dues.values()))
            df_agreements = pd.DataFrame(list(agreements.values()))

            df_agreements["agreements_model"] = list(agreements)
            df_dues["due_model"] = list(dues)
            
            df_dues     = pd.DataFrame({"nic":[] , "due_model":[], "id":[]}) if df_dues.empty else  df_dues
            df_agreements =  pd.DataFrame({"due_id":[],"id":[] ,"estado":[] , "agreements_model":[] }) if df_agreements.empty else  df_agreements
            df_agreements.drop_duplicates(subset=['due_id'])

            
            #Group in Valor Liquidado
            sum_valor_liqu = df.groupby(['NIC'])['Valor Liquidado'].agg('sum')
            df = df.drop_duplicates(subset=['NIC']).drop("Valor Liquidado" , axis = 1).merge(sum_valor_liqu,on="NIC")

            #Merge with dues
            df = df.merge( df_dues[["nic","id" ,"due_model" ]] , how="left", left_on = "NIC" ,right_on="nic" ).rename(columns={'id': 'due_id'})        
            
            #Check non empty columns
            file_error_name = "result_{}.csv".format(upload.id)
            filter_errors =  \
                (df["NIC"].astype("string").str.isnumeric() != False) & \
                (df["NIC"].notnull()) & \
                (df["Valor Liquidado"].notnull())  & \
                (df["Fecha Maxima de Pago"].notnull()) & \
                (df["due_id"].notnull())
                
            df[~filter_errors][['NIC','Valor Liquidado','Fecha Maxima de Pago']].to_csv("cartera_aire/error_files/{}".format(file_error_name))
            upload.visibility_error = True if len(df[~filter_errors]) > 0 else False
            upload.file_errors = file_error_name
            upload.save()

            df = df[filter_errors]
            df = df.merge( df_agreements[["due_id","id","agreements_model","estado"]], how="left", left_on="due_id" , right_on="due_id" ) \
                .rename(columns ={"id":"aggreent_id"})

            #Insert payments
            self.insert_payments(df)

            #Update 
            self.update_agreements(df)
            self.update_dues(df)
        
            upload.state="finalizado"
            upload.reg_act = len(df)
            upload.save()
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]

            upload.observations = "{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) )
            print("\n\nError: {}".format(upload.observations) )
            upload.visibility_error = True
            upload.state = "finalizado"
            upload.save()
            


    def insert_payments(self,df):
        data_list = []
        for index, data in df.iterrows():
            if len(data_list) > 10000:
                print("Inserta!")
                Pays.objects.bulk_create(data_list)
                data_list = []
            
            tmp = Pays(
                due_id         = data["due_id"],
                agreement_id   = None if math.isnan(data["aggreent_id"]) else data["aggreent_id"] ,
                payment_amount = data["Valor Liquidado"],
                payment_date   = data["Fecha Maxima de Pago"],
                source         = "Importado",
                state          = "aplicado",
                created_at     = timezone.now(),
                updated_at     = timezone.now()
            )
            data_list.append( tmp )

        Pays.objects.bulk_create(data_list)

    def update_agreements(self,df):
        data_list = []
        data_dues = []

        for index, data in df[df['estado'] == "pendiente"].iterrows():
            if len(data_list) > 10000:    
                print("Actualiza acuerdos!")
                Agreements.objects.bulk_update(data_list, ["current_valor_cuota","estado"])
                data_list = []

            if len(data_dues) > 10000:    
                print("Actualiza deudas!")
                Dues.objects.bulk_update(data_dues,["state"])
                data_dues = []


            tmp                = data["agreements_model"]
            tmp.current_valor_cuota = tmp.current_valor_cuota + data["Valor Liquidado"]
            saldo = tmp.valor_cuota - tmp.current_valor_cuota
            tmp.estado           = "cancelado" if saldo <= 5000 else tmp.estado
            data_list.append( tmp )

            
            if tmp.estado == "cancelado" :
                #Marca también la deuda como cancelada
                tmp.due.state = "cancelada"
                data_dues.append(tmp.due)
            
                

        Agreements.objects.bulk_update(data_list , ["current_valor_cuota","estado"])
        Dues.objects.bulk_update(data_dues,["state"])

    def update_dues(self,df):
        data_list = []
        for index, data in df[df['estado'] != "pendiente"].iterrows():
            if len(data_list) > 10000:    
                print("Actualiza!")
                Dues.objects.bulk_update(data_list, ["saldo","state"])
                data_list = []

            tmp                = data["due_model"]
            saldo              = tmp.saldo - data["Valor Liquidado"]
            tmp.saldo          = 0 if saldo < 1  else saldo 
            tmp.state          = "cancelada" if saldo <= 5000 else tmp.state
            data_list.append( tmp )

        Dues.objects.bulk_update(data_list , ["saldo","state"])
             



