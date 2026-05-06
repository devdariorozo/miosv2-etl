# This is an auto-generated Django model module.
# You'll have to do the following manually to clean this up:
#   * Rearrange models' order
#   * Make sure each model has one field with primary_key=True
#   * Make sure each ForeignKey and OneToOneField has `on_delete` set to the desired behavior
#   * Remove `managed = False` lines if you wish to allow Django to create, modify, and delete the table
# Feel free to rename the models, but don't rename db_table values or field names.
from django.db import models


class UploadTypes(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=120)
    campaign = models.ForeignKey('Campaigns', models.DO_NOTHING)
    description = models.CharField(max_length=1500)
    rols = models.CharField(max_length=520)
    order = models.IntegerField()
    pay = models.IntegerField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'upload_types'



class Campaigns(models.Model):
    id = models.BigAutoField(primary_key=True)
    code = models.CharField(unique=True, max_length=60)
    name = models.CharField(max_length=120)
    initial_data = models.IntegerField()
    simulator = models.IntegerField()
    discount_rate = models.FloatField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'campaigns'

class Uploads(models.Model):
    id = models.BigAutoField(primary_key=True)
    upload_type = models.ForeignKey('UploadTypes', models.DO_NOTHING, db_column='id_upload_type')
    user = models.CharField(max_length=255)
    file = models.CharField(max_length=255)
    observations = models.CharField(max_length=255)
    reg_act = models.IntegerField(blank=True, null=True)
    visibility = models.IntegerField()
    visibility_error = models.IntegerField(blank=True, null=True)
    file_errors = models.CharField(max_length=255, blank=True, null=True)
    state = models.CharField(max_length=10)
    type = models.CharField(max_length=1)
    fecha_vigencia = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'uploads'


class Clients(models.Model):
    id = models.BigAutoField(primary_key=True)
    campaign = models.ForeignKey( Campaigns , models.DO_NOTHING)
    completed_name = models.CharField(max_length=255, blank=True, null=True)
    document_type_id = models.BigIntegerField()
    identification = models.CharField(max_length=255, blank=True, null=True)
    city_id = models.BigIntegerField(blank=True, null=True)
    last_management = models.CharField(max_length=255, blank=True, null=True)
    clasification_date = models.DateTimeField(blank=True, null=True)
    clasification_id = models.BigIntegerField()
    last_management_date = models.DateTimeField(blank=True, null=True)
    num_valid_transactions = models.CharField(max_length=255, blank=True, null=True)
    num_busy = models.CharField(max_length=255)
    num_not_answer = models.CharField(max_length=255)
    num_managements = models.CharField(max_length=255)
    procesal_state_detail = models.CharField(max_length=255, blank=True, null=True)
    management_state = models.CharField(max_length=255)
    next_management_date = models.DateTimeField(blank=True, null=True)
    priority = models.CharField(max_length=255, blank=True, null=True)
    grace_days = models.IntegerField()
    other_information = models.JSONField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)
    filing_number = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'clients'


class ProceduralReviews(models.Model):
    id = models.BigAutoField(primary_key=True)
    client = models.ForeignKey('Clients', models.DO_NOTHING)
    campaign = models.ForeignKey('Campaigns', models.DO_NOTHING)
    identification = models.CharField(max_length=255)
    user_id = models.IntegerField()
    court_number = models.CharField(max_length=255)
    city = models.CharField(max_length=255, blank=True, null=True)
    location = models.CharField(max_length=255, blank=True, null=True)
    assignment_status = models.CharField(max_length=255, blank=True, null=True)
    where_it_is_reviewed = models.CharField(max_length=255, blank=True, null=True)
    process_number = models.CharField(max_length=255, blank=True, null=True)
    state_process = models.CharField(max_length=255, blank=True, null=True)
    process_detail = models.CharField(max_length=255, blank=True, null=True)
    assignment_confirmation = models.CharField(max_length=255, blank=True, null=True)
    trades = models.CharField(max_length=255, blank=True, null=True)
    last_settlement_credit = models.DateField(blank=True, null=True)
    court_mail = models.CharField(max_length=255, blank=True, null=True)
    start_process = models.DateField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)
    request_precautionary_measures = models.CharField(max_length=255, blank=True, null=True)
    well_seized = models.CharField(max_length=255, blank=True, null=True)
    measure_effectiveness = models.CharField(max_length=255, blank=True, null=True)
    good = models.CharField(max_length=255, blank=True, null=True)
    last_update_date = models.DateField(blank=True, null=True)
    remark_last_update = models.CharField(max_length=255, blank=True, null=True)
    impart_procedure = models.CharField(max_length=255, blank=True, null=True)
    process_to_carry_out = models.CharField(max_length=255, blank=True, null=True)
    transfer_ownership = models.CharField(max_length=255, blank=True, null=True)
    tariffs = models.IntegerField()
    date_unarchiving = models.DateField(blank=True, null=True)
    judicial_titles = models.IntegerField()
    asset_investigation = models.CharField(max_length=255, blank=True, null=True)
    property = models.CharField(max_length=255, blank=True, null=True)
    property_city = models.CharField(max_length=255, blank=True, null=True)
    microsite = models.CharField(max_length=255, blank=True, null=True)
    digital_file = models.CharField(max_length=255, blank=True, null=True)
    writ_of_mandamus = models.DateField(blank=True, null=True)
    date_of_notification = models.DateField(blank=True, null=True)
    Obligation = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'procedural_reviews'

class Tipifications(models.Model):
    id = models.BigAutoField(primary_key=True)
    type = models.IntegerField()
    name = models.CharField(max_length=750)
    field = models.CharField(max_length=750)
    other_information = models.JSONField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'tipifications'

class ManagementGroups(models.Model):
    id = models.BigAutoField(primary_key=True)
    campaign = models.ForeignKey('Campaigns', models.DO_NOTHING)
    name = models.CharField(max_length=120, blank=True, null=True)
    visible = models.IntegerField(blank=True, null=True)
    order = models.IntegerField(blank=True, null=True)
    father_id = models.BigIntegerField(blank=True, null=True)
    last_nivel = models.IntegerField(blank=True, null=True)
    fields = models.CharField(max_length=1200, blank=True, null=True)
    table = models.CharField(max_length=120, blank=True, null=True)
    type_fields = models.CharField(max_length=520, blank=True, null=True)
    field_group = models.IntegerField(blank=True, null=True)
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


class C1VUsers(models.Model):
    id = models.IntegerField(primary_key=True)
    first_name = models.IntegerField()
    middle_name = models.IntegerField()
    last_name = models.IntegerField(    )
    second_last_name = models.IntegerField()
    completed_name = models.IntegerField()
    short_name = models.IntegerField()

    class Meta:
        managed = False  # Created from a view. Don't remove.
        db_table = 'c1_v_users'

class Management(models.Model):
    id = models.BigAutoField(primary_key=True)
    client = models.ForeignKey('Clients', models.DO_NOTHING)
    campaign = models.ForeignKey('Campaigns', models.DO_NOTHING)
    user_id = models.BigIntegerField()
    management_date = models.DateTimeField(blank=True, null=True)
    tipification_id = models.CharField(max_length=255, blank=True, null=True)
    contact = models.CharField(max_length=255, blank=True, null=True)
    observations = models.TextField(blank=True, null=True)
    management_next_date = models.DateTimeField(blank=True, null=True)
    management_next_date_manual = models.IntegerField()
    reviewed = models.IntegerField()
    status = models.BigIntegerField()
    other_information = models.JSONField(blank=True, null=True)
    vicidial_id = models.BigIntegerField(blank=True, null=True)
    rols = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'management'


class GeneralParameters(models.Model):
    id = models.BigAutoField(primary_key=True)
    campaign = models.ForeignKey('Campaigns', models.DO_NOTHING)
    name = models.CharField(max_length=255)
    general_parameter_type = models.ForeignKey('self', models.DO_NOTHING)
    order = models.IntegerField(blank=True, null=True)
    id_validator = models.IntegerField(blank=True, null=True)
    description = models.CharField(max_length=255)
    is_active = models.IntegerField()
    deleted_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'general_parameters'


class Dues(models.Model):
    id = models.BigAutoField(primary_key=True)
    campaign = models.ForeignKey('Campaigns', models.DO_NOTHING)
    client = models.ForeignKey('Clients', models.DO_NOTHING)
    obligation = models.CharField(max_length=255, blank=True, null=True)
    product = models.CharField(max_length=255, blank=True, null=True)
    disbursement_date = models.DateTimeField(blank=True, null=True)
    final_date = models.DateTimeField(blank=True, null=True)
    last_payment_date = models.DateTimeField(blank=True, null=True)
    delay_start_date = models.DateTimeField(blank=True, null=True)
    last_date_causation = models.DateTimeField(blank=True, null=True)
    amounth_approved = models.CharField(max_length=255, blank=True, null=True)
    int_cte = models.CharField(max_length=255, blank=True, null=True)
    capital_balance = models.FloatField(blank=True, null=True)
    int_overdue = models.FloatField(blank=True, null=True)
    cxc = models.FloatField(blank=True, null=True)
    total_balance = models.FloatField(blank=True, null=True)
    punishment_date = models.DateTimeField(blank=True, null=True)
    days_overdue = models.CharField(max_length=255, blank=True, null=True)
    other_concepts = models.FloatField(blank=True, null=True)
    interest_value_caused = models.FloatField(blank=True, null=True)
    upload_date = models.DateTimeField(blank=True, null=True)
    status = models.CharField(max_length=255, blank=True, null=True)
    other_information = models.JSONField(blank=True, null=True)
    current_capital_balance = models.FloatField(blank=True, null=True)
    current_int_cte = models.FloatField(blank=True, null=True)
    current_other_concepts = models.FloatField(blank=True, null=True)
    current_gxc = models.FloatField(blank=True, null=True)
    final_capital_balance = models.FloatField(blank=True, null=True)
    final_int_cte = models.FloatField(blank=True, null=True)
    final_other_concepts = models.FloatField(blank=True, null=True)
    final_gxc = models.FloatField(blank=True, null=True)
    final_iva = models.FloatField(blank=True, null=True)
    capital_in_promise = models.FloatField(blank=True, null=True)
    days_overdue_in_promise = models.FloatField(blank=True, null=True)
    int_overdue_in_promise = models.FloatField(blank=True, null=True)
    gxc_in_promise = models.FloatField(blank=True, null=True)
    total_value_in_promise = models.FloatField(blank=True, null=True)
    state = models.ForeignKey('GeneralParameters', models.DO_NOTHING, db_column='state', blank=True, null=True)
    new_due_id = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)
    cancellation_date = models.DateTimeField(blank=True, null=True)
    completed_obligation = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'dues'



class DuePromise(models.Model):
    id = models.BigAutoField(primary_key=True)
    due = models.ForeignKey('Dues', models.DO_NOTHING)
    promise = models.ForeignKey('Promises', models.DO_NOTHING)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'due_promise'


class Promises(models.Model):
    id = models.BigAutoField(primary_key=True)
    campaign = models.ForeignKey('Campaigns', models.DO_NOTHING)
    user_id = models.BigIntegerField(blank=True, null=True)
    client = models.ForeignKey('Clients', models.DO_NOTHING)
    management = models.ForeignKey('Management', models.DO_NOTHING, blank=True, null=True)
    pay_date = models.DateTimeField(blank=True, null=True)
    amount_promise = models.CharField(max_length=255, blank=True, null=True)
    promise_state_id = models.BigIntegerField()
    amount_paid = models.CharField(max_length=255, blank=True, null=True)
    promise_compliance_date = models.DateTimeField(blank=True, null=True)
    break_date = models.DateTimeField(blank=True, null=True)
    #discount_type = models.ForeignKey('GeneralParameters', models.DO_NOTHING)
    quota_quantity = models.CharField(max_length=255, blank=True, null=True)
    #agreement_type = models.ForeignKey('GeneralParameters', models.DO_NOTHING)
    date_update = models.DateTimeField(blank=True, null=True)
    observations = models.CharField(max_length=255, blank=True, null=True)
    observations_admin = models.CharField(max_length=255, blank=True, null=True)
    amount = models.CharField(max_length=255, blank=True, null=True)
    answer_id = models.BigIntegerField(blank=True, null=True)
    user_answer_id = models.BigIntegerField(blank=True, null=True)
    type_negotiation = models.ForeignKey('GeneralParameters', models.DO_NOTHING)
    forgiveness_percentage = models.IntegerField()
    quota_value = models.IntegerField()
    other_information = models.JSONField(blank=True, null=True)
    sent_documents = models.IntegerField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)
    rol = models.CharField(max_length=100, blank=True, null=True)
    outstanding_balance = models.CharField(max_length=255, blank=True, null=True)
    total_outstanding_balance = models.CharField(max_length=255, blank=True, null=True)


    class Meta:
        managed = False
        db_table = 'promises'


class QuotaPromises(models.Model):
    id = models.BigAutoField(primary_key=True)
    promise = models.ForeignKey(Promises, models.DO_NOTHING, related_name='quotapromises')
    due = models.ForeignKey('Dues', models.DO_NOTHING)
    numero_cuota = models.IntegerField(blank=True, null=True)
    fecha_pago = models.DateTimeField(blank=True, null=True)
    valor_acuerdo = models.FloatField(blank=True, null=True)
    valor_cuota = models.FloatField(blank=True, null=True)
    quota_state = models.ForeignKey('GeneralParameters', models.DO_NOTHING)
    monto_pagado = models.FloatField(blank=True, null=True)
    aplicacion_gxc = models.FloatField(blank=True, null=True)
    aplicacion_intereses = models.FloatField(blank=True, null=True)
    aplicacion_capital = models.FloatField(blank=True, null=True)
    dias_mora = models.IntegerField(blank=True, null=True)
    iva = models.FloatField(blank=True, null=True)
    intereses_moratorios = models.FloatField(blank=True, null=True)
    current_capital = models.FloatField(blank=True, null=True)
    current_gxc = models.FloatField(blank=True, null=True)
    current_intereses = models.FloatField(blank=True, null=True)
    current_intereses_moratorios = models.FloatField(blank=True, null=True)
    current_quota = models.FloatField(blank=True, null=True)
    current_iva = models.FloatField(blank=True, null=True)
    current_otros_conceptos = models.FloatField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'quota_promises'



class Banks(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=255)
    account_number = models.IntegerField()
    state = models.IntegerField()
    active_campaign = models.IntegerField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'banks'


class PaymentMethods(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=255)
    state = models.IntegerField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'payment_methods'

class Pays(models.Model):
    id = models.BigAutoField(primary_key=True)
    client = models.ForeignKey('Clients', models.DO_NOTHING)
    campaign = models.ForeignKey('Campaigns', models.DO_NOTHING)
    due = models.ForeignKey('Dues', models.DO_NOTHING)
    user_id = models.BigIntegerField(blank=True, null=True)
    obligation_number = models.CharField(max_length=255, blank=True, null=True)
    pay_date = models.DateTimeField(blank=True, null=True)
    pay_type_id = models.IntegerField()
    pay_register_date = models.DateTimeField(blank=True, null=True)
    pay_observations = models.CharField(max_length=255, blank=True, null=True)
    mount_to_pay = models.CharField(max_length=255, blank=True, null=True)
    clasification = models.ForeignKey('GeneralParameters', models.DO_NOTHING)
    internal_campaign = models.CharField(max_length=255, blank=True, null=True)
    applicable_mount = models.CharField(max_length=255, blank=True, null=True)
    consequence = models.CharField(max_length=255, blank=True, null=True)
    pay = models.FloatField(blank=True, null=True)
    payment_institution = models.CharField(max_length=255, blank=True, null=True)
    promise = models.ForeignKey('Promises', models.DO_NOTHING, blank=True, null=True)
    pay_capital = models.FloatField()
    pay_gxc = models.FloatField()
    pay_int_cte = models.FloatField()
    pay_int_overdue = models.FloatField()
    pay_iva = models.FloatField()
    pay_other_concepts = models.FloatField()
    state = models.BigIntegerField()
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)
    bank = models.ForeignKey('Banks', models.DO_NOTHING, blank=True, null=True)
    payment_method = models.ForeignKey('PaymentMethods', models.DO_NOTHING, blank=True, null=True)
    cost_center_name = models.CharField(max_length=255, blank=True, null=True)
    cost_center_value = models.CharField(max_length=255, blank=True, null=True)
    reference = models.CharField(max_length=255)
    real_value_payment = models.CharField(max_length=255)
    origin = models.CharField(max_length=255)

    class Meta:
        managed = False
        db_table = 'pays'

class JudicialTitles(models.Model):
    id = models.BigAutoField(primary_key=True)
    campaign = models.ForeignKey('Campaigns', models.DO_NOTHING)
    client = models.ForeignKey('Clients', models.DO_NOTHING)
    user_id = models.IntegerField()
    value = models.FloatField()
    is_in_favor = models.BigIntegerField()
    is_reclaimed = models.BigIntegerField()
    observations = models.CharField(max_length=2500, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'judicial_titles'



class VCities(models.Model):
    id = models.PositiveBigIntegerField(primary_key=True)
    city_name = models.CharField(max_length=255, db_collation='utf8mb4_unicode_ci')
    department = models.CharField(max_length=255, db_collation='utf8mb4_unicode_ci')
    city = models.CharField(max_length=65535, db_collation='utf8mb4_unicode_ci')

    class Meta:
        managed = False  # Created from a view. Don't remove.
        db_table = 'v_cities'


class JudicialProcesses(models.Model):
    id = models.BigAutoField(primary_key=True)
    campaign = models.ForeignKey('Campaigns', models.DO_NOTHING)
    client = models.ForeignKey('Clients', models.DO_NOTHING)
    last_state = models.CharField(max_length=255, blank=True, null=True)
    where_is_it_checked = models.CharField(max_length=255, blank=True, null=True)
    process_number = models.CharField(max_length=255, blank=True, null=True)
    process_state = models.CharField(max_length=255, blank=True, null=True)
    process_state_detail = models.CharField(max_length=255, blank=True, null=True)
    last_action = models.CharField(max_length=255, blank=True, null=True)
    city_id = models.IntegerField(blank=True, null=True)
    court = models.CharField(max_length=255, blank=True, null=True)
    court_email = models.CharField(max_length=255, blank=True, null=True)
    confirmation_assignments = models.BigIntegerField(blank=True, null=True)
    request_precautionary_measures = models.BigIntegerField(blank=True, null=True)
    observations = models.CharField(max_length=255, blank=True, null=True)
    asset_seized = models.CharField(max_length=550, blank=True, null=True)
    court_costs = models.FloatField()
    user_id = models.BigIntegerField()
    other_information = models.JSONField(blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'judicial_processes'


class Parameters(models.Model):
    id = models.BigAutoField(primary_key=True)
    campaign = models.ForeignKey('Campaigns', models.DO_NOTHING)
    type = models.CharField(max_length=10)
    name = models.CharField(max_length=255, blank=True, null=True)
    default_value = models.CharField(max_length=1024, blank=True, null=True)
    unit = models.CharField(max_length=255, blank=True, null=True)
    foreign_value_id = models.CharField(max_length=50, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'parameters'


class C1VDues(models.Model):
    state = models.IntegerField()
    current_days_overdue = models.IntegerField()
    current_int_overdue = models.IntegerField()
    intereses_moratorios = models.IntegerField()
    current_gxc = models.IntegerField()
    current_total_value = models.IntegerField()
    campaign_id = models.IntegerField()
    client_id = models.IntegerField()
    obligation = models.CharField(max_length=255)
    product = models.IntegerField()
    disbursement_date = models.IntegerField()
    final_date = models.IntegerField()
    last_payment_date = models.IntegerField()
    delay_start_date = models.IntegerField()
    capital_in_promise = models.IntegerField()
    days_overdue_in_promise = models.IntegerField()
    int_overdue_in_promise = models.IntegerField()
    gxc_in_promise = models.IntegerField()
    total_value_in_promise = models.IntegerField()
    new_due_id = models.IntegerField()
    last_date_causation = models.IntegerField()
    amounth_approved = models.IntegerField()
    int_cte = models.IntegerField()
    capital_balance = models.IntegerField()
    int_overdue = models.IntegerField()
    cxc = models.IntegerField()
    total_balance = models.IntegerField()
    punishment_date = models.IntegerField()
    days_overdue = models.IntegerField()
    other_concepts = models.IntegerField()
    interest_value_caused = models.IntegerField()
    upload_date = models.IntegerField()
    current_capital_balance = models.IntegerField()
    current_int_cte = models.IntegerField()
    current_other_concepts = models.IntegerField()
    final_capital_balance = models.IntegerField()
    final_int_cte = models.IntegerField()
    final_other_concepts = models.IntegerField()
    final_gxc = models.IntegerField()
    final_iva = models.IntegerField()
    status = models.IntegerField()
    other_information = models.IntegerField()
    created_at = models.IntegerField()
    updated_at = models.IntegerField()
    deleted_at = models.IntegerField()
    identification = models.IntegerField()

    class Meta:
        managed = False  # Created from a view. Don't remove.
        db_table = 'c1_v_dues'


class UploadDetails(models.Model):
    id = models.BigAutoField(primary_key=True)
    id_upload = models.BigIntegerField()
    id_upload_file = models.BigIntegerField()
    ids_register = models.CharField(max_length=255)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'upload_details'


class PaysQuotaPromises(models.Model):
    id = models.BigAutoField(primary_key=True)
    pay = models.ForeignKey('Pays', models.DO_NOTHING, blank=True, null=True)
    quota_promise = models.ForeignKey('QuotaPromises', models.DO_NOTHING, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'pays_quota_promises'



class TempOracleTelefono(models.Model):
    identificacion = models.CharField(db_column='IDENTIFICACION', max_length=32)
    numero_tel = models.BigIntegerField(db_column='NUMERO_TEL')
    indicativo = models.CharField(db_column='INDICATIVO', max_length=11, blank=True, null=True)
    tipo = models.CharField(db_column='TIPO', max_length=45, blank=True, null=True)
    lugar = models.CharField(db_column='LUGAR', max_length=75, blank=True, null=True)
    comentarios = models.CharField(db_column='COMENTARIOS', max_length=300, blank=True, null=True)
    estado = models.CharField(db_column='ESTADO', max_length=60, blank=True, null=True)
    fecha_creacion = models.DateTimeField(db_column='FECHA_CREACION', blank=True, null=True)
    ocupado = models.IntegerField(db_column='OCUPADO')
    no_contesta = models.IntegerField(db_column='NO_CONTESTA')
    contacto_efectivo = models.IntegerField(db_column='CONTACTO_EFECTIVO')
    entidad = models.CharField(db_column='ENTIDAD', max_length=75, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'temp_oracle_telefono'

class Phones(models.Model):
    id = models.BigAutoField(primary_key=True)
    client = models.ForeignKey('Clients', models.DO_NOTHING)
    user_id = models.BigIntegerField()
    campaign = models.ForeignKey('Campaigns', models.DO_NOTHING)
    telephone = models.CharField(max_length=255, blank=True, null=True)
    telephone_type_id = models.IntegerField()
    place_id = models.IntegerField()
    comments = models.CharField(max_length=255, blank=True, null=True)
    city_id = models.IntegerField(blank=True, null=True)
    contact_date = models.DateTimeField(blank=True, null=True)
    busy = models.IntegerField(blank=True, null=True)
    not_answer = models.IntegerField(blank=True, null=True)
    effective_contact = models.IntegerField(blank=True, null=True)
    is_active = models.IntegerField()
    bloque_busqueda = models.IntegerField()
    bloque_busqueda_created = models.DateTimeField(blank=True, null=True)
    observations = models.CharField(max_length=2500, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'phones'
        unique_together = (('client', 'telephone'),)




class Adresses(models.Model):
    id = models.BigAutoField(primary_key=True)
    campaign = models.ForeignKey('Campaigns', models.DO_NOTHING)
    client = models.ForeignKey('Clients', models.DO_NOTHING)
    user_id = models.IntegerField()
    adress = models.CharField(max_length=255, blank=True, null=True)
    comments = models.CharField(max_length=255, blank=True, null=True)
    place = models.ForeignKey('GeneralParameters', models.DO_NOTHING)
    city_id = models.IntegerField(blank=True, null=True)
    neighborhood = models.CharField(max_length=255, blank=True, null=True)
    is_active = models.IntegerField()
    bloque_busqueda = models.IntegerField()
    bloque_busqueda_created = models.DateTimeField(blank=True, null=True)
    observations = models.CharField(max_length=2500, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'adresses'
        unique_together = (('client', 'adress'),)

class TempOracleDireccion(models.Model):
    identificacion = models.CharField(db_column='IDENTIFICACION', max_length=96)
    direccion = models.CharField(db_column='DIRECCION', max_length=900, blank=True, null=True)
    ciudad = models.CharField(db_column='CIUDAD', max_length=180, blank=True, null=True)
    lugar = models.CharField(db_column='LUGAR', max_length=75, blank=True, null=True)
    estado = models.CharField(db_column='ESTADO', max_length=30, blank=True, null=True)
    fecha_creacion = models.DateTimeField(db_column='FECHA_CREACION', blank=True, null=True)
    barrio = models.CharField(db_column='BARRIO', max_length=180, blank=True, null=True)
    departamento = models.CharField(db_column='DEPARTAMENTO', max_length=180, blank=True, null=True)
    comentarios = models.CharField(db_column='COMENTARIOS', max_length=300, blank=True, null=True)
    entidad = models.CharField(db_column='ENTIDAD', max_length=75, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'temp_oracle_direccion'

class Emails(models.Model):
    id = models.BigAutoField(primary_key=True)
    campaign = models.ForeignKey('Campaigns', models.DO_NOTHING)
    client = models.ForeignKey('Clients', models.DO_NOTHING)
    user_id = models.BigIntegerField()
    email = models.CharField(max_length=255)
    is_active = models.IntegerField()
    contact_count = models.IntegerField()
    observations = models.CharField(max_length=2500, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)
    deleted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'emails'