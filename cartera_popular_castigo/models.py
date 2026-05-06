# This is an auto-generated Django model module.
# You'll have to do the following manually to clean this up:
#   * Rearrange models' order
#   * Make sure each model has one field with primary_key=True
#   * Make sure each ForeignKey and OneToOneField has `on_delete` set to the desired behavior
#   * Remove `managed = False` lines if you wish to allow Django to create, modify, and delete the table
# Feel free to rename the models, but don't rename db_table values or field names.
from django.db import models


class Addresses(models.Model):
    id = models.BigAutoField(primary_key=True)
    client = models.ForeignKey('Clients', models.DO_NOTHING, blank=True, null=True)
    address = models.CharField(max_length=1024, blank=True, null=True)
    city = models.CharField(max_length=191, blank=True, null=True)
    place = models.ForeignKey('GeneralParameters', models.DO_NOTHING, blank=True, null=True)
    observations = models.CharField(max_length=191, blank=True, null=True)
    user = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'addresses'


class CampaignUsers(models.Model):
    id = models.BigAutoField(primary_key=True)
    campaign = models.ForeignKey('Campaigns', models.DO_NOTHING, blank=True, null=True)
    user_id = models.PositiveIntegerField()
    is_active = models.IntegerField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'campaign_users'


class Campaigns(models.Model):
    id = models.BigAutoField(primary_key=True)
    code = models.CharField(max_length=191, blank=True, null=True)
    name = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'campaigns'


class Clients(models.Model):
    id = models.BigAutoField(primary_key=True)
    identification = models.CharField(unique=True, max_length=191)
    completed_name = models.CharField(max_length=191)
    birthday_date = models.DateField(blank=True, null=True)
    # fec_ult_contacto_act = models.DateField(blank=True, null=True)
    me_contacto_act = models.CharField(max_length=191, blank=True, null=True)
    active = models.IntegerField()
    
    campaign = models.CharField(max_length=191, blank=True, null=True)
    contact = models.CharField(max_length=191, blank=True, null=True)
    normalization_dir = models.CharField(max_length=191, blank=True, null=True)
    unique_client = models.CharField(max_length=191, blank=True, null=True)
    
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'clients'


class Divipolas(models.Model):
    id = models.BigAutoField(primary_key=True)
    cod_depto = models.CharField(max_length=191)
    cod_mpio = models.CharField(max_length=191)
    dpto = models.CharField(max_length=191)
    nom_mpio = models.CharField(max_length=191)
    tipo_municipio = models.CharField(max_length=191)
    indicativo = models.CharField(max_length=5)

    class Meta:
        managed = False
        db_table = 'divipolas'


class Dues(models.Model):
    id = models.BigAutoField(primary_key=True)
    account_code = models.CharField(max_length=191)
    client = models.ForeignKey(Clients, models.DO_NOTHING)
    process_date = models.DateField()
    mode = models.CharField(max_length=191)
    num_product_id = models.ForeignKey('ListProducts', models.DO_NOTHING, db_column='num_product_id', related_name='num_product_id')
    assigment_date = models.DateField()
    type_assigment = models.CharField(max_length=191)
    initial_status = models.CharField(max_length=191)
    punishment_date = models.DateField()
    total_balance = models.FloatField()
    value_total = models.FloatField()
    capital_balance = models.FloatField()
    date_ult_pay = models.DateField()
    days_overdue_initial = models.CharField(max_length=191, blank=True, null=True)
    current_strategy = models.CharField(max_length=191)
    was_is_final = models.CharField(max_length=191)
    group_id = models.CharField(max_length=191)
    prov_total_ult_cierre = models.CharField(max_length=191)
    state = models.ForeignKey('GeneralParameters', models.DO_NOTHING, db_column='state', related_name='state')
    cancellation_date = models.DateTimeField(blank=True, null=True)
    # 🆕 Campos agregados por migración Laravel:
    paydate_deadline = models.DateField(blank=True, null=True)
    type_product = models.CharField(max_length=255, blank=True, null=True)
    gac = models.DecimalField(max_digits=20, decimal_places=4, blank=True, null=True)
    value_gac = models.DecimalField(max_digits=20, decimal_places=4, blank=True, null=True)
    filing_date = models.DateField(blank=True, null=True)
    negotiator = models.CharField(max_length=255, blank=True, null=True)
    decision_date = models.DateField(blank=True, null=True)
    decision = models.CharField(max_length=255, blank=True, null=True)
    capital_recovered = models.DecimalField(max_digits=20, decimal_places=4, blank=True, null=True)
    final_status_negotiation = models.CharField(max_length=255, blank=True, null=True)
    promise_value = models.DecimalField(max_digits=20, decimal_places=4, blank=True, null=True)
    date_last_promise = models.DateField(blank=True, null=True)
    status_promise = models.CharField(max_length=255, blank=True, null=True)
    effect = models.CharField(max_length=255, blank=True, null=True)
    unique_oblig = models.CharField(max_length=255, blank=True, null=True)

    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'dues'


class Emails(models.Model):
    id = models.BigAutoField(primary_key=True)
    client = models.ForeignKey(Clients, models.DO_NOTHING, blank=True, null=True)
    email = models.CharField(max_length=191)
    observations = models.CharField(max_length=191, blank=True, null=True)
    user = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'emails'


class GeneralParameterTypes(models.Model):
    id = models.BigAutoField(primary_key=True)
    code = models.CharField(unique=True, max_length=10)
    description = models.CharField(max_length=70)
    is_active = models.IntegerField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'general_parameter_types'


class GeneralParameters(models.Model):
    id = models.BigAutoField(primary_key=True)
    campaign = models.ForeignKey(Campaigns, models.DO_NOTHING, blank=True, null=True)
    name = models.CharField(max_length=191)
    general_parameter_type = models.ForeignKey(GeneralParameterTypes, models.DO_NOTHING, blank=True, null=True)
    order = models.IntegerField(blank=True, null=True)
    id_validator = models.IntegerField(blank=True, null=True)
    description = models.CharField(max_length=191)
    is_active = models.IntegerField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'general_parameters'


class HistoricalPromises(models.Model):
    id = models.BigAutoField(primary_key=True)
    promise = models.ForeignKey('Promises', models.DO_NOTHING)
    filing_date = models.DateField(blank=True, null=True)
    decision_date = models.DateField(blank=True, null=True)
    decision = models.CharField(max_length=191, blank=True, null=True)
    estate = models.CharField(max_length=191, blank=True, null=True)
    causal = models.CharField(max_length=191, blank=True, null=True)
    observations = models.TextField(blank=True, null=True)
    final_state_negotiation = models.CharField(max_length=191)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'historical_promises'


class ListProducts(models.Model):
    id = models.BigAutoField(primary_key=True)
    code = models.IntegerField()
    name = models.CharField(max_length=191)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'list_products'


class ManagementGroups(models.Model):
    id = models.BigAutoField(primary_key=True)
    campaign = models.ForeignKey(Campaigns, models.DO_NOTHING, blank=True, null=True)
    type = models.ForeignKey(GeneralParameters, models.DO_NOTHING, blank=True, null=True, related_name='type')
    name = models.CharField(max_length=120, blank=True, null=True)
    visible = models.IntegerField(blank=True, null=True)
    order = models.IntegerField(blank=True, null=True)
    father_id = models.BigIntegerField(blank=True, null=True)
    last_nivel = models.IntegerField(blank=True, null=True)
    fields = models.CharField(max_length=1200, blank=True, null=True)
    table = models.CharField(max_length=120, blank=True, null=True)
    type_fields = models.CharField(max_length=520, blank=True, null=True)
    field_group = models.IntegerField(blank=True, null=True)
    type_visual_group = models.ForeignKey(GeneralParameters, models.DO_NOTHING, db_column='type_visual_group', blank=True, null=True, related_name='type_visual_group')
    addable = models.IntegerField(blank=True, null=True)
    editable = models.IntegerField(blank=True, null=True)
    deletable = models.IntegerField(blank=True, null=True)
    other_information = models.JSONField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'management_groups'


class Managements(models.Model):
    id = models.BigAutoField(primary_key=True)
    client = models.ForeignKey(Clients, models.DO_NOTHING, blank=True, null=True)
    user_id = models.IntegerField(blank=True, null=True)
    user = models.CharField(max_length=191, blank=True, null=True)
    user_contact = models.CharField(max_length=191, blank=True, null=True)
    management_date = models.DateTimeField()
    comments = models.TextField(blank=True, null=True)
    other_information = models.JSONField(blank=True, null=True)
    management_next_date = models.DateTimeField()
    start_hour = models.TimeField()
    end_hour = models.TimeField()
    promise = models.ForeignKey('Promises', models.DO_NOTHING, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'managements'


class Migrations(models.Model):
    migration = models.CharField(max_length=191)
    batch = models.IntegerField()

    class Meta:
        managed = False
        db_table = 'migrations'


class Parameters(models.Model):
    id = models.BigAutoField(primary_key=True)
    type = models.CharField(max_length=10)
    name = models.CharField(max_length=255, blank=True, null=True)
    default_value = models.CharField(max_length=1024, blank=True, null=True)
    unit = models.CharField(max_length=191, blank=True, null=True)
    foreign_value_id = models.CharField(max_length=50, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)
    observations = models.TextField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'parameters'


class Pays(models.Model):
    id = models.BigAutoField(primary_key=True)
    client = models.ForeignKey(Clients, models.DO_NOTHING)
    mount_to_pay = models.FloatField()
    pay_date = models.DateTimeField(blank=True, null=True)
    collection = models.CharField(max_length=191)
    fe_cs = models.FloatField()
    adviser = models.CharField(max_length=191)
    cartera = models.CharField(max_length=191)
    type_campaign = models.CharField(max_length=191)
    rrhh_id = models.IntegerField()
    real_value_payment = models.FloatField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'pays'


class PersonalAccessTokens(models.Model):
    id = models.BigAutoField(primary_key=True)
    tokenable_type = models.CharField(max_length=191)
    tokenable_id = models.PositiveBigIntegerField()
    name = models.CharField(max_length=191)
    token = models.CharField(unique=True, max_length=64)
    abilities = models.TextField(blank=True, null=True)
    last_used_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'personal_access_tokens'


class Phones(models.Model):
    id = models.BigAutoField(primary_key=True)
    client = models.ForeignKey(Clients, models.DO_NOTHING, blank=True, null=True)
    phone = models.CharField(max_length=191)
    observations = models.CharField(max_length=191, blank=True, null=True)
    telephone_type = models.ForeignKey(GeneralParameters, models.DO_NOTHING, blank=True, null=True)
    user = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'phones'


class Promises(models.Model):
    id = models.BigAutoField(primary_key=True)
    client = models.ForeignKey(Clients, models.DO_NOTHING)
    filing_date = models.DateField(blank=True, null=True)
    decision_date = models.DateField(blank=True, null=True)
    decision = models.CharField(max_length=191, blank=True, null=True)
    estate = models.CharField(max_length=191, blank=True, null=True)
    causal = models.CharField(max_length=191, blank=True, null=True)
    original_value = models.FloatField()
    amount_promise = models.CharField(max_length=191)
    promise_state = models.ForeignKey(GeneralParameters, models.DO_NOTHING, related_name='promise_state')
    observations = models.TextField(blank=True, null=True)
    quota_quantity = models.CharField(max_length=191, blank=True, null=True)
    promise_type = models.ForeignKey(GeneralParameters, models.DO_NOTHING, db_column='promise_type', related_name='promise_type')
    negotiation_value = models.FloatField(blank=True, null=True)
    pay_date = models.DateTimeField()
    other_information = models.JSONField(blank=True, null=True)
    user_id = models.IntegerField()
    add_observation = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'promises'


class QuotaPromises(models.Model):
    id = models.BigAutoField(primary_key=True)
    promise = models.ForeignKey(Promises, models.DO_NOTHING)
    quota_number = models.IntegerField()
    date = models.DateTimeField()
    quota_value = models.FloatField()
    quota_state = models.ForeignKey(GeneralParameters, models.DO_NOTHING)
    mount_to_pay = models.FloatField()
    amount_paid = models.FloatField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'quota_promises'


class TypificationActions(models.Model):
    id = models.BigAutoField(primary_key=True)
    actions = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'typification_actions'


class TypificationConsequences(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=191)
    typification_action = models.ForeignKey(TypificationActions, models.DO_NOTHING)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'typification_consequences'


class TypificationContacts(models.Model):
    id = models.BigAutoField(primary_key=True)
    contacts = models.CharField(max_length=191, blank=True, null=True)
    typification_consequence = models.ForeignKey(TypificationConsequences, models.DO_NOTHING)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'typification_contacts'


class UploadTypes(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=191)
    rols = models.CharField(max_length=191)
    order = models.PositiveIntegerField()
    state = models.IntegerField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'upload_types'


class Uploads(models.Model):
    id = models.BigAutoField(primary_key=True)
    user = models.CharField(max_length=191)
    user_id = models.IntegerField(blank=True, null=True)
    upload_type = models.ForeignKey(UploadTypes, models.DO_NOTHING)
    administrative_file = models.CharField(max_length=191)
    observations = models.CharField(max_length=255)
    reg_act = models.IntegerField(blank=True, null=True)
    visibility = models.IntegerField()
    visibility_error = models.IntegerField(blank=True, null=True)
    file_errors = models.CharField(max_length=191, blank=True, null=True)
    state = models.CharField(max_length=10)
    type = models.CharField(max_length=1)
    fecha_vigencia = models.DateTimeField(blank=True, null=True)
    # active = models.IntegerField()
    file = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'uploads'
