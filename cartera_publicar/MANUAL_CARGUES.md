# Manual de Cargues - Cartera Publicar

## Descripción General
Este manual documenta los diferentes tipos de cargues disponibles en el módulo `cartera_publicar`, explicando su funcionalidad y las validaciones que cada uno realiza.

---

## 1. LoadAssigment.py - Cargue de Asignación de Cartera

### Propósito
Carga masiva de clientes con su información de cartera, obligaciones (dues) y datos de suscripción.

### Funcionalidad Principal
- **Carga de Clientes**: Inserta nuevos clientes y actualiza existentes
- **Carga de Obligaciones (Dues)**: Inserta y actualiza información de facturas/obligaciones
- **Estado de Gestión**: Marca clientes como activos (`state_gestion = 1`) si están en el archivo, o inactivos (`state_gestion = 0`) si no aparecen

### Columnas Obligatorias
```
- Código de país
- Número Identificación
- Id cliente
- Nombre Cliente
- Cuenta_Viva
- Canal
- Tipo suscripción
- Estado Suscripción
- Motivo Pausado
- Medio de pago
- Campaña
- Habito de pago mes anterior
- Segmento finaciero
- Tramo Max mes anterior
- Color mes anterior
- Fecha Venc. Min
- Total Cartera
- Fecha factura Min
- Tramo Min
- Tramo Max
- Habito
- Color
- Días de mora
- Vivo
- Segmento financiero
- Asignación cobranza
- META CARTERA
- META CLIENTES
- PAUTA VIVA
- Número (obligación)
- Fecha de Factura/Recibo
- Fecha de vencimiento
- Stage
- Subscription Template
- Total firmado
- Importe adeudado firmado
- Convenio
- Suscripción/Tipo de Pertenencia
- Partner/Tipo de Atención
- Conteo_Identificaciones
- Saldos menores
- Días Vencidos
- Tramo Factura
- Valor_Mensual_Ml
```

### Validaciones

#### 1. **Validación de Columnas**
- Verifica que todas las columnas obligatorias estén presentes
- Error: `'Error: Columnas Obligatorias - {columnas_faltantes}'`

#### 2. **Validación de Identificación**
- El campo `Número Identificación` no puede estar vacío
- Se elimina el primer carácter de la identificación automáticamente
- Se eliminan registros con identificación vacía después de la limpieza

#### 3. **Validación de Duplicados**
- **Clientes**: Se eliminan duplicados por `identification`, manteniendo el primero
- **Obligaciones**: Se eliminan duplicados por `numero_obligacion`, manteniendo el primero

#### 4. **Validación de Fechas**
- Formato esperado: `'%Y/%m/%d %H:%M'` para fechas con hora
- Formato esperado: `'%Y/%m/%d'` para fechas sin hora
- Campos con fechas:
  - `fecha_venc_minima`
  - `fecha_factura_min`
  - `fecha_factura_recibo`
  - `fecha_vencimiento`

#### 5. **Validación de Relaciones**
- Las obligaciones deben tener un `client_id` válido
- Se eliminan obligaciones sin cliente asociado

#### 6. **Manejo de Valores Nulos**
- `numero_obligacion` nulo se convierte en "0"
- Los valores `NaT` (Not a Time) se convierten a `None`
- Los valores `NaN` se convierten a `None`

### Proceso de Actualización
1. Los clientes existentes en DB se actualizan con la nueva información
2. Se marca `state_gestion = 1` para clientes presentes en el archivo
3. Se marca `state_gestion = 0` para clientes que NO están en el archivo
4. Las obligaciones existentes se actualizan, las nuevas se insertan

---

## 2. LoadSMS.py - Cargue de Gestiones SMS

### Propósito
Carga masiva de gestiones tipo SMS enviados a clientes.

### Funcionalidad Principal
- Crea registros de gestión automáticos por cada SMS enviado
- Asocia el SMS con el cliente correspondiente
- Registra el contenido del SMS en observaciones

### Columnas Obligatorias
```
- SMS
- Celular
- Identificacion
```

### Validaciones

#### 1. **Validación de Columnas**
- Verifica que todas las columnas obligatorias estén presentes
- Error: `'Error: Columnas Obligatorias - {columnas_faltantes}'`

#### 2. **Validación de Identificación**
- El campo `Identificacion` no puede estar vacío
- Error registrado: `'CAMPO cedula OBLIGATORIO'`

#### 3. **Validación de Cliente Existente**
- El cliente debe existir en la base de datos
- Error registrado: `'CLIENTE NO ENCONTRADO EN DB'`
- Si no se encuentran clientes válidos, el proceso termina con observación

#### 4. **Validación de Duplicados**
- Se eliminan clientes duplicados por `client_id`

#### 5. **Validación de Observaciones**
- El texto del SMS se limita a 1024 caracteres máximo

### Información de Gestión Creada
```python
- gestion: 33 (tipo de gestión SMS)
- contacto: 4
- tipificacion: 33
- subtipificacion: None
- status: 'creada'
- duration: '00:00:00'
- management_date: fecha/hora actual
- observations: contenido del SMS
- telefono: celular del cliente
```

### Registro de Errores
Se genera un archivo log con errores encontrados:
- Identificaciones vacías
- Clientes no encontrados en DB

---

## 3. LoadDataPays.py - Cargue de Pagos

### Propósito
Carga masiva de información de recaudos/pagos realizados por los clientes.

### Funcionalidad Principal
- Registra pagos efectuados por los clientes
- Almacena información financiera detallada (GAC, capital, etc.)
- Opera dentro de una transacción atómica para garantizar consistencia

### Columnas Obligatorias
```
- Identificación
- Account Name
- Fecha Recaudo
- Amount
- Channel
- Saldo Capital
- % GAC
- Valor GAC
- Franja
```

### Validaciones

#### 1. **Validación de Columnas**
- Verifica que todas las columnas obligatorias estén presentes
- Error: `'Error: Columnas Obligatorias - {columnas_faltantes}'`

#### 2. **Validación de Campos Vacíos**
- **Todas** las columnas obligatorias deben tener valor
- Errores específicos por cada campo:
  - `'CAMPO Identificación OBLIGATORIO'`
  - `'CAMPO Account Name OBLIGATORIO'`
  - `'CAMPO Fecha Recaudo OBLIGATORIO'`
  - `'CAMPO Amount OBLIGATORIO'`
  - `'CAMPO Channel OBLIGATORIO'`
  - `'CAMPO Saldo Capital OBLIGATORIO'`
  - `'CAMPO Franja OBLIGATORIO'`
  - `'CAMPO % GAC OBLIGATORIO'`
  - `'CAMPO Valor GAC OBLIGATORIO'`

#### 3. **Validación de Formato de Datos Numéricos**
- Los siguientes campos deben ser numéricos:
  - `payment_amount`
  - `capital_balance`
  - `value_gac`
- Se redondean a 2 decimales
- El campo `percentage_gac` se convierte de decimal a porcentaje (multiplica por 100)

#### 4. **Validación de Fechas**
- `payment_date` debe tener formato de fecha válido
- Si hay una sola fecha inválida, el proceso se detiene
- Error: `'Se Encontraron Fechas Con Formato Incorrecto'`

#### 5. **Validación de Cliente Existente**
- El cliente debe existir en la base de datos
- Error registrado: `'CLIENTE NO ENCONTRADO EN DB'`
- Si no hay clientes válidos, el proceso termina con observación

#### 6. **Validación de Transaccionalidad**
- Todo el proceso se ejecuta en una transacción atómica
- Si ocurre algún error, se revierten todos los cambios

### Registro de Errores
Se genera un archivo log con:
- Clientes no encontrados en DB
- Errores de validación

---

## 4. LoadDemograficos.py - Cargue de Datos Demográficos

### Propósito
Actualiza información demográfica de contacto de los clientes (teléfonos y emails).

### Funcionalidad Principal
- **Gestión de Teléfonos**: Inserta nuevos números de teléfono y móvil
- **Gestión de Emails**: Inserta nuevos correos electrónicos
- **Gestión Automática**: Crea registros de gestión por cada dato nuevo agregado

### Columnas Obligatorias
```
- Número de Identificación
- Teléfono
- Móvil
- Correo electrónico
```

### Validaciones

#### 1. **Validación de Columnas**
- Verifica que todas las columnas obligatorias estén presentes
- Error: `'Error: Columnas Obligatorias - {columnas_faltantes}'`

#### 2. **Validación de Identificación**
- El campo `Número de Identificación` no puede estar vacío
- Error registrado: `'CAMPO Número de Identificación OBLIGATORIO'`

#### 3. **Validación de Cliente Existente**
- El cliente debe existir en la base de datos
- Si no se encuentran clientes, el proceso termina con observación

#### 4. **Validación de Teléfonos**
- Se eliminan espacios y guiones de los números
- Se unifican teléfonos fijos y móviles en una sola lista
- Se eliminan valores vacíos
- Se verifican contra DB para evitar duplicados
- Se eliminan duplicados dentro del mismo archivo

#### 5. **Validación de Emails**
- Se aplica `strip()` para eliminar espacios
- Se eliminan valores vacíos
- Se verifican contra DB para evitar duplicados por cliente
- Se eliminan duplicados dentro del mismo archivo

### Información de Teléfonos Insertados
```python
- codigo_pais: '57'
- indicativo: '0'
- estado: 'BUENO'
- telefono: número limpio sin espacios ni guiones
```

### Gestiones Automáticas Creadas
Por cada teléfono o email nuevo se crea una gestión:
```python
- gestion: 34
- tipificacion: 35 (Email o Teléfono)
- contacto: ''
- subtipificacion: None
- status: 'creada'
- duration: '00:00:00'
- observations: el email o teléfono agregado
```

### Registro de Errores
Se genera un archivo log con:
- Identificaciones vacías

---

## Manejo General de Errores

### Estructura de Manejo
Todos los cargues implementan un manejo consistente de errores:

```python
try:
    self.process()
    self.upload.state = "finalizado"
except Exception as e:
    # Captura información del error
    self.upload.observations = error_message[0:240]
    self.upload.visibility_error = True
    self.upload.state = "finalizado"
```

### Información Capturada en Errores
- Tipo de excepción
- Nombre del archivo donde ocurrió
- Número de línea del error
- Mensaje descriptivo del error

### Archivo de Log de Errores
Cada cargue genera un archivo de errores con:
- Registros que fallaron validación
- Razón específica del error
- Campos relevantes para identificar el problema

---

## Recomendaciones de Uso

### Antes de Cargar un Archivo
1. Verificar que todas las columnas obligatorias estén presentes
2. Validar formatos de fecha según el tipo de cargue
3. Asegurarse de que las identificaciones estén completas
4. Revisar que no haya valores vacíos en campos obligatorios

### Durante el Cargue
- El sistema marca automáticamente errores visibles si hay problemas
- Revisa el campo `observations` del upload para mensajes específicos

### Después del Cargue
- Revisar el archivo de log de errores generado
- Verificar el campo `reg_act` para cantidad de registros procesados
- Corregir registros con error y volver a cargar si es necesario

---

## Notas Técnicas

### Transacciones
- **LoadDataPays**: Usa transacción atómica completa
- **Otros cargues**: Sin transacción explícita (autocommit)

### Performance
- Se usa `bulk_create` para inserciones masivas
- Se usa `bulk_update` para actualizaciones masivas
- Se minimizan las consultas a DB mediante merge con DataFrames

### Zona Horaria
Todos los cargues usan `timezone.now()` de Django para timestamps consistentes.
