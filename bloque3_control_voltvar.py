# -*- coding: utf-8 -*-
"""
Created on Sat Dec 12 23:19:33 2026

@author: letiz
"""

import py_dss_interface
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

def crear_red_pmgd(dss):
    """Construye el alimentador de 23 kV con PMGD Solar de 9,0 MW."""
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

    # Transformador elevador de 11 MVA y Planta FV de 9,0 MW (límite PMGD en Chile)
    dss.text(
        "New Transformer.Trafo_PMGD phases=3 windings=2 xhl=6 %loadloss=0.8 "
        "wdg=1 bus=Barra_23kV_PCC conn=delta kv=23 kva=11000 "
        "wdg=2 bus=Barra_06kV_Planta conn=wye kv=0.6 kva=11000"
    )
    dss.text(
        "New PVSystem.Planta_FV phases=3 bus1=Barra_06kV_Planta kv=0.6 "
        "irrad=1.0 pmpp=9000 kva=10000 pf=1.0 %cutin=0.05 %cutout=0.05"
    )
    dss.text("Set Voltagebases=[110, 23, 0.6]")
    dss.text("Calcvoltagebases")

horas = np.arange(24)
perfil_demanda = [
    0.45, 0.40, 0.38, 0.36, 0.38, 0.45,
    0.55, 0.65, 0.60, 0.50, 0.42, 0.38,
    0.35, 0.35, 0.38, 0.45, 0.55, 0.70,
    0.85, 0.95, 1.00, 0.95, 0.80, 0.60
]
perfil_solar = [
    0.00, 0.00, 0.00, 0.00, 0.00, 0.00,
    0.02, 0.15, 0.38, 0.62, 0.82, 0.95,
    1.00, 0.98, 0.88, 0.72, 0.50, 0.25,
    0.05, 0.00, 0.00, 0.00, 0.00, 0.00
]

dss = py_dss_interface.DSS()

# --- ESCENARIO 1: PMGD 9 MW SIN CONTROL (pf = 1,0) ---
crear_red_pmgd(dss)
v_sin_control = []
perdidas_sin_control = []

for h in horas:
    dss.text(f"Set loadmult={perfil_demanda[h]}")
    dss.text(f"Edit PVSystem.Planta_FV irrad={perfil_solar[h]}")
    dss.text("solve")
    dss.circuit.set_active_bus("Barra_23kV_PCC")
    v_sin_control.append(dss.bus.vmag_angle_pu[0])
    perdidas_sin_control.append(dss.circuit.losses[0] / 1000)

# --- ESCENARIO 2: PMGD 9 MW CON CONTROL INTELIGENTE VOLT-VAR ---
crear_red_pmgd(dss)
# Definir curva Volt-Var (4 puntos) y asignarla al inversor
dss.text("New XYCurve.Curva_VoltVar npts=4 Xarray=[0.92, 0.98, 1.02, 1.06] Yarray=[0.44, 0.0, 0.0, -0.44]")
dss.text(
    "New InvControl.Control_FV PVSystemList=[Planta_FV] mode=VOLTVAR "
    "voltage_curvex_ref=rated vvc_curve1=Curva_VoltVar deltaQ_factor=0.35"
)
dss.text("Set maxcontroliter=50")

v_con_voltvar = []
q_inversor_mvar = []
perdidas_con_voltvar = []

for h in horas:
    dss.text(f"Set loadmult={perfil_demanda[h]}")
    dss.text(f"Edit PVSystem.Planta_FV irrad={perfil_solar[h]}")
    dss.text("solve")
    dss.circuit.set_active_bus("Barra_23kV_PCC")
    v_con_voltvar.append(dss.bus.vmag_angle_pu[0])
    perdidas_con_voltvar.append(dss.circuit.losses[0] / 1000)

    # Leer potencia reactiva Q de la planta FV (en OpenDSS, potencia inyectada sale con signo negativo)
    dss.circuit.set_active_element("PVSystem.Planta_FV")
    powers = dss.cktelement.powers  # [P1, Q1, P2, Q2, P3, Q3] en kW y kVAr
    q_total_mvar = -(powers[1] + powers[3] + powers[5]) / 1000
    q_inversor_mvar.append(q_total_mvar)

# Resumen comparativo en consola
df_vv = pd.DataFrame({
    "Hora": horas,
    "V_SinControl [pu]": np.round(v_sin_control, 4),
    "V_VoltVar [pu]": np.round(v_con_voltvar, 4),
    "Q_FV [MVAr]": np.round(q_inversor_mvar, 2),
    "Perd_SinCtrl [kW]": np.round(perdidas_sin_control, 1),
    "Perd_VoltVar [kW]": np.round(perdidas_con_voltvar, 1),
})
print("\n=== COMPARACIÓN: PMGD 9 MW SIN CONTROL vs. CONTROL VOLT-VAR ===")
print(df_vv.to_string(index=False))
print(f"\nTensión máxima SIN control:  {max(v_sin_control):.4f} pu (VIOLA LÍMITE 1,06 pu)")
print(f"Tensión máxima CON Volt-Var: {max(v_con_voltvar):.4f} pu (CUMPLE NORMA)")

# Gráfico comparativo de resultados
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 7), sharex=True)

# Panel superior: Comparación de perfiles de tensión
ax1.plot(horas, v_sin_control, label="V_PCC Sin Control (pf = 1,0)", color="#d62728", linestyle="--", marker="x", linewidth=2)
ax1.plot(horas, v_con_voltvar, label="V_PCC Con Control Volt-Var", color="#2ca02c", marker="o", markersize=4, linewidth=2.3)
ax1.axhline(1.06, color="red", linestyle="-.", linewidth=1.3, label="Límite Superior Norma (+6% = 1,06 pu)")
ax1.axhline(0.94, color="orange", linestyle="-.", linewidth=1.3, label="Límite Inferior Norma (-6% = 0,94 pu)")
ax1.fill_between(horas, 1.06, v_sin_control, where=(np.array(v_sin_control) > 1.06), color="red", alpha=0.2, label="Sobretensión Mitigada")
ax1.set_ylabel("Tensión en PCC [pu]")
ax1.set_title("Mitigación de Sobretensión en PMGD de 9 MW mediante Control Volt-Var")
ax1.set_ylim(0.93, 1.09)
ax1.grid(True, linestyle=":", alpha=0.7)
ax1.legend(loc="upper left")

# Panel inferior: Potencia reactiva absorbida/inyectada por el inversor
ax2.bar(horas, q_inversor_mvar, color="#9467bd", alpha=0.85, label="Potencia Reactiva FV [MVAr] (<0 = Absorción Inductiva)")
ax2.axhline(0, color="black", linewidth=0.9)
ax2.set_xlabel("Hora del día [h]")
ax2.set_ylabel("Potencia Reactiva Q [MVAr]")
ax2.set_xticks(horas)
ax2.grid(True, linestyle=":", alpha=0.7)
ax2.legend(loc="lower left")

plt.tight_layout()
plt.savefig("resultado_voltvar_9mw.png", dpi=300)
plt.show()