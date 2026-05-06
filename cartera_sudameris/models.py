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
    client_id = models.PositiveBigIntegerField(blank=True, null=True)
    address = models.CharField(max_length=1024, blank=True, null=True)
    city = models.CharField(max_length=191, blank=True, null=True)
    place_id = models.PositiveBigIntegerField(blank=True, null=True)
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
    debtor_migration_gibco = models.CharField(max_length=191, blank=True, null=True)
    city = models.CharField(max_length=191, blank=True, null=True)
    department = models.CharField(max_length=191, blank=True, null=True)
    active = models.IntegerField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'clients'


class Condonations(models.Model):
    id = models.BigAutoField(primary_key=True)
    type_cartera = models.ForeignKey('GeneralParameters', models.DO_NOTHING, db_column='type_cartera', blank=True, null=True)
    term = models.IntegerField()
    operator_min = models.CharField(max_length=45)
    value_percentage_min = models.IntegerField()
    operator_max = models.CharField(max_length=45)
    value_percentage_max = models.IntegerField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'condonations'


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

class DocumentaProcesses(models.Model):
    id = models.BigAutoField(primary_key=True)
    client = models.ForeignKey(Clients, models.DO_NOTHING)
    due = models.ForeignKey('Dues', models.DO_NOTHING, blank=True, null=True)
    user_id = models.IntegerField()
    folder_number = models.CharField(max_length=191, blank=True, null=True)
    observations = models.CharField(max_length=191, blank=True, null=True)
    fuv = models.IntegerField(blank=True, null=True)
    pagare = models.IntegerField(blank=True, null=True)
    letter_instructions = models.IntegerField(blank=True, null=True)
    report_authorization = models.IntegerField(blank=True, null=True)
    payroll_discount_authorization = models.IntegerField(blank=True, null=True)
    personal_data_authorization = models.IntegerField(blank=True, null=True)
    proof_tc_delivery = models.IntegerField(db_column='proof_TC_delivery', blank=True, null=True)  # Field name made lowercase.
    life_insurance = models.IntegerField(blank=True, null=True)
    bank_account = models.IntegerField(blank=True, null=True)
    report_notification = models.IntegerField(blank=True, null=True)
    cosigner_documents = models.IntegerField(blank=True, null=True)
    identification_copy = models.IntegerField(blank=True, null=True)
    labor_certificate = models.IntegerField(blank=True, null=True)
    drawer = models.CharField(max_length=191, blank=True, null=True)
    work_reference = models.IntegerField(blank=True, null=True)
    folios = models.BigIntegerField(blank=True, null=True)
    # Prueba
    promissory_status = models.CharField(max_length=9, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'documenta_processes'


class DuePromise(models.Model):
    id = models.BigAutoField(primary_key=True)
    due_id = models.PositiveBigIntegerField()
    promise_id = models.PositiveBigIntegerField()
    discount = models.FloatField()
    discount_value = models.FloatField(blank=True, null=True)
    current_interest = models.FloatField(blank=True, null=True)
    default_interest = models.FloatField(blank=True, null=True)
    extra_accounting_interest = models.FloatField(db_column='extra_accounting_interest', blank=True, null=True)  # Field renamed to remove unsuitable characters.
    handling_fee = models.FloatField(blank=True, null=True)
    pad = models.FloatField(blank=True, null=True)
    value_fdp = models.FloatField(blank=True, null=True)
    net_value = models.FloatField(blank=True, null=True)
    gac = models.FloatField(blank=True, null=True)
    saving = models.FloatField(blank=True, null=True)
    payment_option = models.IntegerField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'due_promise'


class Dues(models.Model):
    id = models.BigAutoField(primary_key=True)
    client_id = models.PositiveBigIntegerField()
    account_code = models.CharField(unique=True, max_length=191)
    account_mask = models.CharField(max_length=191)
    date_assigment = models.DateField()
    account_migration_gnbco = models.CharField(max_length=191, blank=True, null=True)
    group_p = models.CharField(max_length=191, blank=True, null=True)
    product = models.CharField(max_length=191, blank=True, null=True)
    final_user = models.CharField(max_length=191, blank=True, null=True)
    updated_user = models.CharField(max_length=191, blank=True, null=True)
    initial_balance = models.FloatField(blank=True, null=True)
    balance_act = models.FloatField(blank=True, null=True)
    inicial_capital = models.FloatField(blank=True, null=True)
    capital_act = models.FloatField(blank=True, null=True)
    days_overdue_initial = models.IntegerField(blank=True, null=True)
    cycle_overdue_initial = models.CharField(max_length=191, blank=True, null=True)
    days_overdue = models.IntegerField(blank=True, null=True)
    cycle_overdue_final = models.CharField(max_length=191, blank=True, null=True)
    camp_ini = models.CharField(max_length=191, blank=True, null=True)
    id_camp_ini = models.CharField(max_length=191, blank=True, null=True)
    camp_fin = models.CharField(max_length=191, blank=True, null=True)
    id_camp_fin = models.CharField(max_length=191, blank=True, null=True)
    payment_date_min = models.DateTimeField(blank=True, null=True)
    payment_min = models.CharField(max_length=11, blank=True, null=True)
    statement = models.CharField(max_length=191, blank=True, null=True)
    statement_credit = models.CharField(max_length=191, blank=True, null=True)
    payment_date = models.DateTimeField(blank=True, null=True)
    payment_ult = models.FloatField(blank=True, null=True)
    legal_status = models.CharField(max_length=191, blank=True, null=True)
    payment_date_pay = models.DateField(blank=True, null=True)
    aplication_payment_date = models.DateField(blank=True, null=True)
    full_payment = models.FloatField(blank=True, null=True)
    full_payment_without_fees = models.FloatField(blank=True, null=True)
    segment = models.CharField(max_length=191, blank=True, null=True)
    segment_id = models.CharField(max_length=191, blank=True, null=True)
    assigment_house_user = models.CharField(max_length=191, blank=True, null=True)
    punishment_date = models.DateField(blank=True, null=True)
    info_legal = models.JSONField(blank=True, null=True)
    state = models.PositiveBigIntegerField()
    cancellation_date = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)
    judicial_status = models.CharField(max_length=19)

    class Meta:
        managed = False
        db_table = 'dues'


class Emails(models.Model):
    id = models.BigAutoField(primary_key=True)
    client_id = models.PositiveBigIntegerField(blank=True, null=True)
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
    campaign_id = models.PositiveBigIntegerField(blank=True, null=True)
    name = models.CharField(max_length=191)
    general_parameter_type_id = models.PositiveBigIntegerField(blank=True, null=True)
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


class ManagementGroups(models.Model):
    id = models.BigAutoField(primary_key=True)
    campaign_id = models.PositiveBigIntegerField(blank=True, null=True)
    type_id = models.PositiveBigIntegerField(blank=True, null=True)
    name = models.CharField(max_length=120, blank=True, null=True)
    visible = models.IntegerField(blank=True, null=True)
    order = models.IntegerField(blank=True, null=True)
    father_id = models.BigIntegerField(blank=True, null=True)
    last_nivel = models.IntegerField(blank=True, null=True)
    fields = models.CharField(max_length=1200, blank=True, null=True)
    table = models.CharField(max_length=120, blank=True, null=True)
    type_fields = models.CharField(max_length=520, blank=True, null=True)
    field_group = models.IntegerField(blank=True, null=True)
    type_visual_group = models.PositiveBigIntegerField(blank=True, null=True)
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
    client_id = models.PositiveBigIntegerField(blank=True, null=True)
    user_id = models.IntegerField(blank=True, null=True)
    user = models.CharField(max_length=191, blank=True, null=True)
    user_contact = models.CharField(max_length=191, blank=True, null=True)
    management_date = models.DateTimeField()
    comments = models.TextField(blank=True, null=True)
    other_information = models.JSONField(blank=True, null=True)
    management_next_date = models.DateTimeField()
    start_hour = models.TimeField()
    end_hour = models.TimeField()
    promise_id = models.PositiveBigIntegerField(blank=True, null=True)
    type = models.CharField(max_length=9)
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
    observations = models.TextField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'parameters'


class Pays(models.Model):
    id = models.BigAutoField(primary_key=True)
    client_id = models.PositiveBigIntegerField()
    key = models.CharField(max_length=191, blank=True, null=True)
    mount_to_pay = models.FloatField()
    migration = models.CharField(max_length=191, blank=True, null=True)
    account_code = models.CharField(max_length=191)
    statud_credit = models.CharField(max_length=191)
    date_asigment = models.DateField()
    name_user_act = models.CharField(max_length=191, blank=True, null=True)
    camp = models.CharField(max_length=191, blank=True, null=True)
    compute_0014 = models.CharField(max_length=191, blank=True, null=True)
    type_identification = models.CharField(max_length=191, blank=True, null=True)
    punishment_house = models.CharField(max_length=191, blank=True, null=True)
    name_punishment_house = models.CharField(max_length=191, blank=True, null=True)
    pay_date = models.DateField()
    application_date = models.DateField(blank=True, null=True)
    supplier = models.CharField(max_length=191, blank=True, null=True)
    gac = models.FloatField(blank=True, null=True)
    total_without_gac = models.FloatField(blank=True, null=True)
    total_payment = models.FloatField(blank=True, null=True)
    observations = models.TextField(blank=True, null=True)
    col_sud = models.CharField(max_length=191, blank=True, null=True)
    opbs = models.CharField(max_length=191, blank=True, null=True)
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
    client_id = models.PositiveBigIntegerField(blank=True, null=True)
    phone = models.CharField(max_length=191)
    observations = models.CharField(max_length=191, blank=True, null=True)
    telephone_type_id = models.PositiveBigIntegerField(blank=True, null=True)
    user = models.CharField(max_length=191, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'phones'


class ProcessesLegal(models.Model):
    id = models.BigAutoField(primary_key=True)
    client = models.ForeignKey(Clients, models.DO_NOTHING, blank=True, null=True)
    due = models.ForeignKey(Dues, models.DO_NOTHING, blank=True, null=True)
    identification_number = models.CharField(max_length=50, blank=True, null=True)
    client_name = models.CharField(max_length=255, blank=True, null=True)
    obligation = models.CharField(max_length=100, blank=True, null=True)
    subproduct = models.CharField(max_length=100, blank=True, null=True)
    principal_amount = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    days_past_due = models.IntegerField(blank=True, null=True)
    classification_days = models.CharField(max_length=255, blank=True, null=True)
    address = models.CharField(max_length=255, blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)
    department = models.CharField(max_length=100, blank=True, null=True)
    agreement_name = models.CharField(max_length=255, blank=True, null=True)
    status = models.PositiveBigIntegerField(blank=True, null=True)
    lawyer = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)
    type = models.ForeignKey(GeneralParameters, models.DO_NOTHING, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'processes_legal'


class Promises(models.Model):
    id = models.BigAutoField(primary_key=True)
    client_id = models.PositiveBigIntegerField()
    original_value = models.FloatField()
    amount_promise = models.CharField(max_length=191)
    promise_state_id = models.PositiveBigIntegerField()
    observations = models.TextField(blank=True, null=True)
    quota_quantity = models.IntegerField(blank=True, null=True)
    promise_type = models.PositiveBigIntegerField()
    answer_id = models.PositiveBigIntegerField()
    pay_date = models.DateTimeField()
    user_id = models.IntegerField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'promises'


class QuotaPromises(models.Model):
    id = models.BigAutoField(primary_key=True)
    promise_id = models.PositiveBigIntegerField()
    account_code = models.CharField(max_length=191)
    quota_number = models.IntegerField()
    payment_date = models.DateTimeField()
    quota_value = models.FloatField()
    amount_payment = models.FloatField(blank=True, null=True)
    mount_to_pay = models.FloatField(blank=True, null=True)
    quota_state_id = models.PositiveBigIntegerField()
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
    typification_action_id = models.PositiveBigIntegerField()
    weight = models.CharField(max_length=150, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'typification_consequences'


class TypificationContacts(models.Model):
    id = models.BigAutoField(primary_key=True)
    contacts = models.CharField(max_length=191, blank=True, null=True)
    typification_consequence_id = models.PositiveBigIntegerField()
    law_2300 = models.IntegerField(blank=True, null=True)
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
    segment_type = models.IntegerField(blank=True, null=True)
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
