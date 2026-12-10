"""Pruebas del módulo del modelo. Ejecutar desde la raíz del proyecto:  pytest"""
import json
import pytest
from model.predecir import COLUMNAS, predecir, predecir_varios, semaforo

def test_disco_sin_datos_usa_valores_tipicos():w
    resultado = predecir({})
    assert 0 <= resultado["riesgo"] <= 1
    assert resultado["decision"] == "OK"
    assert set(resultado["datos_usados"]) == set(COLUMNAS)


def test_disco_con_sectores_danados_da_sustituir():
    with open("model/ejemplos/disco_riesgo.json", encoding = "utf-8") as f:
        assert predecir(json.load(f))["decision"] == "Sustituir"


def test_varios_discos():
    with open("model/ejemplos/varios_discos.json", encoding = "utf-8") as f:
        discos = json.load(f)["discos"]
    assert len(predecir_varios(discos)) == len(discos)


@pytest.mark.parametrize("datos", [{"color": "rojo"}, {"smart_5_raw": "mucho"}, {"smart_5_raw": -1},
                                   {"fabricante": "Apple"}, {"disco_nuevo": 3}, "no es un diccionario"])
def test_datos_no_validos_dan_error_claro(datos):
    with pytest.raises(ValueError):
        predecir(datos)


def test_lista_vacia_da_error():
    with pytest.raises(ValueError):
        predecir_varios([])

@pytest.mark.parametrize("datos", [{"smart_5_raw": 0, "delta7_5": 900},
                                   {"smart_5_raw": 300, "delta_5": 100, "delta7_5": 200},
                                   {"smart_197_raw": 50, "delta_197": 400},
                                   {"disco_nuevo": 1, "delta_5": 10}])
def test_discos_imposibles_dan_error_claro(datos):
    with pytest.raises(ValueError, match = "incoherentes"):
        predecir(datos)


def test_datos_que_faltan_se_rellenan_de_forma_coherente():
    resultado = predecir({"smart_5_raw": 300, "delta7_5": 200})
    assert resultado["datos_usados"]["delta_5"] == 200
    assert resultado["datos_usados"]["delta7_5"] <= resultado["datos_usados"]["delta_5"] <= resultado["datos_usados"]["smart_5_raw"]


@pytest.mark.parametrize("valor", ["nan", "inf", "-inf", float("nan"), float("inf")])
def test_valores_no_finitos_dan_error(valor):
    with pytest.raises(ValueError, match="finito"):
        predecir({"smart_5_raw": valor})


# Comprobamos que el semáforo clasifica correctamente el riesgo
def test_semaforo():
    assert semaforo(0.10) == "OK"
    assert semaforo(0.20) == "Vigilar"
    assert semaforo(0.40) == "Vigilar"
    assert semaforo(0.55) == "Sustituir"
    assert semaforo(0.90) == "Sustituir"