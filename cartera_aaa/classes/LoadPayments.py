from miosv2_etl.Load import Load
import os
import sys
import pandas as pd
from cartera_aaa.models import Dues, Pays,Agreements
from django.utils import timezone

import environ

env = environ.Env()
environ.Env.read_env()

class LoadPayments(Load):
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
        req_columns = ['Poliza','Valor recaudo','Fecha maxima de pago']
        df_excel    = pd.read_excel(self.upload.file)
        diff_req    = set(req_columns) - set(df_excel.columns.to_list())
        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )
        
        #Agreements
        agreements_list = list(Agreements.objects.filter(estado="pendiente").values())
        df_agreements = pd.DataFrame(agreements_list) if len(agreements_list) > 0 \
                        else pd.DataFrame(columns=["due_id","valor_acuerdo"])
        df_agreements["agreement_model"] = Agreements.objects.filter(estado="pendiente")
        
        
        
        #Dues
        dues_list              = Dues.objects.all()
        df_dues                = pd.DataFrame(list(dues_list.values())) if len(list(dues_list.values())) > 0 \
                else pd.DataFrame(columns   = ["nic","dues_model"])
        df_dues['nic']         = df_dues['nic'].astype(str)
        df_excel['Poliza']     = df_excel['Poliza'].astype(str)
        df_dues["dues_model"]  = dues_list
        errors                 = pd.DataFrame(columns=["Poliza","Error"])
        df_excel               = df_excel.merge( df_dues, how="left" , left_on="Poliza" , right_on="nic" )
        

        #Check if due exist
        no_exist                    = df_excel[df_excel["id"].isnull() ][["Poliza"]]
        no_exist["Error"]           = "Cuenta no existe"
        errors                      = pd.concat([errors , no_exist[["Poliza","Error"]] ], ignore_index=True)
        df_excel                    = df_excel[df_excel["id"].notnull()]
        
        #Check if assigment date is greater or equal than the payment date
        check_dates                 = df_excel["Fecha maxima de pago"] >= df_excel["fecha_asignacion"]
        error_minor_date            = df_excel[check_dates == False][["Poliza"]]
        error_minor_date["Error"]   = "Fecha de pago menor a la de asignación"
        errors                      = pd.concat([errors , error_minor_date[["Poliza","Error"]] ], ignore_index=True)
        df_excel                    = df_excel[check_dates]
        df_excel["created"]         = timezone.now()
        df_excel["updated"]         = timezone.now()
        df_excel["source"]          = "importado"
        
        #Update dues
        if( len(df_excel) > 0 ):
            df_excel = df_excel \
                            .apply( lambda row: self.modif_dues_df(row) ,axis=1 )
            self.bulk_update(
                    df_excel, 
                    Dues, 
                    ["saldo","state","updated_at"],
                    "dues_model"
                    )
        
        
        #Inserta pagos
        self.bulk_create(
            df_excel[["id","Valor recaudo","Fecha maxima de pago","created","updated","source"]],
            Pays,
            ["due_id","payment_amount","payment_date","created_at","updated_at","source"])
        
        self.upload.reg_act = len( df_excel )
        self.save_error_log(errors)
        
        #Merge existing agrements
        df_agreements = df_agreements.merge(df_excel[["id"]] , left_on="due_id" , right_on="id" )
        if len(df_agreements) < 1:
            print("Sin acuerdos")
            return
        # Update agreements if exists
        
        for i,agr in df_agreements.iterrows():
            filter_pay = df_excel["id"] == agr.due_id, 'Valor recaudo'
            new_saldo = agr.agreement_model.valor_acuerdo - df_excel.loc[filter_pay]
            
            if new_saldo.iloc[0] < 1:
                agr.agreement_model.current_valor_cuota = agr.agreement_model.valor_cuota
                agr.agreement_model.valor_cuota = 0
                agr.agreement_model.estado = "cancelado"
                df_excel.loc[filter_pay] = new_saldo * -1
                #print(df_excel)
            else:
                agr.agreement_model.valor_cuota = new_saldo
                agr.agreement_model.current_valor_cuota = df_excel.loc[filter_pay]
        self.bulk_update(
                df_agreements, 
                Agreements, 
                ["valor_cuota","current_valor_cuota","estado"],
                "agreement_model"
                )
        
    def modif_dues_df(self , c:pd.Series ) ->pd.Series:
        """Update the dues object with dataframe info

        Args:
            c (_type_): dues model

        Returns:
            _type_: Modified due model
        """
        deuda = c.dues_model.saldo - c["Valor recaudo"]
        c.dues_model.saldo = deuda if deuda > 0 else 0
        c.dues_model.state = "cancelada" if deuda < 1 else c.dues_model.state
        c.dues_model.updated_at = c.updated
        return c

        