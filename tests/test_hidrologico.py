import pandas as pd
import pytest

from meteodash import hidrologico


@pytest.mark.parametrize("fecha, inicio", [
    ("2025-09-30", "2024-10-01"),
    ("2025-10-01", "2025-10-01"),
    ("2026-01-15", "2025-10-01"),
])
def test_inicio_año_cambia_el_1_de_octubre(fecha, inicio):
    assert hidrologico.inicio_año(fecha) == pd.Timestamp(inicio)


def test_nombre_año():
    assert hidrologico.nombre_año(pd.Timestamp("2025-10-01")) == "2025-26"
    assert hidrologico.nombre_año(pd.Timestamp("1999-10-01")) == "1999-00"


def test_acumulada_suma_y_cuenta_dias_sin_dato():
    inicio = pd.Timestamp("2025-10-01")
    dias = pd.date_range(inicio, periods=5)
    lluvia = pd.Series([1.0, None, 2.0, 0.0, 3.0], index=dias)
    total, faltan = hidrologico.acumulada(lluvia, inicio)
    assert faltan == 1
    assert list(total) == [1.0, 1.0, 3.0, 3.0, 6.0]


def test_acumulada_sin_datos_del_año():
    lluvia = pd.Series([5.0], index=[pd.Timestamp("2020-01-01")])
    total, faltan = hidrologico.acumulada(lluvia, pd.Timestamp("2025-10-01"))
    assert total.empty and faltan == 0


def test_acumulada_salta_el_29_de_febrero_en_la_posicion_pero_lo_suma():
    inicio = pd.Timestamp("2023-10-01")  # el año hidrológico 2023-24 incluye el 29/02/2024
    dias = pd.date_range(inicio, "2024-03-01")
    total, _ = hidrologico.acumulada(pd.Series(1.0, index=dias), inicio)
    assert len(total) == len(dias) - 1
    assert total.iloc[-1] == len(dias)


def test_normal_acumulada_tiene_365_dias_y_acaba_en_la_suma_anual():
    normales = {mes: 10.0 for mes in range(1, 13)}
    serie = hidrologico.normal_acumulada(normales, pd.Timestamp("2025-10-01"))
    assert len(serie) == 365
    assert serie.is_monotonic_increasing
    assert serie.iloc[-1] == pytest.approx(120.0)
