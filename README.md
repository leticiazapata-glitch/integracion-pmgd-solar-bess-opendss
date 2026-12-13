# Integración de Planta Solar FV (PMGD) y Sistema BESS en Red de Distribución (OpenDSS + Python)

Modelado eléctrico, simulación cuasi-dinámica de 24 horas, generación automatizada de diagrama unifilar y estudio de cortocircuito de un **Pequeño Medio de Generación Distribuida (PMGD) fotovoltaico de 9,0 MW** acoplado a un **sistema de almacenamiento en baterías (BESS) de 2,0 MW / 6,0 MWh** en un alimentador radial de distribución de **23 kV**, desarrollado mediante **OpenDSS** y automatizado en **Python** (`py-dss-interface`, `pandas`, `matplotlib`).

![Diagrama Unifilar OpenDSS](img/diagrama_unifilar_opendss.png)

---

## Arquitectura y Parámetros del Sistema

* **Red externa (110 kV):** Equivalente de transmisión con potencia de cortocircuito Scc3φ = 2000 MVA (Scc1φ = 1800 MVA) y regulación de tap en cabecera a 1,03 pu.
* **Transformador de subestación (`Trafo_SE`):** 110 / 23 kV, 15 MVA, grupo vectorial `Dyn11`, impedancia de cortocircuito uk = 10%, pérdidas en cobre 0,5%.
* **Alimentador radial de media tensión (23 kV, 12 km totales):**
  * Conductor aéreo trifásico: R1 = 0,25 Ω/km, X1 = 0,38 Ω/km, R0 = 0,65 Ω/km, X0 = 1,20 Ω/km, capacidad térmica Imáx = 350 A.
  * Topología en 3 tramos: **Tramo 1 (3 km)** hacia `Barra_23kV_N1` (Carga 1: 1,5 MW, cos φ = 0,95), **Tramo 2 (4 km)** hacia `Barra_23kV_N2` (Carga 2: 2,0 MW, cos φ = 0,93) y **Tramo 3 (5 km)** hacia el Punto de Conexión Común `Barra_23kV_PCC` (Carga 3: 1,0 MW, cos φ = 0,95).
* **Planta híbrida PMGD + BESS (`Barra_06kV_Planta`):**
  * Transformador elevador (`Trafo_PMGD`): 23 / 0,6 kV, 12 MVA, `Dyn11`, uk = 6%.
  * Planta Solar Fotovoltaica (`Planta_FV`): 9,0 MW pico con inversor de 10 MVA y control activo **Volt-Var**.
  * Sistema de Almacenamiento (`BESS_Planta`): 2,0 MW / 6,0 MWh, eficiencia de carga/descarga η = 95% y ventana operativa de Estado de Carga **20% ≤ SOC ≤ 90%**.
* **Criterio normativo:** Banda de regulación de tensión en media tensión de **±6%** (0,94 pu ≤ V ≤ 1,06 pu), conforme a la Norma Técnica de Conexión y Operación de PMGD en Chile.

---

## Estructura del Repositorio

```text
integracion-pmgd-solar-bess-opendss/
├── README.md
├── bloque1_red_base.py               # Flujo de potencia longitudinal en caso base (sin generación)
├── bloque2_pmgd_24h.py               # Simulación horaria 24h con inyección FV a factor de potencia unitario
├── bloque3_control_voltvar.py        # Mitigación de sobretensión mediante curva Volt-Var (InvControl)
├── bloque4_bess_y_cortocircuito.py   # Despacho integrado BESS (24h) y cálculo de fallas 3φ / 1φ-T
├── bloque5_diagrama_unifilar.py      # Extracción de estado nodal desde OpenDSS y trazado de unifilar
└── img/
    ├── diagrama_unifilar_opendss.png
    ├── resultado_voltvar_9mw.png
    └── resultado_bess_24h.png
```

---

## Resultados Técnicos Principales

### 1. Flujo de Potencia Base vs. Inyección Solar (9,0 MW)
* **Caso Base (sin generación distribuida, tap 1,00 pu):** A plena demanda (4,50 MW totales), la tensión cae desde 0,9850 pu en cabecera hasta **0,9618 pu** (ángulo -32,86°) en `Barra_23kV_PCC`, con potencia suministrada de 4,566 MW + j1,863 MVAr y pérdidas técnicas de **66,39 kW** (1,45%).
* **Con PMGD FV de 9,0 MW (fp = 1,0, tap 1,03 pu):** Al mediodía (máxima irradiancia y mínima demanda local de 1,58 MW), el flujo activo se invierte hacia la subestación y la tensión en el PCC sube hasta **1,0570 pu**, operando al límite de la banda superior normativa (1,06 pu).

### 2. Mitigación de Sobretensión mediante Control Volt-Var (`InvControl`)
Se implementó una curva característica Q(V) con banda muerta entre 0,98 y 1,02 pu y pendiente inductiva hasta Q = -0,44 pu en V = 1,06 pu:
* En las horas de máxima irradiancia, el inversor absorbe hasta **-1,04 MVAr** de potencia reactiva inductiva, reduciendo la tensión máxima en el PCC de **1,0570 pu a 1,0405 pu** (ΔV = -380 V) sin recortar potencia activa solar (*curtailment*).

![Control Volt-Var en PMGD 9 MW](img/resultado_voltvar_9mw.png)

### 3. Despacho Horario Integrado con BESS (2,0 MW / 6,0 MWh)
Partiendo desde SOC₀ = 30% (1,8 MWh), se programó una estrategia de *Peak Shaving* y arbitraje horario:
* **Carga con excedente solar (10:00 – 11:00 h):** El BESS absorbe 2,00 MW y 1,79 MW hasta alcanzar su tope seguro de SOC = 90% (5,4 MWh), amortiguando el flujo inverso en la subestación.
* **Descarga en punta nocturna (19:00 – 20:00 h):** Inyecta 2,00 MW y 1,99 MW hasta llegar a SOC = 20% (1,2 MWh), recortando la demanda máxima en la subestación y sosteniendo el voltaje nocturno en el PCC sobre **1,005 pu**.
* **Estabilidad diaria:** La operación conjunta mantiene el voltaje en `Barra_23kV_PCC` dentro de una franja estrecha entre **0,9950 pu y 1,0410 pu** durante las 24 horas.

![Operación Integrada 24h con BESS](img/resultado_bess_24h.png)

### 4. Estudio de Cortocircuito en el Punto de Conexión (`Barra_23kV_PCC`)

| Tipo de Falla en PCC (23 kV) | Corriente Total de Falla Icc | Aporte Conjunto PMGD + BESS | Participación Renovable |
| :--- | :---: | :---: | :---: |
| **Cortocircuito Trifásico Simétrico (3φ)** | 2,35 kA | 0,30 kA | 12,8% |
| **Cortocircuito Monofásico a Tierra (1φ-T)** | 2,08 kA | 0,26 kA | 12,5% |

---

## Instalación y Ejecución

```bash
git clone [https://github.com/leticiazapata-glitch/integracion-pmgd-solar-bess-opendss.git](https://github.com/leticiazapata-glitch/integracion-pmgd-solar-bess-opendss.git)
cd integracion-pmgd-solar-bess-opendss
pip install py-dss-interface pandas matplotlib numpy
python bloque4_bess_y_cortocircuito.py
```

---

## Autora

**Leticia Zapata Acevedo** — Estudiante de Ingeniería Civil Eléctrica, Facultad de Ciencias Físicas y Matemáticas (FCFM), Universidad de Chile.
