from services.api_client import get

def consultar(endpoint, **params):
    params_limpos = {k: v for k, v in params.items() if v not in (None, "", [])}
    return get(endpoint, params_limpos)


def obter_codigo_municipio_por_nome(nome_municipio):
    resultado = get("/municipios", {"nome_municipio": nome_municipio})
    if not resultado or "data" not in resultado:
        return None

    dados = resultado.get("data", [])

    if not dados:
        return None

    return dados[0].get("codigo_municipio")

def obter_codigo_municipio_por_nome(nome_municipio):
    resultado = get("/municipios", {"nome_municipio": nome_municipio})