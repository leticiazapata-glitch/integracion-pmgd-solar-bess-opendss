# -*- coding: utf-8 -*-
"""
Created on Sat Dec 12 23:30:07 2026

@author: letiz
"""

import py_dss_interface
import matplotlib.pyplot as plt
import matplotlib.patches as patches

# 1. Construir y resolver el circuito en OpenDSS (Estado mediodía: 12:00 h)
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

dss.text(
    "New Transformer.Trafo_PMGD phases=3 windings=2 xhl=6 %loadloss=0.8 "
    "wdg=1 bus=Barra_23kV_PCC conn=delta kv=23 kva=12000 "
    "wdg=2 bus=Barra_06kV_Planta conn=wye kv=0.6 kva=12000"
)
dss.text(
    "New PVSystem.Planta_FV phases=3 bus1=Barra_06kV_Planta kv=0.6 "
    "irrad=1.0 pmpp=9000 kva=10000 pf=1.0 %cutin=0.05 %cutout=0.05"
)
dss.text("New XYCurve.Curva_VoltVar npts=4 Xarray=[0.92, 0.98, 1.02, 1.06] Yarray=[0.44, 0.0, 0.0, -0.44]")
dss.text(
    "New InvControl.Control_FV PVSystemList=[Planta_FV] mode=VOLTVAR "
    "voltage_curvex_ref=rated vvc_curve1=Curva_VoltVar deltaQ_factor=0.35"
)
dss.text(
    "New Storage.BESS_Planta phases=3 bus1=Barra_06kV_Planta kv=0.6 "
    "kwrated=2000 kwhrated=6000 %stored=60 %reserve=20 %effcharge=95 %effdischarge=95 state=CHARGING %charge=100"
)

dss.text("Set Voltagebases=[110, 23, 0.6]")
dss.text("Calcvoltagebases")
dss.text("Set loadmult=0.35")  # Demanda mínima al mediodía (12:00 h)
dss.text("solve")

# 2. Leer tensiones reales resueltas desde OpenDSS
nombres_barras = [
    "Barra_110kV", "Barra_23kV_Cabecera", "Barra_23kV_N1",
    "Barra_23kV_N2", "Barra_23kV_PCC", "Barra_06kV_Planta"
]
v_pu = {}
for b in nombres_barras:
    dss.circuit.set_active_bus(b)
    v_pu[b] = dss.bus.vmag_angle_pu[0]

# 3. Dibujar el Diagrama Unifilar con simbología eléctrica
fig, ax = plt.subplots(figsize=(12, 6.2))
ax.set_xlim(0, 12)
ax.set_ylim(0, 6.5)
ax.axis("off")

ax.text(6.0, 6.15, "Diagrama Unifilar del Sistema Modelado en OpenDSS (Estado Mediodía: 12:00 h)",
        ha="center", va="center", fontsize=13, fontweight="bold", color="#1a2530")
ax.text(6.0, 5.82, "Alimentador Radial 23 kV (12 km) + PMGD Solar FV (9 MW, Volt-Var) + BESS (2 MW / 6 MWh)",
        ha="center", va="center", fontsize=9.5, color="#4a5568")

y_main = 3.8

# Red Externa 110 kV
grid_box = patches.FancyBboxPatch((0.3, y_main - 0.45), 1.1, 0.9, boxstyle="round,pad=0.05",
                                  facecolor="#edf2f7", edgecolor="#2b6cb0", linewidth=2)
ax.add_patch(grid_box)
ax.text(0.85, y_main + 0.12, "RED 110 kV", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#2b6cb0")
ax.text(0.85, y_main - 0.18, "MVAsc=2000", ha="center", va="center", fontsize=7.5, color="#2d3748")
ax.plot([1.45, 1.9], [y_main, y_main], color="black", linewidth=2)

def dibujar_barra(x, y_centro, alto, etiqueta, v_val, offset_y=0.75):
    ax.plot([x, x], [y_centro - alto/2, y_centro + alto/2], color="#1a202c", linewidth=4.5)
    ax.text(x, y_centro + offset_y, etiqueta, ha="center", va="bottom", fontsize=8, fontweight="bold", color="#1a202c")
    color_v = "#2f855a" if 0.94 <= v_val <= 1.06 else "#c53030"
    ax.text(x, y_centro + offset_y - 0.25, f"{v_val:.4f} pu", ha="center", va="bottom",
            fontsize=7.5, fontweight="bold", color="white",
            bbox=dict(boxstyle="round,pad=0.2", facecolor=color_v, edgecolor="none"))

dibujar_barra(1.9, y_main, 1.1, "B1 (110 kV)", v_pu["Barra_110kV"], offset_y=0.85)

# Trafo Subestación 110/23 kV
ax.plot([1.9, 2.35], [y_main, y_main], color="black", linewidth=1.8)
ax.add_patch(patches.Circle((2.55, y_main), 0.22, fill=False, edgecolor="#2b6cb0", linewidth=2))
ax.add_patch(patches.Circle((2.82, y_main), 0.22, fill=False, edgecolor="#2b6cb0", linewidth=2))
ax.text(2.68, y_main - 0.42, "Trafo SE\n110/23 kV\n15 MVA (Dyn11)", ha="center", va="top", fontsize=7.2, color="#2d3748")
ax.plot([3.04, 3.45], [y_main, y_main], color="black", linewidth=1.8)

# Barras y Tramos de 23 kV
dibujar_barra(3.45, y_main, 1.3, "Cabecera\n(23 kV)", v_pu["Barra_23kV_Cabecera"], offset_y=0.95)

ax.plot([3.45, 5.15], [y_main, y_main], color="#2d3748", linewidth=2.2)
ax.text(4.3, y_main + 0.12, "Tramo 1 (3 km)", ha="center", va="bottom", fontsize=7.5, color="#2d3748")
dibujar_barra(5.15, y_main, 1.3, "Barra N1\n(23 kV)", v_pu["Barra_23kV_N1"], offset_y=0.95)

ax.plot([5.15, 6.85], [y_main, y_main], color="#2d3748", linewidth=2.2)
ax.text(6.0, y_main + 0.12, "Tramo 2 (4 km)", ha="center", va="bottom", fontsize=7.5, color="#2d3748")
dibujar_barra(6.85, y_main, 1.3, "Barra N2\n(23 kV)", v_pu["Barra_23kV_N2"], offset_y=0.95)

ax.plot([6.85, 8.65], [y_main, y_main], color="#2d3748", linewidth=2.2)
ax.text(7.75, y_main + 0.12, "Tramo 3 (5 km)", ha="center", va="bottom", fontsize=7.5, color="#2d3748")
dibujar_barra(8.65, y_main, 1.5, "Barra PCC\n(23 kV)", v_pu["Barra_23kV_PCC"], offset_y=1.05)

# Cargas distribuidas
def dibujar_carga(x, y_inicio, etiqueta):
    y_fin = y_inicio - 0.85
    ax.plot([x, x], [y_inicio, y_fin], color="black", linewidth=1.6)
    tri = patches.Polygon([[x - 0.14, y_fin], [x + 0.14, y_fin], [x, y_fin - 0.25]],
                          closed=True, facecolor="#dd6b20", edgecolor="#9c4221", linewidth=1.2)
    ax.add_patch(tri)
    ax.text(x, y_fin - 0.32, etiqueta, ha="center", va="top", fontsize=7.2, color="#2d3748")

dibujar_carga(5.15, y_main - 0.4, "Carga 1\n1,5 MW")
dibujar_carga(6.85, y_main - 0.4, "Carga 2\n2,0 MW")
dibujar_carga(8.65, y_main - 0.5, "Carga 3\n1,0 MW")

# Trafo PMGD 23/0,6 kV
ax.plot([8.65, 9.15], [y_main, y_main], color="black", linewidth=1.8)
ax.add_patch(patches.Circle((9.35, y_main), 0.20, fill=False, edgecolor="#2f855a", linewidth=2))
ax.add_patch(patches.Circle((9.60, y_main), 0.20, fill=False, edgecolor="#2f855a", linewidth=2))
ax.text(9.47, y_main - 0.40, "Trafo PMGD\n23/0,6 kV\n12 MVA", ha="center", va="top", fontsize=7.2, color="#2d3748")
ax.plot([9.80, 10.25], [y_main, y_main], color="black", linewidth=1.8)

# Barra Colectora 0,6 kV + Solar FV + BESS
dibujar_barra(10.25, y_main, 1.6, "Bus Planta\n(0,6 kV)", v_pu["Barra_06kV_Planta"], offset_y=1.1)

y_pv = y_main + 0.45
ax.plot([10.25, 10.65], [y_pv, y_pv], color="black", linewidth=1.6)
ax.add_patch(patches.FancyBboxPatch((10.65, y_pv - 0.35), 1.15, 0.7, boxstyle="round,pad=0.04",
                                    facecolor="#fefcbf", edgecolor="#d69e2e", linewidth=1.8))
ax.text(11.22, y_pv + 0.1, "Solar FV", ha="center", va="center", fontsize=8, fontweight="bold", color="#975a16")
ax.text(11.22, y_pv - 0.15, "9,0 MW | Volt-Var", ha="center", va="center", fontsize=6.8, color="#744210")

y_bess = y_main - 0.45
ax.plot([10.25, 10.65], [y_bess, y_bess], color="black", linewidth=1.6)
ax.add_patch(patches.FancyBboxPatch((10.65, y_bess - 0.35), 1.15, 0.7, boxstyle="round,pad=0.04",
                                    facecolor="#e6fffa", edgecolor="#319795", linewidth=1.8))
ax.text(11.22, y_bess + 0.1, "BESS", ha="center", va="center", fontsize=8, fontweight="bold", color="#234e52")
ax.text(11.22, y_bess - 0.15, "2 MW / 6 MWh", ha="center", va="center", fontsize=6.8, color="#285e61")

ax.text(6.0, 0.35, "Nota: Diagrama generado leyendo directamente las barras y tensiones resueltas desde el motor OpenDSS.",
        ha="center", va="center", fontsize=8, style="italic", color="#4a5568")

plt.tight_layout()
plt.savefig("diagrama_unifilar_opendss.png", dpi=300)
plt.show()