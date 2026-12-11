import pandas as pd
import pytest

from meteodash import luna

# Fases de referencia del USNO (UTC); el README da unos 2 min de diferencia
FASES_USNO = [
    ("Luna nueva", "2024-04-08 18:21"),  # eclipse solar total
    ("Luna llena", "2025-03-14 06:55"),  # eclipse lunar total
]


@pytest.mark.parametrize("nombre, instante", FASES_USNO)
def test_fase_principal_coincide_con_el_usno(nombre, instante):
    esperado = pd.Timestamp(instante, tz="UTC")
    primera = luna.fases_principales(esperado - pd.Timedelta(days=2), 1)[0]
    assert primera[0] == nombre
    assert abs(primera[2] - esperado) <= pd.Timedelta(minutes=5)


def test_fases_principales_son_cuatro_y_ordenadas():
    desde = pd.Timestamp("2026-01-01", tz="Europe/Madrid")
    fases = luna.fases_principales(desde)
    assert [f[0] for f in fases] != []
    assert all(f[2] >= desde for f in fases)
    assert [f[2] for f in fases] == sorted(f[2] for f in fases)
    assert all(f[2].tz == desde.tz for f in fases)
    # Se suceden cada ~7,4 días
    pasos = [(b[2] - a[2]).days for a, b in zip(fases, fases[1:])]
    assert all(6 <= p <= 9 for p in pasos)


def test_iluminacion_en_nueva_y_llena():
    nueva, crece = luna.iluminacion(pd.Timestamp("2024-04-08 18:21", tz="UTC"))
    assert nueva < 0.01
    llena, _ = luna.iluminacion(pd.Timestamp("2025-03-14 06:55", tz="UTC"))
    assert llena > 0.99


def test_fase_nombra_la_principal_solo_el_dia_que_ocurre():
    dia = luna.fase(pd.Timestamp("2025-03-14 12:00", tz="UTC"))
    assert dia["nombre"] == "Luna llena"
    otro = luna.fase(pd.Timestamp("2025-03-17 12:00", tz="UTC"))
    assert otro["nombre"] != "Luna llena"
    assert 0 <= otro["edad"] < luna.MES_SINODICO


@pytest.mark.parametrize("azimut, esperado", [(0, "norte"), (44, "nordeste"), (180, "sur"), (359, "norte"), (-90, "oeste")])
def test_rumbo(azimut, esperado):
    assert luna.rumbo(azimut) == esperado
