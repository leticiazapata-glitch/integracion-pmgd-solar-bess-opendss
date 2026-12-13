# -*- coding: utf-8 -*-
"""
Created on Sat Dec 12 23:21:33 2026

@author: letiz
"""

import py_dss_interface
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

def construir_sistema_completo(dss):
    """Construye el alimentador de 23 kV con PMGD FV (9 MW), Control Volt-Var y BESS (2 MW / 6 MWh)."""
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

    # Transformador elevador de 12 MVA para albergar FV + BESS
    dss.text(
        "New Transformer.Trafo_PMGD phases=3 windings=2 xhl=6 %loadloss=0.8 "
        "wdg=1 bus=Barra_23kV_PCC conn=delta kv=23 kva=12000 "
        "wdg=2 bus=Barra_06kV_Planta conn=wye kv=0.6 kva=12000"
    )

    # Planta Solar FV 9,0 MW con Control Volt-Var
    dss.text(
        "New PVSystem.Planta_FV phases=3 bus1=Barra_06kV_Planta kv=0.6 "
        "irrad=1.0 pmpp=9000 kva=10000 pf=1.0 %cutin=0.05 %cutout=0.05"
    )
    dss.text("New XYCurve.Curva_VoltVar npts=4 Xarray=[0.92, 0.98, 1.02, 1.06] Yarray=[0.44, 0.0, 0.0, -0.44]")
    dss.text(
        "New InvControl.Control_FV PVSystemList=[Planta_FV] mode=VOLTVAR "
        "voltage_curvex_ref=rated vvc_curve1=Curva_VoltVar deltaQ_factor=0.35"
    )

    # Sistema BESS: 2,0 MW (2000 kW) / 6,0 MWh (6000 kWh), eficiencia 95%
    dss.text(
        "New Storage.BESS_Planta phases=3 bus1=Barra_06kV_Planta kv=0.6 "
        "kwrated=2000 kwhrated=6000 %stored=30 %reserve=20 %effcharge=95 %effdischarge=95 %idlingkW=0"
    )

    dss.text("Set Voltagebases=[110, 23, 0.6]")
    dss.text("Calcvoltagebases")
    dss.text("Set maxcontroliter=50")


# Parte 1: Simulación horaria con despacho de baterías (BESS)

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
construir_sistema_completo(dss)

# Parámetros operativos del BESS
p_bess_max_mw = 2.0
e_bess_max_mwh = 6.0
eficiencia = 0.95
soc = 0.30  # Inicia el día con 30% de carga (1,8 MWh)

soc_hist = []
p_bess_hist = []      # >0 = Descarga (inyecta a red), <0 = Carga (absorbe de FV)
v_pcc_bess = []
p_subestacion_bess = []

for h in horas:
    dss.text(f"Set loadmult={perfil_demanda[h]}")
    dss.text(f"Edit PVSystem.Planta_FV irrad={perfil_solar[h]}")

    # Lógica de despacho horario (Peak Shaving Solar + Respaldo Punta Nocturna)
    if 10 <= h <= 14 and soc < 0.90:
        # Cargar BESS con excedente solar sin superar SOC = 90%
        energia_disponible_carga = (0.90 - soc) * e_bess_max_mwh / eficiencia
        p_carga = min(p_bess_max_mw, energia_disponible_carga)
        dss.text(f"Edit Storage.BESS_Planta state=CHARGING %charge={(p_carga/p_bess_max_mw)*100}")
        soc += (p_carga * eficiencia) / e_bess_max_mwh
        p_bess_mw = -p_carga

    elif 19 <= h <= 22 and soc > 0.20:
        # Descargar BESS en horario punta nocturno sin bajar de SOC = 20%
        energia_disponible_descarga = (soc - 0.20) * e_bess_max_mwh * eficiencia
        p_descarga = min(p_bess_max_mw, energia_disponible_descarga)
        dss.text(f"Edit Storage.BESS_Planta state=DISCHARGING %discharge={(p_descarga/p_bess_max_mw)*100}")
        soc -= (p_descarga / eficiencia) / e_bess_max_mwh
        p_bess_mw = +p_descarga

    else:
        dss.text("Edit Storage.BESS_Planta state=IDLING")
        p_bess_mw = 0.0

    dss.text("solve")

    dss.circuit.set_active_bus("Barra_23kV_PCC")
    v_pcc_bess.append(dss.bus.vmag_angle_pu[0])
    p_subestacion_bess.append(-dss.circuit.total_power[0] / 1000)
    p_bess_hist.append(p_bess_mw)
    soc_hist.append(soc * 100)

df_bess = pd.DataFrame({
    "Hora": horas,
    "Solar [MW]": np.round(np.array(perfil_solar) * 9.0, 2),
    "BESS [MW]": np.round(p_bess_hist, 2),
    "SOC [%]": np.round(soc_hist, 1),
    "Subestación [MW]": np.round(p_subestacion_bess, 2),
    "V_PCC [pu]": np.round(v_pcc_bess, 4)
})

print("\n=== Operación integrada 24H: PMGD FV (9 MW) + VOLT-VAR + BESS (2 MW / 6 MWh) ===")
print(df_bess.to_string(index=False))

# Gráfico de operación del BESS y perfil de tensión resultante
fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(9.5, 9), sharex=True)

# Panel 1: Potencia BESS y Flujo en Subestación
ax1.bar(horas, p_bess_hist, color="#17becf", alpha=0.85, label="Potencia BESS [MW] (<0 Carga Solar | >0 Descarga Punta)")
ax1.plot(horas, p_subestacion_bess, color="#2ca02c", linestyle="--", linewidth=2, label="Potencia Subestación [MW]")
ax1.axhline(0, color="black", linewidth=0.8)
ax1.set_ylabel("Potencia [MW]")
ax1.set_title("Gestión Energética Integrada: PMGD Solar 9 MW + Volt-Var + BESS 2 MW / 6 MWh")
ax1.grid(True, linestyle=":", alpha=0.7)
ax1.legend(loc="upper left")

# Panel 2: Estado de Carga (SOC) de la batería
ax2.plot(horas, soc_hist, color="#ff7f0e", marker="s", markersize=4, linewidth=2.3, label="Estado de Carga BESS (SOC) [%]")
ax2.axhline(90, color="red", linestyle=":", linewidth=1.1, label="SOC Máximo (90%) / Mínimo (20%)")
ax2.axhline(20, color="red", linestyle=":", linewidth=1.1)
ax2.set_ylabel("SOC [%]")
ax2.set_ylim(10, 100)
ax2.grid(True, linestyle=":", alpha=0.7)
ax2.legend(loc="upper left")

# Panel 3: Perfil de Tensión en Barra_23kV_PCC
ax3.plot(horas, v_pcc_bess, color="#1f77b4", marker="o", markersize=4, linewidth=2.3, label="V_PCC con FV + Volt-Var + BESS [pu]")
ax3.axhline(1.06, color="red", linestyle="-.", linewidth=1.2, label="Límite Superior Norma (1,06 pu)")
ax3.axhline(0.94, color="orange", linestyle="-.", linewidth=1.2, label="Límite Inferior Norma (0,94 pu)")
ax3.set_xlabel("Hora del día [h]")
ax3.set_ylabel("Tensión PCC [pu]")
ax3.set_xticks(horas)
ax3.set_ylim(0.93, 1.08)
ax3.grid(True, linestyle=":", alpha=0.7)
ax3.legend(loc="upper left")

plt.tight_layout()
plt.savefig("resultado_bess_24h.png", dpi=300)
plt.show()


# Parte 2: Estudio de cortocircuito en punto de conexión (BARRA_23KV_PCC)

def simular_falla(tipo_falla):
    """Calcula corriente total de falla y aporte del PMGD+BESS en Barra_23kV_PCC."""
    construir_sistema_completo(dss)
    # Desactivar controles iterativos para foto instantánea subtransitoria de falla
    dss.text("Edit InvControl.Control_FV enabled=false")
    dss.text("Edit PVSystem.Planta_FV irrad=1.0")
    dss.text("Edit Storage.BESS_Planta state=DISCHARGING %discharge=100")

    if tipo_falla == "3F":
        dss.text("New Fault.Falla_PCC phases=3 bus1=Barra_23kV_PCC r=0.0001")
    elif tipo_falla == "1F":
        dss.text("New Fault.Falla_PCC phases=1 bus1=Barra_23kV_PCC.1 r=0.0001")

    dss.text("solve")

    # Corriente total en el punto de falla (Fase A)
    dss.circuit.set_active_element("Fault.Falla_PCC")
    i_falla_ka = dss.cktelement.currents_mag_ang[0] / 1000.0

    # Aporte de corriente desde el transformador elevador del PMGD+BESS (lado 23 kV)
    dss.circuit.set_active_element("Transformer.Trafo_PMGD")
    i_aporte_pmgd_ka = dss.cktelement.currents_mag_ang[0] / 1000.0

    return i_falla_ka, i_aporte_pmgd_ka

icc3_total, icc3_pmgd = simular_falla("3F")
icc1_total, icc1_pmgd = simular_falla("1F")

df_cc = pd.DataFrame([
    {
        "Tipo de Falla en PCC (23 kV)": "Cortocircuito Trifásico (3φ)",
        "I_cc Total [kA]": round(icc3_total, 3),
        "Aporte PMGD + BESS [kA]": round(icc3_pmgd, 3),
        "Participación PMGD [%]": round((icc3_pmgd / icc3_total) * 100, 1)
    },
    {
        "Tipo de Falla en PCC (23 kV)": "Cortocircuito Monofásico a Tierra (1φ-T)",
        "I_cc Total [kA]": round(icc1_total, 3),
        "Aporte PMGD + BESS [kA]": round(icc1_pmgd, 3),
        "Participación PMGD [%]": round((icc1_pmgd / icc1_total) * 100, 1)
    }
])

print("\n=== Estudio de cortocircuito en punto de conexión (BARRA 23 kV PCC) ===")
print(df_cc.to_string(index=False))