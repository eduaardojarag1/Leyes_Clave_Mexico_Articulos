# Catálogo de servicios — Telecomunicaciones, peritaje y cumplimiento digital (Puebla)

> Borrador v0.1 · 10-dic-2026 · Factor Clave Analytics
> Base: informe *"Sábanas de llamadas en México: marco legal, análisis forense y automatización"* y *"Glosario Maestro de Telecomunicaciones, RF, Celular y Seguridad"* (72 términos, 6 categorías).

---

## 1. Qué dicen los documentos (lo que importa para el negocio)

| # | Hallazgo | Por qué importa para vender |
|---|---|---|
| 1 | El marco cambió: la LFTR y el IFT ya no existen. Hoy rigen la **LMTR (art. 183)**, la **CRT** y la **LFPDPPP 2025**. | Muchos despachos, dictámenes y plantillas en Puebla siguen citando la ley abrogada → hay demanda de **actualización y contraperitaje**. |
| 2 | La SCJN (tesis 1a. VI/2024 y AR 193/2026) exige **orden de juez federal** para entregar sábanas. | La licitud del origen es el primer punto de ataque o de defensa → el servicio vale por **método y legalidad**, no por "conseguir datos". |
| 3 | Una sábana ubica la **celda que atendió**, no al teléfono. "Estuvo en el domicilio X" es contraperitable. | En México no hay estándar pericial formal → quien adopte ISO/IEC 27037/27042, SWGDE y FSA DIG 200 se diferencia de inmediato. |
| 4 | El valor está en un **pipeline reproducible**: hash SHA-256 → ingesta → E.164 → UTC/IANA → esquema canónico → grafos/KML. | Es exactamente tu perfil (Python, SQL, BI). Es **automatizable y vendible como producto**. |
| 5 | En materias civil, familiar, laboral y mercantil **no se puede** pedir la sábana de un tercero; comprarla es delito. | Hay que ofrecer las **vías lícitas** (datos propios, aportación voluntaria, prueba trasladada) y decir "no" a lo demás: eso genera confianza. |
| 6 | Padrón de líneas por CURP: último corte **31-12-2026** (terminación 8 → 15-dic, 9 → 31-dic). | Oportunidad **inmediata** con empresas que tienen flotillas de líneas. |
| 7 | Búsqueda de personas: el Protocolo Homologado (DOF 25-03-2026) obliga a pedir sábanas georreferenciadas y entregarlas a las Comisiones de Búsqueda. | Las familias pueden proponer peritos independientes → servicio de alto impacto social en Puebla (Comisión de Búsqueda de Personas del Estado de Puebla). |
| 8 | El glosario cubre redes IP, RF, celular, seguridad e IoT. | Base técnica para una segunda línea "no forense": redes, VoIP y seguridad para PyMEs y despachos. |

**Posicionamiento propuesto:**
> *"Ingeniería de datos y telecomunicaciones con trazabilidad legal en Puebla: convertimos registros técnicos en evidencia defendible y procesos digitales en cumplimiento verificable."*

---

## 2. Clientes objetivo en Puebla

| Segmento | Dolor principal | Línea de servicio |
|---|---|---|
| Abogados penalistas (defensa y asesoría jurídica de víctimas) | Reciben sábanas en PDF/Excel que no saben leer ni atacar | A, F |
| Defensoría Pública / Fiscalía / Comisión de Búsqueda (vía contrato o licitación) | Volumen de casos, falta de analistas | A, B, E |
| Familias y colectivos de búsqueda | Nadie les explica los datos de la carpeta | B (precio social) |
| Empresas medianas (logística, transporte, call centers, restaurantes, maquila) | Flotillas de líneas, fraude telefónico, SIM swap, datos personales | C, D |
| Despachos y notarías | Plantillas desactualizadas, cumplimiento LFPDPPP | D, E |
| Aseguradoras y financieras | Fraude por SIM swap y suplantación | C |
| Universidades y colegios de abogados | Capacitación actualizada | F |

---

## 3. Catálogo de servicios

Precios: **hipótesis iniciales en MXN, sin IVA**, para validar con 3–5 despachos antes de publicarlos.

### Línea A — Peritaje y análisis forense de telecomunicaciones

| Clave | Servicio | Qué incluye | Entregable | Base legal / técnica | Precio hipótesis |
|---|---|---|---|---|---|
| A1 | **Dictamen de análisis de sábana de llamadas** | Verificación de licitud de origen, hash SHA-256, normalización E.164 y horaria (IANA), estadística de comunicaciones, contactos frecuentes, perfil horario | Dictamen con la estructura del CNPP (9 apartados) + anexos reproducibles | Art. 183 LMTR, art. 303 CNPP, ISO/IEC 27037/27042 | $18,000–45,000 por línea/periodo |
| A2 | **Contraperitaje / revisión técnica de dictamen** | Revisión con lista de verificación de 9 puntos (orden judicial, cadena de custodia, zona horaria, catálogo de radiobases, "antena más cercana", lenguaje de certeza) | Informe de debilidades + preguntas para el interrogatorio | Tesis 1a. VI/2024, AR 193/2026, U.S. v. Evans (referencia comparada) | $12,000–30,000 |
| A3 | **Geolocalización histórica por celdas** | Reconstrucción de ruta, co-localización, zona de pernocta, Timing Advance; ubicación expresada como **área compatible** | Mapas KML/KMZ con leyenda de incertidumbre | SWGDE 2025 (TA), FSA DIG 200 como referencia voluntaria | $15,000–35,000 |
| A4 | **Verificación RF en campo (survey)** | Medición pasiva de celdas servidoras en puntos clave, con equipo y fecha documentados (NetMonster / equipo de medición) | Reporte de survey con fotos, coordenadas y celdas observadas | Sección 3 del informe; **sólo recepción pasiva** | $8,000–20,000 por jornada |
| A5 | **Análisis de vínculos (grafos)** | Grafo dirigido y ponderado, centralidades, comunidades (parámetros y semilla documentados), filtrado de números de servicio | Grafo interactivo HTML con hash + tabla de métricas | NetworkX/Gephi; sección 2 del informe | $10,000–25,000 |
| A6 | **Fusión multi-fuente** | Sincronización de sábana con telepeaje, video, extracciones del teléfono **obtenidas lícitamente**; reporte de coincidencias **y contradicciones** | Línea de tiempo unificada | Sección 4.1 del informe | $20,000–50,000 |
| A7 | **Acompañamiento en audiencia** | Preparación del perito o del abogado, ensayo de interrogatorio y contrainterrogatorio técnico | Guía de interrogatorio + asistencia | Sistema acusatorio (CNPP) | $6,000–12,000 por audiencia |

### Línea B — Coadyuvancia técnica en búsqueda de personas

| Clave | Servicio | Qué incluye | Entregable | Precio |
|---|---|---|---|---|
| B1 | **Análisis de datos de la carpeta para familias** | Último punto conocido (área), ruptura de patrón 24–72 h, círculo de último contacto, resurrección de equipo (IMEI) — **sólo sobre lo que entregue la autoridad** | Informe en lenguaje claro para la familia | Precio social / pro bono / financiado por fundación |
| B2 | **Propuesta de diligencias** | Escrito técnico para que la Fiscalía pida: ampliar periodo, catálogo de radiobases, TA, consulta por IMEI | Escrito para presentar ante Fiscalía / Comisión de Búsqueda de Puebla | Incluido en B1 |
| B3 | **Taller para colectivos** | Cómo leer una sábana, qué pedir, qué no hacer | Material didáctico | Gratuito o patrocinado |

> Línea de reputación: no es la de mayor ingreso, pero posiciona la marca en Puebla y da casos (anonimizados) para tu portafolio.

### Línea C — Seguridad telefónica y de red para empresas y personas

| Clave | Servicio | Qué incluye | Entregable | Precio hipótesis |
|---|---|---|---|---|
| C1 | **Respuesta a SIM swap / suplantación** | Cronología: reposición del chip vs. movimientos bancarios (con datos **del propio cliente**), integración de evidencia para denuncia y reclamación al banco | Expediente técnico + línea de tiempo | $5,000–15,000 |
| C2 | **Auditoría de fraude en telefonía corporativa (PBX/SIP)** | Análisis de los CDR **del propio conmutador de la empresa**: Wangiri, toll fraud, llamadas internacionales anómalas | Reporte de anomalías + reglas de bloqueo | $10,000–30,000 |
| C3 | **Evaluación de seguridad de red** | VLAN, firewall, VPN, Wi-Fi, segmentación de cámaras y POS (términos del glosario) | Informe de hallazgos con prioridad | $12,000–40,000 |
| C4 | **Revisión defensiva de anomalías RF en instalaciones** | Comparación de celdas observadas vs. catálogo esperado, degradación a 2G, LAC/TAC anómalos (indicadores de IMSI catcher) | Informe de indicadores, no concluyente | $15,000–35,000 |

### Línea D — Cumplimiento legal-digital (Puebla + federal)

| Clave | Servicio | Qué incluye | Entregable | Precio hipótesis |
|---|---|---|---|---|
| D1 | **Diagnóstico LFPDPPP 2025** | Inventario de datos, aviso de privacidad, bases de legitimación, medidas de seguridad, datos sensibles (ubicación) | Informe + aviso de privacidad + plan de remediación | $15,000–45,000 |
| D2 | **Política de dispositivos y monitoreo laboral lícito** | Uso de equipos y líneas de la empresa sin tocar comunicaciones personales | Política + aviso + consentimiento | $8,000–20,000 |
| D3 | **Flotilla de líneas y padrón CURP** *(urgente a dic-2026)* | Inventario de líneas corporativas, titularidad, riesgo de suspensión, registro antes del corte | Matriz de líneas + checklist | $3,000–10,000 + por línea |
| D4 | **Actualización normativa para despachos** | Plantillas de requerimiento y dictamen que citen art. 183 LMTR, art. 303 CNPP, art. 16 CPEUM, tesis 1a. VI/2024 y AR 193/2026 | Kit de plantillas | $5,000–12,000 |

### Línea E — Automatización y producto (BlaaS)

| Clave | Servicio | Qué incluye | Modelo |
|---|---|---|---|
| E1 | **Motor de normalización de sábanas** | Ingesta XLSX/CSV/PDF/OCR, mapeo por concesionario (YAML), E.164, IANA, deduplicación, trazabilidad fila-a-fila, esquema PostgreSQL + PostGIS | Licencia anual **instalada en el equipo del cliente** (no nube con datos identificables) |
| E2 | **Leyes Clave Puebla** (este repositorio) | Corpus legal versionado por artículo, búsqueda y alertas de reformas | Suscripción mensual para despachos |
| E3 | **Tablero de casos** | Power BI / Looker Studio con estatus, plazos y hallazgos | Implementación + mantenimiento |
| E4 | **Generador de dictámenes** | Plantilla que se llena desde el pipeline con hashes y anexos | Incluido en E1 premium |

### Línea F — Capacitación

| Clave | Curso | Público | Duración |
|---|---|---|---|
| F1 | "Cómo leer y atacar una sábana de llamadas" | Abogados penalistas | 8 h |
| F2 | "Marco 2026: LMTR, CRT, LFPDPPP y SCJN" | Despachos, colegios de abogados | 4 h |
| F3 | "Análisis de datos telefónicos con Python" | Peritos y analistas | 16 h |
| F4 | "Telecomunicaciones para no ingenieros" (glosario) | Abogados, jueces, ministerios públicos | 4 h |

### Línea G — Ingeniería de redes para PyMEs (ingreso estable)

Diseño de red y Wi-Fi, cableado, fibra (GPON/FTTH), VoIP/SIP trunk, segmentación de cámaras y QoS para voz. Es la línea "tradicional" que da flujo mensual mientras crecen las demás.

---

## 4. Escalera de valor

```
Gratis / bajo costo        Entrada              Núcleo                    Recurrente / producto
─────────────────────      ────────────         ─────────────────         ──────────────────────────
Taller B3, webinars F2  →  A2 contraperitaje →  A1 + A3 + A5 dictamen  →  E1 licencia del motor
Diagnóstico exprés D3      C1 SIM swap          A6 fusión multi-fuente    E2 suscripción Leyes Clave
                           D4 plantillas        D1 LFPDPPP                F cursos a instituciones
```

**Paquetes sugeridos**
- **Paquete Defensa:** A2 + A3 + A7 (revisión del dictamen contrario, mapas propios y preparación de audiencia).
- **Paquete Empresa Segura:** D1 + D2 + D3 + C3.
- **Paquete Despacho 2027:** D4 + F2 + suscripción E2.

---

## 5. Lo que NO ofrecemos (y se dice en el contrato)

| No hacemos | Motivo |
|---|---|
| Conseguir sábanas, geolocalizar o pedir datos directamente a Telcel, AT&T, Movistar, Bait u otros | Sólo juez federal autoriza el acceso (art. 16 CPEUM; tesis 1a. VI/2024) |
| Comprar información a empleados de operadoras | Delito; produce prueba ilícita |
| Usar IMSI catchers, interceptar o "rastrear" celulares | Intervención ilícita de comunicaciones |
| Analizar sábanas de terceros en asuntos civiles, familiares, laborales o mercantiles sin vía lícita | Art. 16 excluye esas materias |
| Vigilar a parejas, empleados o particulares | LFPDPPP 2025 y art. 16 |
| Afirmar "estuvo en X lugar" con base en una antena | Técnicamente indefendible |

Cláusula sugerida en cada contrato: *"El cliente declara y acredita el origen lícito del material; sin esa acreditación el encargo se rechaza o se asienta en el dictamen."*

---

## 6. Requisitos para operar en Puebla

1. **Perito:** el CNPP pide título en la materia si está reglamentada; si no, **idoneidad manifiesta**. Documenta tu formación (Ingeniería Industrial + análisis de datos), cursos de forense digital y casos.
2. **Listas de peritos:** revisa las convocatorias del Tribunal Superior de Justicia de Puebla y del Consejo de la Judicatura Federal para inscribirte como auxiliar.
3. **Marca separada:** ya dividiste tus operaciones en dos nombres; conviene que la línea forense (A, B) vaya en una y la de datos/automatización (D, E, G) en la otra para separar riesgos.
4. **Tu propio cumplimiento:** aviso de privacidad, contrato de tratamiento de datos, cifrado en reposo, bitácora, y datos identificables **fuera** de la nube pública (en BigQuery sólo seudonimizados).
5. **Seguro de responsabilidad profesional.**
6. **Ley de Seguridad Privada de Puebla** (ya está en el catálogo de este repositorio): revisar si alguna actividad (p. ej., investigación o revisión RF en instalaciones) entra en una modalidad que requiera autorización estatal.
7. **Acreditación voluntaria:** documentar el método como "validado" (ISO/IEC 27041) y, a mediano plazo, ISO/IEC 17025.

---

## 7. Plan de 90 días hacia un activo vendible

| Fase | Semanas | Entregable |
|---|---|---|
| Validar | 1–3 | Entrevistas con 5 abogados penalistas y 3 empresas; precios ajustados; D3 a la venta ya (corte 31-dic) |
| Construir | 2–8 | Motor E1 v1 (pipeline + pruebas de E.164 y zona horaria + esquema SQL); plantilla de dictamen; procesar leyes clave al repositorio (CNPP, LMTR, LFPDPPP, leyes de Puebla) |
| Demostrar | 6–10 | Caso de demostración con datos **sintéticos**; landing page; curso F2 piloto |
| Vender | 8–13 | Primeros contraperitajes (A2), paquete Despacho 2027 y primeras licencias E1 |

**Qué se vende después:** el método documentado + el motor E1 + el corpus Leyes Clave + la cartera de clientes recurrentes. Eso es lo que da valor a la empresa ante un comprador o socio.

---

## 8. Pendientes por verificar antes de publicar

- Engrose del AR 193/2026 (geolocalización en tiempo real y plazo de 24 vs. 48 h).
- Requisitos exactos para inscribirse como perito en Puebla y en el CJF.
- Mecanismo del padrón CURP para **líneas de personas morales**.
- Si la Ley de Seguridad Privada de Puebla aplica a alguna línea.
- Precios reales del mercado poblano.
