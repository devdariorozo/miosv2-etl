from miosv2_etl.Load import Load
from django.utils import timezone
from cartera_directv_cobranza.models import Clients , Dues, Agreements,Pays
from django.db.models import F
from datetime import datetime
import os
import sys
import pandas as pd
import numpy as np


class LoadPayments(Load):
    def load(self):
        try:
            self.process()
            self.upload.state = "finalizado"
            self.upload.updated_at = timezone.now()
            self.upload.administrative_file  = self.upload.file
            self.upload.save()
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            self.upload.observations = "{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) )[0:240]
            print("{};{}; Line:{}; Error: {} ".format(exc_type, fname, exc_tb.tb_lineno ,str(e) ))
            self.upload.visibility_error = True
            self.upload.state = "finalizado"
            self.upload.administrative_file  = self.upload.file
            self.upload.save()

    def process(self):
        # Valida encabezados
        req_columns = ['GRUPO','CUSTOMER_ID','IDENTIFICACION','CICLO_ID','FECHA_GESTIÓN','FECHA_PAGO','FECHA_FIN','MONTO_PAGO']
        df              = pd.read_excel(self.upload.file)
        diff_req              = set(req_columns) - set(df.columns.to_list())
        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )

        df["IDENTIFICACION"] = df["IDENTIFICACION"].astype(str)
        df["CUSTOMER_ID"] = df["CUSTOMER_ID"].astype(str)
        df["MONTO_PAGO"] = df["MONTO_PAGO"].astype(float)
        df['FECHA_PAGO'] = pd.to_datetime(df['FECHA_PAGO'], errors='coerce')
        df['FECHA_GESTIÓN'] = pd.to_datetime(df['FECHA_GESTIÓN'], errors='coerce')
        df['FECHA_FIN'] = pd.to_datetime(df['FECHA_FIN'], errors='coerce')

        df.replace({pd.NaT: None}, inplace=True)


        clients = pd.DataFrame(Clients.objects.values("identification","id")).rename(columns = {"id":"client_id"})
        dues    = pd.DataFrame(Dues.objects.values("client_id","code","id","current_order_value")).rename(columns = {"id":"due_id"})


        try:
            clients = clients.merge(dues , on = "client_id")
        except KeyError as e:
            raise Exception("No clients or obligations found")

        if len(clients) < 1:
            raise Exception( "No information clients found" )


        clients["code"] = clients["code"].astype(str)
        clients["identification"] = clients["identification"].astype(str)

        errors = pd.DataFrame(columns=["IDENTIFICACION","Error"])

        # CHECKING INFO
        # dues and clients
        non_existing = df.merge(
                clients,
                left_on   = ["IDENTIFICACION","CUSTOMER_ID"] ,
                right_on  = ["identification","code"] ,
                how       = "left",
                indicator = True
                )
        df                      = non_existing[non_existing["_merge"] == "both" ].drop("_merge",axis=1)
        non_existing            = non_existing[non_existing["_merge"] !="both" ][["IDENTIFICACION"]]
        if len(non_existing) > 0:
            non_existing["Error"]   = "Cliente u obligación no encontrados"
            errors                  = pd.concat([non_existing,errors])

        #Pay date
        not_date = df[df["FECHA_PAGO"].isnull()][["IDENTIFICACION"]]
        if len(not_date) > 0:
            not_date["Error"]   = "Fecha no válida"
            errors              = pd.concat([not_date,errors])
            df                  = df[~df["FECHA_PAGO"].isnull()]



        #Match with promises
        promises = pd.DataFrame(columns = ["agreement_id","due_id","agreements_model","valor_acuerdo"])
        promises["agreements_model"] = Agreements.objects.filter(due_id__in= df["due_id"].to_list() , estado = 'pendiente')
        if len(promises) > 0:
            promises[["agreement_id" , "due_id","valor_acuerdo"]] \
                    = promises["agreements_model"].apply(lambda a: pd.Series([a.id,a.due_id,a.valor_acuerdo]) )


        # LOAD PAYMENTS HISTORICAL
        #Add the payment history to each obligation for the current month
        pays = pd.DataFrame(Pays.objects.filter(
                    due_id__in = df["due_id"].to_list() ,
                    payment_date__lte = datetime.today().replace(day=1)).values("due_id","payment_amount")
                )
        pays = pd.DataFrame(columns=["due_id","payment_amount"]) if pays.empty else pays

        pays = pays.groupby(["due_id","payment_amount"]).sum("payment_amount").reset_index()
        df = df.merge(pays, on ="due_id",how="left")
        df["SUM_MONTO_PAGO"] = df["MONTO_PAGO"] + df["payment_amount"].fillna(0)

        # Match with dues
        dues = pd.DataFrame(columns = ["due_id","due_model"])
        dues["due_model"] = Dues.objects.filter(id__in= df["due_id"].to_list())
        if len(dues) > 0:
            dues["due_id"] = dues["due_model"].apply(lambda a: a.id )

        # Mark fulfilled agreements
        df = df.merge( promises , on="due_id", how="left" )
        df[df["agreements_model"].notnull()].apply(lambda r : self.fulfilled_agreements(r) ,axis=1 )

        #Save payments of dues without agreements
        df = df.merge( dues , on="due_id"  )
        df[df["agreements_model"].isnull()].apply(lambda r : self.fulfilled_dues(r) ,axis=1 )

        # Save payments
        ### * req_columns = ['GRUPO','CUSTOMER_ID','IDENTIFICACION','CICLO_ID','FECHA_GESTIÓN','FECHA_PAGO','FECHA_FIN','MONTO_PAGO']
        df["source"] = 'Importado'
        df["state"] = 'Aplicado'
        pays = df[["FECHA_PAGO","MONTO_PAGO","due_id","agreement_id", "state", "source", "CICLO_ID", "FECHA_GESTIÓN", "FECHA_FIN"]] \
            .rename(columns = {
                "MONTO_PAGO":"payment_amount",
                "FECHA_PAGO":"payment_date",
                "CICLO_ID":"cycle_id",
                "FECHA_GESTIÓN":"managment_date",
                "FECHA_FIN":"end_date"
            })

        pays["created_at"]  = timezone.now()
        pays["updated_at"]  = timezone.now()
        pays = pays.replace({np.nan: None})
        self.bulk_create(pays,Pays,pays.columns)

        self.save_error_log(errors)

    def fulfilled_agreements(self , r):
        """Check if the agreement was filfilled, then mark like cancel the agreement and the due

        Args:
            r (_type_): dataframe row
        """

        #Update payment promise value
        pending_value = r.agreements_model.current_valor_cuota - r.MONTO_PAGO
        r.agreements_model.current_valor_cuota = pending_value if pending_value >= 0  else 0
        r.agreements_model.save()

        if r.SUM_MONTO_PAGO >= r.valor_acuerdo:
            r.agreements_model.estado = "cancelada"
            r.agreements_model.save()
            r.agreements_model.due.state = "cancelada"
            r.agreements_model.due.save()

    def fulfilled_dues(self , r):
        """Check if the due was filfilled, then mark it like cancel

        Args:
            r (_type_): dataframe row
        """
        if r.SUM_MONTO_PAGO >= r.current_order_value:
            r.due_model.state = "cancelada"
            r.due_model.save()