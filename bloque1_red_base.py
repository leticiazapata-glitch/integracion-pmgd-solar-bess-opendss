# -*- coding: utf-8 -*-
"""
Created on Sat Dec 12 23:07:20 2026

@author: letiz
"""

import py_dss_interface
import pandas as pd
import matplotlib.pyplot as plt

# 1. Inicializar el motor de OpenDSS
dss = py_dss_interface.DSS()
dss.text("clear")  # Limpia cualquier circuito previo en memoria

# 2. Definir la fuente equivalente de transmisión (Barra 1: 110 kV)
dss.text("New Circuit.Alimentador_PMGD basekv=110 pu=1.00 phases=3 bus1=Barra_110kV angle=0 MVAsc3=2000 MVAsc1=1800")

# 3. Transformador de Subestación: 110 / 23 kV, 15 MVA, Dyn11, uk = 10%
dss.text(
    "New Transformer.Trafo_SE phases=3 windings=2 xhl=10 %loadloss=0.5 "
    "wdg=1 bus=Barra_110kV conn=delta kv=110 kva=15000 "
    "wdg=2 bus=Barra_23kV_Cabecera conn=wye kv=23 kva=15000"
)

# 4. Tipo de conductor aéreo de 23 kV (parámetros por km)
dss.text("New Linecode.Conductor_23kV nphases=3 r1=0.25 x1=0.38 r0=0.65 x0=1.20 c1=0 c0=0 normamps=350 units=km")

# 5. Tramos del alimentador radial (12 km en total)
dss.text("New Line.Tramo1 phases=3 bus1=Barra_23kV_Cabecera bus2=Barra_23kV_N1 linecode=Conductor_23kV length=3 units=km")
dss.text("New Line.Tramo2 phases=3 bus1=Barra_23kV_N1       bus2=Barra_23kV_N2 linecode=Conductor_23kV length=4 units=km")
dss.text("New Line.Tramo3 phases=3 bus1=Barra_23kV_N2       bus2=Barra_23kV_PCC linecode=Conductor_23kV length=5 units=km")

# 6. Cargas distribuidas (Total: 4,5 MW)
dss.text("New Load.Carga1 phases=3 bus1=Barra_23kV_N1  kv=23 kw=1500 pf=0.95 model=1")
dss.text("New Load.Carga2 phases=3 bus1=Barra_23kV_N2  kv=23 kw=2000 pf=0.93 model=1")
dss.text("New Load.Carga3 phases=3 bus1=Barra_23kV_PCC kv=23 kw=1000 pf=0.95 model=1")

# 7. Definir bases de tensión y resolver flujo de potencia
dss.text("Set Voltagebases=[110, 23]")
dss.text("Calcvoltagebases")
dss.text("solve")

# 8. Extraer resultados por barra usando Pandas
barras = [
    ("Barra_110kV", 0),
    ("Barra_23kV_Cabecera", 0),
    ("Barra_23kV_N1", 3),
    ("Barra_23kV_N2", 7),
    ("Barra_23kV_PCC", 12),
]

resultados = []
for nombre, km in barras:
    dss.circuit.set_active_bus(nombre)
    v_pu = dss.bus.vmag_angle_pu[0]   # Magnitud en pu (Fase A)
    ang = dss.bus.vmag_angle_pu[1]    # Ángulo en grados (Fase A)
    kv_base = dss.bus.kv_base * (3**0.5)  # Tensión base fase-neutro * sqrt(3) = fase-fase
    resultados.append({
        "Barra": nombre,
        "Distancia [km]": km,
        "V [pu]": round(v_pu, 4),
        "V [kV]": round(v_pu * kv_base, 2),
        "Ángulo [°]": round(ang, 2)
    })

df_red_base = pd.DataFrame(resultados)
print("\n=== PERFIL DE TENSIÓN - RED BASE (SIN SOLAR) ===")
print(df_red_base.to_string(index=False))

# Potencia total entregada por la red y pérdidas técnicas
p_red_mw = -dss.circuit.total_power[0] / 1000
q_red_mvar = -dss.circuit.total_power[1] / 1000
perdidas_kw = dss.circuit.losses[0] / 1000

print(f"\nPotencia suministrada por Subestación: {p_red_mw:.3f} MW + j{q_red_mvar:.3f} MVAr")
print(f"Pérdidas técnicas totales en la red:   {perdidas_kw:.2f} kW ({perdidas_kw/(p_red_mw*1000)*100:.2f}%)")

# 9. Graficar el perfil longitudinal de tensión en el alimentador de 23 kV
df_23kv = df_red_base[df_red_base["Barra"] != "Barra_110kV"]

plt.figure(figsize=(8, 4.5))
plt.plot(df_23kv["Distancia [km]"], df_23kv["V [pu]"], marker="o", linewidth=2.5, color="#1f77b4", label="Caso Base (Sin PMGD)")
plt.axhline(1.06, color="red", linestyle="--", linewidth=1.2, label="Límite superior norma (+6% = 1,06 pu)")
plt.axhline(0.94, color="orange", linestyle="--", linewidth=1.2, label="Límite inferior norma (-6% = 0,94 pu)")
plt.title("Perfil de Tensión Longitudinal - Alimentador 23 kV (Caso Base)")
plt.xlabel("Distancia desde la Subestación [km]")
plt.ylabel("Tensión [pu]")
plt.ylim(0.92, 1.08)
plt.grid(True, linestyle=":", alpha=0.7)
plt.legend()
plt.tight_layout()
plt.show()