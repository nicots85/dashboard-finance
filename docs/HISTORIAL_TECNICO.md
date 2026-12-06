# Historial técnico desde la Fase 4

Reconstruido del historial de Git (38 commits entre `e25c7c7` y `9392e7a`) y de la
documentación del repo (`docs/C0.md` a `C3.md`, `four_hour_correction.md`,
`paso3_cripto.md`, `grupo2_equity.md`, `paso5_smallcaps.md`,
`paso6_argentina.md`, `auditoria_actualizacion.md`,
`pilot_regression_and_metales.md`, `pruebas.md`). El trabajo va del 4 al 21 de
octubre de 2026, más las correcciones del 5 de diciembre.

## 1. Fase 4: interfaz Streamlit del piloto de Índices (`e25c7c7`)

- Primera pantalla Streamlit real: pestaña Índices con semáforo, régimen de
  mercado, z-score y cointegración.
- Se agregó el régimen «débil» y la paginación completa de Cripto.
- Ajustes inmediatos: formato de la tabla de cointegración cuando el z-spread es
  `None` (`094036e`), notas del semáforo para «sin datos» e historia intradía
  corta de índices (`602dc38`), botón Actualizar con las 6 temporalidades y botón
  rápido 1h/1D con errores claros (`ac24414`).

## 2. Fase 5: activar las seis secciones (4–5 de octubre)

- **Grupo A** (`0c92514`): Metales y Cripto activos, semáforo con antigüedad y
  fuente, ratios Oro/Plata, ETH/BTC y SOL/BTC, macro por sección.
- **Grupo B** (`ae2ff01`): Equity con mapa de calor z por temporalidad y Small
  caps con fuerza relativa IWM/^GSPC.
- **Grupo C** (`39b8597`): Argentina con CCL implícito por empresa, mediana,
  z-score, percentil y dispersión.
- Extras: equivalencias de CCL en configuración y alerta de splits en
  `check_data.py` (`80585a6`), IDs duplicados de widgets corregidos con claves
  por sección (`fbdd2a3`), ventana BYMA–NYSE con zonas horarias reales y aviso de
  z-score del CCL (`32c1ebb`).

## 3. Rediseño C0–C3: protección, textos, piloto y fotos

**C0 (`033c175`) — antes de rediseñar, proteger los datos:**

- Velas sin limpieza automática; correcciones de fuente guardadas en
  `candle_corrections` (valor anterior, nuevo, campos cambiados y cuándo se
  observó).
- Versión por serie en `data_versions`: repetir los mismos datos no cambia la
  versión.
- Respaldos con la API de respaldo de SQLite (no copiar el archivo abierto a
  ciegas), comprimidos en ZIP con comprobante; retención diaria/semanal/mensual
  (7/4/3 períodos), fuera de Git.
- Restauración verificada con `restore_data.py`: integridad, cantidades de todas
  las tablas y fecha del último dato; no pisa un destino existente sin
  `--reemplazar`.
- `update_data.py` respalda antes de la primera actualización del día.
- Trazabilidad de cálculos: fecha de cálculo, último dato usado, versiones de
  series, parámetros y estado «calculable/no calculable».
- Detección conservadora de huecos en `data_notices`; nunca se inventan velas.
- Verificación: 22 pruebas C0 + 5 sintéticas; respaldo de 2.540.701 velas
  restaurado fuera del repo con cantidades idénticas; 82,15 MB → 82,18 MB final.
- Hallazgo: la hora de escritura podía adelantarse 3 horas en esta Mac; se
  corrigieron las escrituras nuevas (UTC explícito), no las horas dudosas
  antiguas.

**C1 (`40d77a4`) — solo presentación:**

- `config/assets.yaml` con nombres completos por símbolo; `config/glossary.yaml`
  con definiciones.
- Tablas y selectores muestran «Nombre (símbolo)»; glosario por pestaña; ayudas
  al pasar el mouse.
- Verificación: 7 pruebas C1, 22 C0 y 5 sintéticas; mismas 23 tablas/columnas y
  mismos valores, solo cambiaron textos.

**C2 (`9ae0613`) — piloto de Índices:**

- VWAP con precio típico `(máx+mín+cierre)/3`, ponderado por volumen, bandas ±1
  y ±2 desvíos ponderados, reinicio de sesión y aviso de «VWAP parcial».
- Sesiones reales: futuros con sesión completa desde 18:00 NY (22:00/23:00 UTC
  según horario de verano) y acciones 09:30–16:00 NY; calendarios con feriados y
  cierres anticipados.
- Referencias negociables: NQ=F→QQQ, ES=F→SPY, YM=F→DIA, RTY=F→IWM; DAX y
  Nikkei sin referencia.
- 4h provisional en UTC; cointegración solo diaria con bloques disjuntos.
- 20 pruebas nuevas C2.

**C3 (`53cbdc4`) — fotos del historial:**

- Fotos versionadas de lo que mostraba el tablero (no de precios): activador
  (`manual_full`, `manual_quick`, `daily`), estado `ok/partial/error`, tardía,
  versión de la app, hash de parámetros, temporalidades incluidas y errores
  visibles.
- Historial en la app: hoy/ayer/semana, evolución por activo, cambios contra la
  foto anterior, comparación A vs B, exportar/importar ZIP con deduplicación.
- No se crea foto al abrir la app ni al cambiar selectores; la foto diaria es a
  las 21:15 de Buenos Aires, y si la máquina estaba apagada se toma al volver
  marcada como tardía.

## 4. Corrección de 4h (`73eb53d`, documentada en `four_hour_correction.md`)

- Auditoría de aperturas reales: índices y acciones/ETF/ADR de EE. UU. abren a
  `:30`; se reconstruyó 4h de sesión (09:30–13:30 y 13:30–16:00 NY) y 4h de
  índices **desde las 1h de NQ/ES/YM/RTY**.
- Se conservaron las 4h viejas como `4h_legacy` (34 series), con archivo de
  generaciones en `four_hour_archives` y metadatos en `four_hour_series`; nada
  se borra antes de reemplazar.
- Futuros: ~3.051 velas con casi 2 años, en vez de 1.159 limitadas a 60 días;
  acciones/ETF: 990–991 velas de sesión.
- Reconstrucción verificada: 48 activos coinciden con el cálculo activo; 613
  resultados comprobados (106 de 4h); 76 comprobaciones correctas.
- Antes/después medido: la dirección histórica cambió entre 12% y 50% según
  activo (incluye el cambio de instrumento en índices, no solo los 30 minutos).

## 5. Fotos ampliadas y reglas de dirección/fuerza (7–8 de octubre)

- `8cc3b82`: las fotos guardan alineación por activo y distancia por
  temporalidad.
- `02f0adf` + `006fce0`: se separó **dirección** (Alcista/Bajista/Lateral) de
  **fuerza** (débil/media/fuerte por ADX con histéresis); pruebas sintéticas y
  gráficos comparativos de las alternativas.
- `42ffb3f`: se eligió la alternativa 3 con zona plana de **0,05 × ATR**;
  glosario, fotos v5 y gráficos PNG con episodios.
- `63c8401`: advertencia sobre detección de caídas y alineación en todas las
  pestañas.

## 6. Refactor genérico y regresión (8–9 de octubre)

- `26e1a77`: `render_indices` se volvió genérico con `config/sections.yaml`;
  `config/indices_pilot.yaml` desapareció.
- `836cbcc`: regresión OLD/NEW: 2.319 elementos comparados, 0 diferencias tras
  corregir cinco parámetros faltantes (`stable_blocks`, `p_threshold`,
  `johansen_diff_lags`, `rolling_step`, `cfdfuture_comparison`). La primera
  versión mostró 67 diferencias reales; no era una carrera de AppTest.
- `d7d7224` + `9014ede`: piloto de Metales con el mismo renderer: ranking común
  de rendimientos, fuerza relativa contra el dólar (DTWEXBGS), ratio Oro/Plata
  con media y desvío, VWAP de Oro/Plata/Cobre, Platino solo diario,
  cointegración Oro/Plata y Oro/Cobre en diario. Regresión completa de Índices
  con 0 diferencias.

## 7. Cripto (`5ea8fa6`, `6769e9e`)

- Piloto UTC: sesión de VWAP a medianoche UTC, sin calendario bursátil; filtro
  por exchange antes de calcular (Binance por defecto, Bybit para Hyperliquid)
  para no mezclar precios y volúmenes de fuentes distintas.
- Ratios ETH/BTC y SOL/BTC con media, desvío, percentil con signo (250
  observaciones, mínimo 20).
- Bloques por escala: 1.000 velas en 1h, 500 en 4h/1D; Solana con modo
  provisional de 4 bloques y rótulo «Estable (provisional)».
- Fotos v7 con ratios, VWAP, exchanges y cobertura de pares.
- Verificación: 91 pruebas aprobadas; regresión de Índices 2.948 elementos y
  Metales 2.556, 0 diferencias.

## 8. Equity (`946413f`, `grupo2_equity.md`)

- Piloto de sesión regular NY con `render_section_pilot`: 11 ETF sectoriales + 7
  grandes tecnológicas; ranking contra S&P 500 en 20 ruedas comunes; mapa de
  calor por distancia porcentual a la EMA 50; 4h de sesión `session_4h_us`;
  cointegración solo 1D.
- Ajustes previos de Cripto verificados: bloques por escala, todos los bloques
  completos evaluados, estado reciente solo con los últimos 5.
- 102 pruebas finales aprobadas; regresión de las tres pestañas previas con 0
  diferencias.

## 9. Cointegración binomial (`f7aef2e`, `676a14a`)

- Regla `binomial_blocks_v1`: prueba unilateral de cola superior sobre bloques
  disjuntos válidos; probabilidad nula de 5% y nivel 5%. Con 6 bloques hacen
  falta 2 confirmaciones; con 13, 3; con 80, 8.
- Una confirmación que no alcanza el mínimo da «sin relación (compatible con
  azar)»; una prueba inválida no se cuenta como negativa.
- Fotos v9 con la definición y la evidencia por par; las anteriores se rotulan
  «regla anterior» sin reescribir su JSON.
- El cambio de regla reclasificó muchos pares a «compatible con azar» (por
  ejemplo BTC/ETH 1h de intermitente a azar: 4 de 80 confirmados contra mínimo
  8).
- Auditoría de la actualización real (`auditoria_actualizacion.md`): 221.784
  claves nuevas, 154 velas corregidas (140 de ellas solo volumen), ninguna con
  variación de cierre ≥10% (máxima 3,71%), 2.804 avisos de hueco: 87 pausas
  normales de calendario y 2.717 posibles faltas con mercado abierto (2.441 en
  Argentina, series poco líquidas).

## 10. Small caps y Argentina (13–15 de octubre)

**Small caps (`676a14a`, `paso5_smallcaps.md`):**

- Cuatro ETF: Russell 2000 (IWM), S&P 600 (IJR), crecimiento (IWO), valor
  (IWN); S&P 500 como denominador externo.
- Ratios IWM/S&P 500 e IWO/IWN: media simple y desvío muestral de 50 cierres
  comunes, percentil con signo (mínimo 20), tendencia por la media contra 5
  cierres atrás.
- Fotos v10; 110 pruebas `unittest` + 5 sintéticas (la suite general se partió
  por límite de 2 horas, sin omitir ninguna).

**Argentina (`dce7bb3`, `paso6_argentina.md`):**

- Pasó a `render_section_pilot` conservando «Vista anterior».
- CCL implícito = precio local × acciones por ADR ÷ precio del ADR (GGAL 10,
  YPF 10, PAM 25, BMA 10, CEPU 10; YPF por el split 10:1 ya ajustado en la
  serie).
- Intradía con velas de 15m dentro de la ventana común BYMA–NYSE: 14:00–20:00
  UTC con horario de verano de EE. UU. y 14:30–20:00 UTC sin él.
- Umbral de dispersión propuesto y fundamentado: **2%** (mediana 0,12%,
  percentil 95 0,82%, 6 de 126 sesiones por encima).
- Fotos v11 con CCL por empresa, mediana, dispersión, ventana usada y política
  de sesiones.
- Brecha contra el dólar A 3500 del BCRA: **propuesta, no implementada** (el
  BCRA no publica CCL; hay rezago de publicación).

## 11. Lectura, avisos y correcciones finales (17–21 de octubre)

- `c189cf3`: avisos de dispersión en dos niveles, guías de uso y propuesta de
  prueba rápida.
- `079652f`: 4h de Argentina desde velas de 1h, marca de liquidez y aviso de
  última foto.
- `8d3cbcc`: primera foto real, instructivo de Windows completo y estado de
  pruebas pausadas.
- `f5f2db1`: dispersión persistente, notas conocidas dentro de las fotos y par
  IWM contra SPY.
- `22199db`: marca de **posible** evento corporativo en el CCL y limpieza de
  avisos eternos (un aviso se resuelve cuando deja de ocurrir).
- `cb9e93e`: `docs/ESTADO.md` y la aclaración de que la marca de evento
  corporativo es «señal posible, no confirmada»; el desfase entre el
  ex-dividendo local y el ADR puede distorsionar el CCL.
- Pruebas rápidas: la copia congelada (`db_fast.db`, 294 MB / 1.361.878 filas
  frente a 700 MB / 3.024.697 de la base grande) está **en pausa** porque la
  primera paridad dio **1.434 diferencias**; las regresiones rápidas se saltean
  sin `FINANCE_TEST_FAST_DB`.

## 12. Ventana nocturna de Yahoo y FRED (21 de octubre y 5 de diciembre)

- `82f5411` (21/10): primer intento de tratar el error nocturno de Yahoo
  («start date cannot be after end date») como «sin datos nuevos».
- `9392e7a` (5/12): se comprobó que ese parche era insuficiente porque el rango
  seguía mal calculado y podía perder velas nuevas en la ventana de la tarea
  (21:15 ART = 00:15 UTC). Corrección definitiva:
  - `yahoo_adapter.py`: fin explícito `end = hoy_UTC + 1 día`, así `start < end`
    siempre; el error real se propaga y no se disfraza de «sin datos».
  - `fred_adapter.py`: reintentos con espera exponencial (5 intentos, base 2 s)
    cuando FRED devuelve un cuerpo vacío o no XML (`ET.ParseError` sobre
    `b'null'`); si persiste, error real. Clave o serie inválidas no se
    reintentan.
  - Pruebas: `test_yahoo_range.py` (ventana 00:15 UTC para GC=F/NQ=F en 1m y
    1h, y recorte al límite de retención), `test_fred_retry.py` y `test_c0.py`
    ajustado.
- **Segundo hallazgo (5/12):** el adaptador ya recortaba el inicio del pedido al
  límite de Yahoo (`max(última vela, ahora − retención)`), pero `daily_run.py`
  no ejecutaba la descarga de referencias del piloto (NQ=F, ES=F, YM=F, QQQ,
  SPY, DIA, IWM). Por eso esas series quedaban congeladas en octubre aunque el
  recorte fuera correcto. Se agregó `update_indices_references.py` a los pasos
  de la corrida diaria y el recorte quedó explícito en el adaptador.
- Verificación en copia: NQ=F y ES=F en 1m pasaron de 2026-10-09 20:59 a
  2026-12-04 21:59 UTC (6.845 velas nuevas cada uno); GC=F y ^NDX conservaron su
  último dato (ya estaban al día).
- **Hueco de 1m:** Yahoo conserva ~30 días de 1m, así que el tramo entre fines
  de octubre y fines de noviembre no se puede recuperar. No se inventaron velas
  (0 velas dentro del hueco); el gráfico de 1m lo avisa como hueco con mercado
  abierto cuando el rango visible lo incluye, y el VWAP muestra «VWAP parcial»
  si el rango empieza dentro del hueco. Las demás temporalidades cubren el
  tramo completo.

## Estado hoy

- Último commit de esta etapa: el de las correcciones de Yahoo/FRED y la
  documentación del historial.
- Base real: última foto `ok`; tarea diaria de las 21:15 ART instalada en
  launchd; Streamlit disponible en el puerto 8501.
- Pendiente del usuario: validar en Windows, confirmar la sesión de VWAP, las
  horas 4h de PrimeXBT y la comparación NQ=F contra USTEC; retomar la copia
  congelada de pruebas si se quiere.
