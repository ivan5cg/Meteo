from types import SimpleNamespace

import numpy as np
import pandas as pd

from meteodash.alertas import Alerta, alertas_del_lugar

AHORA = pd.Timestamp("2026-01-10 07:30", tz="Europe/Madrid")
INDICE = pd.date_range("2026-01-10", periods=48, freq="h", tz="Europe/Madrid")


def _ensemble(rachas, miembros=10):
    """Ensemble en el que cada miembro vale `rachas` (lista de miembros o escalar) en todas las horas."""

    valores = np.full((len(INDICE), miembros), np.nan)
    valores[:] = rachas
    df = pd.DataFrame(valores, index=INDICE, columns=[f"m{i}" for i in range(miembros)])
    vacio = pd.DataFrame(0.0, index=INDICE, columns=df.columns)
    return {"temperatura": vacio, "precipitacion": vacio, "rachas": df}


def _ciudad(*alertas):
    return SimpleNamespace(alertas=alertas)


def test_sin_alertas_configuradas_no_hay_nada():
    assert alertas_del_lugar(_ciudad(), _ensemble(100), None, AHORA) == []


def test_sin_datos_no_hay_nada():
    assert alertas_del_lugar(_ciudad(Alerta("rachas", 50, "x")), None, None, AHORA) == []


def test_rachas_saltan_al_llegar_al_umbral_en_el_porcentaje_de_miembros():
    alerta = Alerta("rachas", 50, "Viento fuerte", prob=30)
    # 4 de 10 miembros (40 %) llegan a 50 km/h
    miembros = [60] * 4 + [10] * 6
    ens = _ensemble(np.array(miembros))
    disparadas = alertas_del_lugar(_ciudad(alerta), ens, None, AHORA)
    assert {d["fecha"] for d in disparadas} == {INDICE[0].date(), INDICE[-1].date()}
    assert disparadas[0]["alerta"] is alerta
    assert "40 %" in disparadas[0]["dato"]


def test_rachas_no_saltan_por_debajo_del_porcentaje():
    alerta = Alerta("rachas", 50, "Viento fuerte", prob=30)
    ens = _ensemble(np.array([60] * 2 + [10] * 8))  # 20 %
    assert alertas_del_lugar(_ciudad(alerta), ens, None, AHORA) == []


def test_fuera_del_tramo_horario_no_salta():
    alerta = Alerta("rachas", 50, "Viento fuerte", horas=(8, 20))
    ens = _ensemble(10)
    ens["rachas"].loc[ens["rachas"].index.hour >= 22] = 100  # solo de noche
    assert alertas_del_lugar(_ciudad(alerta), ens, None, AHORA) == []


def test_de_hoy_solo_cuenta_lo_que_queda():
    alerta = Alerta("rachas", 50, "Viento fuerte", horas=(8, 20))
    ens = _ensemble(10)
    ens["rachas"].loc[ens["rachas"].index.hour == 9] = 100  # a las 9, antes de `ahora`=11:30
    ahora = pd.Timestamp("2026-01-10 11:30", tz="Europe/Madrid")
    fechas = {d["fecha"] for d in alertas_del_lugar(_ciudad(alerta), ens, None, ahora)}
    assert INDICE[0].date() not in fechas
    assert INDICE[-1].date() in fechas


def test_helada_salta_con_minima_igual_o_inferior():
    alerta = Alerta("helada", 0, "Hielo", horas=(0, 24))
    ens = _ensemble(5)
    ens["temperatura"] = pd.DataFrame(-2.0, index=INDICE, columns=ens["rachas"].columns)
    disparadas = alertas_del_lugar(_ciudad(alerta), ens, None, AHORA)
    assert disparadas and "-2º" in disparadas[0]["dato"]
