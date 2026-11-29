"""Reglas de diseño del profesor, verificadas sobre el código fuente del dominio.

La corrección repetida fue: el comportamiento que depende del tipo o del estado
se delega (polimorfismo), no se decide preguntando por clase. Este test lo vigila.
"""

import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
ARCHIVOS = sorted((RAIZ / "dominio").glob("*.py"))
ARCHIVOS_DEL_BACKEND = ARCHIVOS + sorted((RAIZ / "app").rglob("*.py"))


def sin_comentarios(archivo: Path) -> str:
    """Código sin docstrings ni comentarios (ahí se puede nombrar lo que se prohíbe)."""
    return re.sub(r'""".*?"""|#.*', "", archivo.read_text(), flags=re.S)


def nombre_relativo(archivo: Path) -> str:
    return str(archivo.relative_to(RAIZ))


@pytest.mark.parametrize("archivo", ARCHIVOS_DEL_BACKEND, ids=nombre_relativo)
def test_el_backend_no_pregunta_por_la_clase_de_los_objetos(archivo):
    codigo = sin_comentarios(archivo)

    assert "isinstance(" not in codigo
    assert "type(" not in codigo
    assert "getattr(" not in codigo
    assert "hasattr(" not in codigo


@pytest.mark.parametrize("archivo", ARCHIVOS_DEL_BACKEND, ids=nombre_relativo)
def test_el_backend_usa_solo_sintaxis_vista_en_la_catedra(archivo):
    """Sin lambda ni dataclass: funciones con nombre y clases comunes con @property.

    Única excepción: app/config.py es la misma clase de configuración de la cátedra.
    """
    codigo = sin_comentarios(archivo)

    assert "lambda" not in codigo
    assert "next(" not in codigo
    if nombre_relativo(archivo) != "app/config.py":
        assert "dataclass" not in codigo


@pytest.mark.parametrize("archivo", ARCHIVOS, ids=nombre_relativo)
def test_el_dominio_no_mira_la_clase_de_un_objeto(archivo):
    assert "__class__" not in sin_comentarios(archivo)


@pytest.mark.parametrize("archivo", ARCHIVOS, ids=nombre_relativo)
def test_el_dominio_solo_usa_la_biblioteca_estandar(archivo):
    importados = re.findall(r"^(?:from|import)\s+([\w.]+)", archivo.read_text(), flags=re.M)
    ajenos = [modulo for modulo in importados if modulo.split(".")[0] not in
              {"dominio", "__future__", "abc", "datetime", "enum", "uuid"}]

    assert ajenos == []


def test_el_dominio_no_toma_la_hora_del_sistema():
    codigo = "".join(sin_comentarios(a) for a in ARCHIVOS)

    assert "datetime.now" not in codigo
    assert "utcnow" not in codigo
