from miosv2_etl.Load import Load
from django.utils import timezone
import os
import sys
import pandas as pd
from cartera_propia.models import Clients,ProceduralReviews


import environ

env = environ.Env()
environ.Env.read_env()

class LoadProcedural(Load):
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
        req_columns = ['Identificacion','Numero de juzgado','Ciudad','Ubicacion','Estado de cesion','Donde se revisa','Numero del proceso',
                       'Estado del proceso','Detalle del proceso','Confirmacion secciones','Oficios','Ultima liquidacion del credito',
                       'Correo del juzgado','Inicio del proceso']
        df_excel    = pd.read_excel(self.upload.file)
        
        
        diff_req              = set(req_columns) - set(df_excel.columns.to_list())
        if len(diff_req) > 0:
            raise Exception( "Missing columns {}".format( ",".join(list(diff_req)) ) )

        #Limpieza de campos
        str_columns = ["Identificacion","Numero de juzgado","Ciudad","Ubicacion","Estado de cesion","Donde se revisa",
                       "Estado del proceso","Detalle del proceso","Confirmacion secciones","Oficios","Correo del juzgado",
                       "Solicitud medidas cautelares","Bien embargado","Efectividad de la medida","Bien",
                       "Observacion ultima actuacion","Impartir tramite","Proceso a realizar","Radicacion cesion",
                       "Investigacion de bienes","Inmueble","Ciudad de inmueble","Micrositio","Expediente digital"
        ]

        for column in str_columns:
            df_excel[column] = df_excel[column].astype(str)

        df_excel = df_excel.drop_duplicates(['Identificacion'], keep='last')

        df_excel['Numero de juzgado'] = df_excel['Numero de juzgado'].astype(int)
        df_excel['Numero del proceso'] = df_excel['Numero del proceso'].astype(int)
        df_excel['Ultima liquidacion del credito'] = df_excel['Ultima liquidacion del credito'].astype('datetime64[ns]')
        df_excel['Inicio del proceso'] = df_excel['Inicio del proceso'].astype('datetime64[ns]')
        
        #Clients
        clients_list             = Clients.objects.all().order_by('id')
        df_clients               = pd.DataFrame(list(clients_list.values("identification","id"))) if len(list(clients_list.values())) > 0 \
                                    else pd.DataFrame(columns=["id","identification"])                            
        df_clients['identification']  = df_clients['identification'].astype(str)
        df_clients["clients_model"] = clients_list

        #Procedural reviews
        proc_list             = ProceduralReviews.objects.all().order_by('id')
        proc_df               = pd.DataFrame(list(proc_list.values("client_id","id"))) if len(list(proc_list.values())) > 0 \
                                    else pd.DataFrame(columns=["id","client_id"])
        proc_df["proc_model"] = proc_list
        df_excel = df_excel.merge(df_clients , how="left" , left_on="Identificacion" , right_on="identification" )
        df_excel.rename(columns = {'id':'client_id'}, inplace = True)
        

        
        # =======================================
        errors          = df_excel[df_excel["clients_model"].isnull()][["Identificacion"]]
        errors["error"] = "Cliente no existe"
        self.save_error_log(errors)
        df_excel = df_excel[df_excel["clients_model"].notnull()]


        df_excel = df_excel.merge(proc_df , how="left")
        df_excel.rename(columns = {'id':'proc_id'}, inplace = True)
        df_excel["campaign_id"] = 1
        df_excel["user_id"] = 1
        df_excel["created_at"] = timezone.now()
        df_excel["updated_at"] = timezone.now()
        

        fields_to_df = ['Identificacion','Numero de juzgado','Ciudad','Ubicacion','Estado de cesion','Donde se revisa',
                            'Numero del proceso','Estado del proceso','Detalle del proceso','Confirmacion secciones',
                            'Oficios','Ultima liquidacion del credito','Correo del juzgado','Inicio del proceso'
                            ,"client_id" , 'campaign_id' , 'user_id' ,"Solicitud medidas cautelares", "Fecha ultima actuacion","Auto que libra mandamiento",
                            "Fecha de notificacion","Bien embargado","Efectividad de la medida","Bien","Observacion ultima actuacion",
                            "Impartir tramite","Proceso a realizar","Radicacion cesion","Aranceles","Fecha de desarchive",
                            "Titulos judiciales","Investigacion de bienes","Inmueble","Ciudad de inmueble","Micrositio","Expediente digital","created_at","updated_at"
                              ]
        
        
        fields_table = ['identification','court_number','city','location','assignment_status','where_it_is_reviewed',
                         'process_number','state_process','process_detail','assignment_confirmation',
                         'trades','last_settlement_credit','court_mail','start_process' , 'client_id' , "campaign_id" , "user_id","request_precautionary_measures",
                         "last_update_date","writ_of_mandamus","date_of_notification","well_seized","measure_effectiveness","good",
                         "remark_last_update","impart_procedure","process_to_carry_out","transfer_ownership","tariffs","date_unarchiving",
                         "judicial_titles","asset_investigation","property","property_city","microsite","digital_file","created_at","updated_at"
                         ]

        # Create unexistent process
        self.bulk_create(
            #df_excel[fields_to_df],
            df_excel[df_excel["proc_id"].isnull()][fields_to_df],
            ProceduralReviews , 
            fields_table)

        
        
        df_excel = df_excel[df_excel["proc_id"].notnull()] \
                        .apply( lambda row: self.modif_procedural_reviews(row) ,axis=1 )
        


        self.bulk_update(
            df_excel[df_excel["proc_id"].notnull()],
            ProceduralReviews,
            fields_table,
            "proc_model"
        )
        self.upload.reg_act = len(df_excel[df_excel["proc_id"].notnull()])
        self.upload.save()
        
        
    def modif_procedural_reviews(self , c:pd.Series) ->pd.Series:
        """ 
        Update the client object with dataframe info

        Args:
            c (_type_): client model

        Returns:
            _type_: Modified client model
        """
        c.proc_model.court_number            = c["Numero de juzgado"]
        c.proc_model.city                    = c["Ciudad"]
        c.proc_model.location                = c["Ubicacion"]
        c.proc_model.assignment_status       = c["Estado de cesion"]
        c.proc_model.where_it_is_reviewed    = c["Donde se revisa"]
        c.proc_model.process_number          = c["Numero del proceso"]
        c.proc_model.state_process           = c["Estado del proceso"]
        c.proc_model.process_detail          = c["Detalle del proceso"]
        c.proc_model.assignment_confirmation = c["Confirmacion secciones"]
        c.proc_model.trades                  = c["Oficios"]
        c.proc_model.last_settlement_credit  = c["Ultima liquidacion del credito"]
        c.proc_model.court_mail              = c["Correo del juzgado"]
        c.proc_model.start_process           = c["Inicio del proceso"]
        c.proc_model.last_update_date        = c["Fecha ultima actuacion"]
        c.proc_model.writ_of_mandamus        = c["Auto que libra mandamiento"]
        c.proc_model.date_of_notification    = c["Fecha de notificacion"]
        c.proc_model.well_seized             = c["Bien embargado"]
        c.proc_model.measure_effectiveness   = c["Efectividad de la medida"]
        c.proc_model.good                    = c["Bien"]
        c.proc_model.remark_last_update      = c["Observacion ultima actuacion"]
        c.proc_model.impart_procedure        = c["Impartir tramite"]
        c.proc_model.process_to_carry_out    = c["Proceso a realizar"]
        c.proc_model.transfer_ownership      = c["Radicacion cesion"]
        c.proc_model.tariffs                 = c["Aranceles"]
        c.proc_model.date_unarchiving        = c["Fecha de desarchive"]
        c.proc_model.judicial_titles         = c["Titulos judiciales"]
        c.proc_model.asset_investigation     = c["Investigacion de bienes"]
        c.proc_model.property                = c["Inmueble"]
        c.proc_model.property_city           = c["Ciudad de inmueble"]
        c.proc_model.microsite               = c["Micrositio"]
        c.proc_model.digital_file            = c["Expediente digital"]
        c.proc_model.request_precautionary_measures = c["Solicitud medidas cautelares"]
        
        c.proc_model.updated_at              = timezone.now()

        
        return c