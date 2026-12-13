# -*- coding: utf-8 -*-
"""
Created on Sat Dec 12 23:15:36 2026

@author: letiz
"""

import py_dss_interface
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# 1. Inicializar OpenDSS y construir la red base (con tap de subestación en 1,03 pu)
dss = py_dss_interface.DSS()
dss.text("clear")

dss.text("New Circuit.Alimentador_PMGD basekv=110 pu=1.03 phases=3 bus1=Barra_110kV angle=0 MVAsc3=2000 MVAsc1=1800")

dss.text(
    "New Transformer.Trafo_SE phases=3 windings=2 xhl=10 %loadloss=0.5 "
    "wdg=1 bus=Barra_110kV conn=delta kv=110 kva=15000 "
    "wdg=2 bus=Barra_23kV_Cabecera conn=wye kv=23 kva=15000"
)

dss.text("New Linecode.Conductor_23kV nphases=3 r1=0.25 x1=0.38 r0=0.65 x0=1.20 c1=0 c0=0 normamps=350 units=km")
dss.text("New Line.Tramo1 phases=3 bus1=Barra_23kV_Cabecera bus2=Barra_23kV_N1  linecode=Conductor_23kV length=3 units=km")
dss.text("New Line.Tramo2 phases=3 bus1=Barra_23kV_N1       bus2=Barra_23kV_N2  linecode=Conductor_23kV length=4 units=km")
dss.text("New Line.Tramo3 phases=3 bus1=Barra_23kV_N2       bus2=Barra_23kV_PCC linecode=Conductor_23kV length=5 units=km")

dss.text("New Load.Carga1 phases=3 bus1=Barra_23kV_N1  kv=23 kw=1500 pf=0.95 model=1")
dss.text("New Load.Carga2 phases=3 bus1=Barra_23kV_N2  kv=23 kw=2000 pf=0.93 model=1")
dss.text("New Load.Carga3 phases=3 bus1=Barra_23kV_PCC kv=23 kw=1000 pf=0.95 model=1")

# 2. Agregar Transformador Elevador y Planta Solar FV de 6,0 MW en Barra_23kV_PCC
dss.text(
    "New Transformer.Trafo_PMGD phases=3 windings=2 xhl=6 %loadloss=0.8 "
    "wdg=1 bus=Barra_23kV_PCC conn=delta kv=23 kva=8000 "
    "wdg=2 bus=Barra_06kV_Planta conn=wye kv=0.6 kva=8000"
)

# PVSystem: pmpp = 6000 kW (6 MW), kva = 6600 kVA (sobredimensionamiento 1,1x del inversor), pf = 1.0
dss.text(
    "New PVSystem.Planta_FV phases=3 bus1=Barra_06kV_Planta kv=0.6 "
    "irrad=1.0 pmpp=6000 kva=6600 pf=1.0 %cutin=0.05 %cutout=0.05"
)

dss.text("Set Voltagebases=[110, 23, 0.6]")
dss.text("Calcvoltagebases")

# 3. Perfiles horarios de 24 horas (00:00 a 23:00)
horas = np.arange(24)

# Multiplicador de demanda (mínima al mediodía, máxima en horario punta nocturno)
perfil_demanda = [
    0.45, 0.40, 0.38, 0.36, 0.38, 0.45,  # 00:00 - 05:00
    0.55, 0.65, 0.60, 0.50, 0.42, 0.38,  # 06:00 - 11:00
    0.35, 0.35, 0.38, 0.45, 0.55, 0.70,  # 12:00 - 17:00
    0.85, 0.95, 1.00, 0.95, 0.80, 0.60   # 18:00 - 23:00
]

# Perfil de irradiancia solar (en pu de 1000 W/m2)
perfil_solar = [
    0.00, 0.00, 0.00, 0.00, 0.00, 0.00,  # 00:00 - 05:00
    0.02, 0.15, 0.38, 0.62, 0.82, 0.95,  # 06:00 - 11:00
    1.00, 0.98, 0.88, 0.72, 0.50, 0.25,  # 12:00 - 17:00
    0.05, 0.00, 0.00, 0.00, 0.00, 0.00   # 18:00 - 23:00
]

# 4. Simulación hora a hora: Escenario A (Sin Solar) vs Escenario B (Con PMGD Solar 6 MW)
v_pcc_sin_solar = []
v_pcc_con_solar = []
p_solar_mw = []
p_demanda_mw = []
p_subestacion_mw = []

for h in horas:
    mult_c = perfil_demanda[h]
    irrad = perfil_solar[h]

    # --- A) Simular primero SIN planta solar (irrad = 0) ---
    dss.text(f"Set loadmult={mult_c}")
    dss.text("Edit PVSystem.Planta_FV irrad=0.0")
    dss.text("solve")
    dss.circuit.set_active_bus("Barra_23kV_PCC")
    v_pcc_sin_solar.append(dss.bus.vmag_angle_pu[0])

    # --- B) Simular CON planta solar activa ---
    dss.text(f"Edit PVSystem.Planta_FV irrad={irrad}")
    dss.text("solve")
    dss.circuit.set_active_bus("Barra_23kV_PCC")
    v_pcc_con_solar.append(dss.bus.vmag_angle_pu[0])

    # Guardar potencias del escenario con solar
    p_demanda_mw.append(4.5 * mult_c)
    p_solar_mw.append(6.0 * irrad)
    p_subestacion_mw.append(-dss.circuit.total_power[0] / 1000)  # Negativo = flujo inverso hacia transmisión

df_24h = pd.DataFrame({
    "Hora": horas,
    "Demanda [MW]": np.round(p_demanda_mw, 2),
    "Solar FV [MW]": np.round(p_solar_mw, 2),
    "Subestación [MW]": np.round(p_subestacion_mw, 2),
    "V_PCC Sin Solar [pu]": np.round(v_pcc_sin_solar, 4),
    "V_PCC Con Solar [pu]": np.round(v_pcc_con_solar, 4),
})

print("\n=== Resultados horarios en el punto de conexión (BARRA 23kV PCC) ===")
print(df_24h.to_string(index=False))

v_max = max(v_pcc_con_solar)
hora_max = horas[np.argmax(v_pcc_con_solar)]
print(f"\nTensión máxima registrada en PCC: {v_max:.4f} pu a las {hora_max}:00 hrs (Límite norma: 1,0600 pu)")

# 5. Gráfico doble: Potencias (arriba) y Perfil de Tensión 24h (abajo)
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 7), sharex=True)

# Panel superior: Balance de potencias
ax1.plot(horas, p_demanda_mw, label="Demanda Alimentador [MW]", color="#1f77b4", linewidth=2)
ax1.plot(horas, p_solar_mw, label="Generación Solar FV [MW]", color="#ff7f0e", linewidth=2.2)
ax1.plot(horas, p_subestacion_mw, label="Potencia Subestación [MW] (<0 = Flujo Inverso)", color="#2ca02c", linestyle="--", linewidth=1.8)
ax1.axhline(0, color="black", linewidth=0.8)
ax1.set_ylabel("Potencia Activa [MW]")
ax1.set_title("Operación Horaria del Alimentador con PMGD Solar de 6 MW (Sin Control)")
ax1.grid(True, linestyle=":", alpha=0.7)
ax1.legend(loc="upper left")

# Panel inferior: Tensión en Barra_23kV_PCC
ax2.plot(horas, v_pcc_sin_solar, label="V_PCC Sin Solar (Caso Base)", color="#7f7f7f", linestyle="--", linewidth=2)
ax2.plot(horas, v_pcc_con_solar, label="V_PCC Con Solar 6 MW (pf = 1,0)", color="#d62728", marker="o", markersize=4, linewidth=2.2)
ax2.axhline(1.06, color="red", linestyle="-.", linewidth=1.3, label="Límite Superior Norma (+6% = 1,06 pu)")
ax2.axhline(0.94, color="orange", linestyle="-.", linewidth=1.3, label="Límite Inferior Norma (-6% = 0,94 pu)")
ax2.fill_between(horas, 1.06, v_pcc_con_solar, where=(np.array(v_pcc_con_solar) > 1.06), color="red", alpha=0.2, label="Zona de Sobretensión")
ax2.set_xlabel("Hora del día [h]")
ax2.set_ylabel("Tensión en PCC [pu]")
ax2.set_xticks(horas)
ax2.set_ylim(0.93, 1.09)
ax2.grid(True, linestyle=":", alpha=0.7)
ax2.legend(loc="upper left")

plt.tight_layout()
plt.show()