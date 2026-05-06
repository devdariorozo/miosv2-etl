from cartera_propia.models import Clients, TempOracleTelefono, Phones, TempOracleDireccion, Adresses, Emails
from rrhh.models import Cities
import pandas as pd
from django.utils import timezone
from django.db import models
import numpy as np



class OracleEtl:
    def __init__(self) -> None:
        # Phones
        phones          = Phones.objects.values("client_id","telephone")
        self.df_phones       = pd.DataFrame(list(phones))
        self.df_phones       = pd.DataFrame({"telephone":[] , "client_id":[]}) if self.df_phones.empty else  self.df_phones
        self.df_phones["telephone"] = self.df_phones["telephone"].astype("str")
        self.df_phones["client_id"] = self.df_phones["client_id"].astype("str")


        # Address
        adress          = Adresses.objects.values("client_id","adress")
        self.df_address       = pd.DataFrame(list(adress))
        self.df_address       = pd.DataFrame({"adress":[] , "client_id":[]}) if self.df_address.empty else  self.df_address
        self.df_address["adress"] = self.df_address["adress"].astype("str")
        self.df_address["client_id"] = self.df_phones["client_id"].astype("str")

        # Emails
        email          = Emails.objects.values("client_id","email")
        self.df_email       = pd.DataFrame(list(email))
        self.df_email       = pd.DataFrame({"email":[] , "client_id":[]}) if self.df_email.empty else  self.df_email
        self.df_email["email"] = self.df_email["email"].astype("str")
        self.df_email["client_id"] = self.df_email["client_id"].astype("str")

        # Clients df
        clients          = Clients.objects.values("id","identification")
        self.df_clients       = pd.DataFrame(list(clients))
        self.df_clients       = pd.DataFrame({"identification":[] , "id":[]}) if self.df_clients.empty else  self.df_clients
        self.df_clients["identification"] = self.df_clients["identification"].astype("str")
        self.df_clients["identification"] = self.df_clients["identification"].str.strip()

        # Cities
        cities          = Cities.objects.values("id","name")
        self.df_cities       = pd.DataFrame(list(cities))
        self.df_cities       = pd.DataFrame({"name":[] , "id":[]}) if self.df_cities.empty else  self.df_cities

    def import_phones(self):
        """Pass phones from temp_oracle_phones to phones table
        """
        print("Inserting phones")
        #Temp phones
        temp_phones     = TempOracleTelefono.objects.values()
        if temp_phones.count() < 1:
            raise ValueError('No phones to import.')
        df_temp_phones   = pd.DataFrame(list(temp_phones)).drop("id",axis=1)
        df_temp_phones["identificacion"] = df_temp_phones["identificacion"].astype("str")
        df_temp_phones["identificacion"] = df_temp_phones["identificacion"].str.strip()
        df_temp_phones["numero_tel"] = df_temp_phones["numero_tel"].astype("str")



        #merge
        df_temp_phones = df_temp_phones.merge(self.df_clients , left_on = "identificacion" , right_on="identification").rename(columns = {"id":"client_id"} )
        df_temp_phones = df_temp_phones.merge(self.df_cities ,how="left", left_on = "lugar" , right_on="name").rename(columns = {"id":"city_id"} )
        df_temp_phones["city_id"] = df_temp_phones["city_id"].replace({np.nan: None})
        df_temp_phones["client_id"] = df_temp_phones["client_id"].astype("str")


        df_temp_phones["user_id"] = 1
        df_temp_phones["campaign_id"] = 1
        df_temp_phones["telephone_type_id"] = 58
        df_temp_phones["place_id"] = 1
        df_temp_phones["is_active"] = 1
        df_temp_phones["campaign_id"] = 1
        df_temp_phones["created_at"] = timezone.now()
        df_temp_phones["updated_at"] = timezone.now()


        #Drop existing
        existing = df_temp_phones.merge( self.df_phones , how="left" , left_on=["client_id","numero_tel"] , right_on=["client_id","telephone"] )
        df_temp_phones = df_temp_phones[existing["telephone"].isnull()].reset_index(drop=True)

        #Drop duplicates
        df_temp_phones = df_temp_phones.drop_duplicates( subset=["client_id","numero_tel"] )
        df_temp_phones = df_temp_phones[["client_id","user_id","numero_tel","telephone_type_id","place_id",
                                         "city_id","ocupado","no_contesta","contacto_efectivo","is_active",
                                         "campaign_id","created_at","updated_at"]].rename(columns={
                                             "numero_tel":"telephone",
                                             "ocupado":"busy",
                                             "no_contesta":"not_answer",
                                             "contacto_efectivo":"effective_contact",

                                         })

        #Insert
        model = Phones
        fields_table = df_temp_phones.columns
        new_objs = [model(**{ fields_table[list(m.keys()).index(k)]:v for k,v in m.items()})
                            for index,m in df_temp_phones.iterrows()]

        model.objects.bulk_create(new_objs , batch_size=1000)

    def import_address(self):
        """Pass address and emails from temp_oracle_addres to addres table
        """
        print("Inserting Address")

        temp_address     = TempOracleDireccion.objects.values()
        if temp_address.count() < 1:
            raise ValueError('No address to import.')
        df_temp_address   = pd.DataFrame(list(temp_address) ).drop("id",axis=1)
        df_temp_address["identificacion"] = df_temp_address["identificacion"].astype("str")
        df_temp_address["identificacion"] = df_temp_address["identificacion"].str.strip()
        df_temp_address["direccion"] = df_temp_address["direccion"].str.strip()
        df_temp_address["direccion"] = df_temp_address["direccion"].str.lower()
        df_temp_address["direccion"] = df_temp_address["direccion"].astype("str")
        df_temp_address['direccion'] = df_temp_address['direccion'].str.normalize('NFKD').str.encode('ascii', errors='ignore').str.decode('utf-8')

        #merge
        df_temp_address = df_temp_address.merge(self.df_clients , left_on = "identificacion" , right_on="identification").rename(columns = {"id":"client_id"} )
        df_temp_address = df_temp_address.merge(self.df_cities ,how="left", left_on = "lugar" , right_on="name").rename(columns = {"id":"city_id"} )
        df_temp_address["city_id"] = df_temp_address["city_id"].replace({np.nan: None})
        df_temp_address["client_id"] = df_temp_address["client_id"].astype("str")


        df_temp_address["user_id"] = 1
        df_temp_address["is_active"] = 1
        df_temp_address["campaign_id"] = 1
        df_temp_address["created_at"] = timezone.now()
        df_temp_address["updated_at"] = timezone.now()

        df_temp_address["place_id"] =1
        df_temp_address.loc[df_temp_address["lugar"]=="CASA" , "place_id"] = 1
        df_temp_address.loc[df_temp_address["lugar"]=="TRABAJO" , "place_id"] = 2
        df_temp_address.loc[df_temp_address["lugar"]=="OFICINA" , "place_id"] = 3

        #Drop adress existing
        existing = df_temp_address.merge( self.df_address , how="left" , left_on=["client_id","direccion"] , right_on=["client_id","adress"] )
        df_temp_address = df_temp_address[existing["adress"].isnull()].reset_index(drop=True)

        #Drop duplicates
        df_temp_address = df_temp_address.drop_duplicates( subset=["client_id","direccion"] )
        df_temp_address = df_temp_address[["client_id","user_id","direccion","place_id","campaign_id",
                                         "city_id","barrio","is_active","created_at","updated_at"]].rename(columns={
                                             "direccion":"adress",
                                             "barrio":"neighborhood"
                                         })

        df_temp_address = df_temp_address[~df_temp_address["adress"].str.contains("@")]



        #Insert Address
        model = Adresses
        fields_table = df_temp_address.columns
        new_objs = [model(**{ fields_table[list(m.keys()).index(k)]:v for k,v in m.items()})
                            for index,m in df_temp_address.iterrows()]

        model.objects.bulk_create(new_objs , batch_size=1000)


    def import_email(self):
        """Import emails
        """

        print("Inserting emails")

        temp_address     = TempOracleDireccion.objects.values()
        if temp_address.count() < 1:
            raise ValueError('No emails to import.')
        df_temp_address   = pd.DataFrame(list(temp_address) ).drop("id",axis=1)
        df_temp_address["identificacion"] = df_temp_address["identificacion"].astype("str")
        df_temp_address["identificacion"] = df_temp_address["identificacion"].str.strip()
        df_temp_address["direccion"] = df_temp_address["direccion"].str.strip()
        df_temp_address["direccion"] = df_temp_address["direccion"].str.lower()
        df_temp_address["direccion"] = df_temp_address["direccion"].astype("str")
        df_temp_address['direccion'] = df_temp_address['direccion'].str.normalize('NFKD').str.encode('ascii', errors='ignore').str.decode('utf-8')


        #merge
        df_temp_address = df_temp_address.merge(self.df_clients , left_on = "identificacion" , right_on="identification").rename(columns = {"id":"client_id"} )
        df_temp_address["client_id"] = df_temp_address["client_id"].astype("str")


        df_temp_address["user_id"] = 1
        df_temp_address["is_active"] = 1
        df_temp_address["campaign_id"] = 1
        df_temp_address["contact_count"] = 0
        df_temp_address["created_at"] = timezone.now()
        df_temp_address["updated_at"] = timezone.now()

        #Drop  existing emails
        existing = df_temp_address.merge( self.df_email , how="left" , left_on=["client_id","direccion"] , right_on=["client_id","email"] )
        df_temp_address = df_temp_address[existing["email"].isnull()].reset_index(drop=True)


        #Drop duplicates
        df_temp_address = df_temp_address.drop_duplicates( subset=["client_id","direccion"] )
        df_temp_address = df_temp_address[["client_id","user_id","direccion","campaign_id",
                                         "is_active","created_at","updated_at"]].rename(columns={
                                             "direccion":"email"
                                         })


        df_temp_emails = df_temp_address[df_temp_address["email"].str.contains("@")]





        #Insert emails
        model = Emails
        fields_table = df_temp_emails.columns
        new_objs = [model(**{ fields_table[list(m.keys()).index(k)]:v for k,v in m.items()})
                            for index,m in df_temp_emails.iterrows()]

        model.objects.bulk_create(new_objs , batch_size=1000)

