from io import BytesIO, StringIO
import math
import csv
import pandas as pd

from flask import Flask, render_template, request, send_file, Response
from modules.consultas import consultar, obter_codigo_municipio_por_nome

def montar_filtros(endpoint_key, form_data):
    filtros_config = ENDPOINTS[endpoint_key]["filtros"]
    params = {}

    for filtro in filtros_config:
        valor = form_data.get(filtro["name"], "").strip()
        if valor:
            params[filtro["name"]] = valor

    # REGRA ESPECIAL:
    # para unidades_gestoras, se vier nome_municipio, buscar o código
    if endpoint_key == "unidades_gestoras":
        nome_municipio = params.get("nome_municipio")

        if nome_municipio:
            codigo = obter_codigo_municipio_por_nome(nome_municipio)

            if codigo:
                params["codigo_municipio"] = codigo

            # remove nome_municipio da consulta final,
            # pois o endpoint de destino deve usar o código
            params.pop("nome_municipio", None)

    return params

app = Flask(__name__)

ENDPOINTS = {
    "municipios": {
        "grupo": "Informações Básicas",
        "titulo": "Municipíos",
        "path": "/municipios",
        "labels": {
            "codigo_municipio": "Código",
            "nome_municipio": "Município",
            "geoibgeId": "IBGE",
            "geonamesId": "GeoNames"
        },
        "filtros": [
            {"name": "codigo_municipio", "label": "Código do Município"},
            {"name": "nome_municipio", "label": "Nome do Município"},
            {"name": "geoibgeId", "label": "Código IBGE"},
        ],
    },

    "unidades_gestoras": {
        "grupo": "Informações Básicas",
        "titulo": "Unidades Gestoras",
        "path": "/unidades_gestoras",
        "labels": {
            "codigo_municipio": "Código",
            "exercicio_orcamento": "Exercício",
            "codigo_unidade_gestora": "Cod. Und. Gestora",
            "data_referencia": "Referencia",
            "nome_unidade_gestora": "Unidade Gestora",
            "data_criacao": "Criação",
            "data_extincao": "Extinção",
            "numero_lei_criacao": "Lei de Criação"
        },
        "filtros": [
            {"name": "nome_municipio", "label": "Nome do Município"},
            {"name": "exercicio_orcamento", "label": "Exercício"},
        ],
    },

    "funcoes": {
        "grupo": "Informações Básicas",
        "titulo": "Funções",
        "path": "/funcoes",
        "labels": {
            "nome_funcao": "Descrição da Função",
            "codigo_funcao": "Código Função"
        },
        "filtros": [
            {"name": "codigo_funcao", "label": "Código Função"},
            {"name": "nome_funcao", "label": "Descrição da Função"},
        ],
    },

    "orgaos": {
        "grupo": "Informações Básicas",
        "titulo": "Orgãos",
        "path": "/orgaos",
        "filtros": [
            {"name": "codigo_municipio", "label": "Código do Município"},
            {"name": "nome_municipio", "label": "Nome do Município"},
        ],
    },

    "programas": {
        "grupo": "Orçamento Municipal",
        "titulo": "Programas",
        "path": "/programas",
        "labels": {
            "codigo_municipio": "Código Município",
            "nome_municipio": "Município",
            "exercicio_orcamento": "Exercício",
            "codigo_programa": "Código Programa",
            "nome_programa": "Programa",
        },
        "filtros": [
            {"name": "nome_municipio", "label": "Nome do Município"},
            {"name": "exercicio_orcamento", "label": "Exercício"},
        ],
    },

    "agentes_publicos": {
        "grupo": "Cadastro de Pessoal e Folha",
        "titulo": "Agentes Públicos",
        "path": "/agentes_publicos",
        "usa_paginacao_api": True,
        "usa_codigo_municipio_por_nome": True,
        "campos_obrigatorios": ["exercicio_orcamento"],
        "quantidade_maxima": 100,
        "labels": {
            "codigo_municipio": "Cod. Municipio",
            "exercicio_orcamento": "Exercício",
            "codigo_orgao": "Cod. Orgão",
            "codigo_unidade": "Cod. Unidade",
            "cpf_servidor": "CPF",
            "codigo_ingresso": "Ingresso",
            "codigo_vinculo": "Vinculo",
            "numero_expediente_nomeacao": "Exped. Nomeação",
            "codigo_expediente": "Expediente",
            "data_expediente": "Data Expediente",
            "codigo_amparo_legal": "Cod. Amparo",
            "numero_amparo_legal": "Nº amparo",
            "data_amparo_legal": "Data amparo",
            "data_publicacao_amparo_legal": "Data Pub. Amparo Legal",
            "data_posse": "Data da Posse",
            "numero_matricula": "Matricula",
            "situacao_funcional": "Sit. Funcional",
            "codigo_regime_juridico": "Cod. Reg. Juridico",
            "codigo_regime_previdencia": "Cod. Reg. Previdenciario",
            "codigo_ocupacao_cbo": "Cod. CBO Ocupação",
            "tipo_cargo": "Tipo de Cargo",
            "valor_carga_horaria": "Carga Horaria",
            "numero_dependentes": "Nº Dependentes",
            "data_referencia_agente_publico": "Data Referencia",
            "nome_servidor": "Nome Servidor",
            "tipo_programa_social": "Tipo Prog. Social",
            "codigo_programa_social": "Cod. Programa Social",
            "nm_tipo_cargo": "Nº Tipo Cargo",
        },
        "filtros": [
            {"name": "nome_municipio", "label": "Nome do Município"},
            {"name": "exercicio_orcamento", "label": "Exercício"},
            {"name": "quantidade", "label": "Quantidade"},
        ],
    },
}

LABELS = {
    "codigo_municipio": "Código",
    "nome_municipio": "Município",
    "geoibgeId": "Código IBGE",
    "geonamesId": "GeoNames ID",
}

REGISTROS_POR_PAGINA = 10

def montar_menu():
    menu = {}

    for chave, config in ENDPOINTS.items():
        grupo = config.get("grupo", "Outros")

        if grupo not in menu:
            menu[grupo] = []

        menu[grupo].append({
            "key": chave,
            "titulo": config.get("titulo", chave)
        })

    return menu

def montar_filtros(endpoint_key, form_data):
    filtros_config = ENDPOINTS[endpoint_key]["filtros"]

    filtros_form = {}
    params_api = {}

    for filtro in filtros_config:
        valor = form_data.get(filtro["name"], "").strip()
        if valor:
            filtros_form[filtro["name"]] = valor
            params_api[filtro["name"]] = valor

    # Regra para resolver município por nome
    if endpoint_key in ["unidades_gestoras", "agentes_publicos"]:
        codigo = params_api.get("codigo_municipio")
        nome_municipio = params_api.get("nome_municipio")

        if not codigo and nome_municipio:
            codigo = obter_codigo_municipio_por_nome(nome_municipio)

            if not codigo:
                raise ValueError(f"Município '{nome_municipio}' não encontrado.")

            params_api["codigo_municipio"] = codigo

        # Remove o nome da consulta final da API
        params_api.pop("nome_municipio", None)

    # Regras específicas de agentes_publicos
    if endpoint_key == "agentes_publicos":
        if not params_api.get("exercicio_orcamento"):
            raise ValueError("O campo Exercício é obrigatório.")

        quantidade = form_data.get("quantidade", "100").strip() or "100"
        deslocamento = form_data.get("deslocamento", "1").strip() or "1"

        try:
            quantidade = int(quantidade)
        except ValueError:
            raise ValueError("Quantidade deve ser numérica.")

        try:
            deslocamento = int(deslocamento)
        except ValueError:
            raise ValueError("Deslocamento deve ser numérico.")

        if quantidade < 1:
            quantidade = 1

        if quantidade > 100:
            quantidade = 100

        if deslocamento < 0:
            deslocamento = 0

        params_api["quantidade"] = quantidade
        params_api["deslocamento"] = deslocamento

        filtros_form["quantidade"] = str(quantidade)
        filtros_form["deslocamento"] = str(deslocamento)

    return filtros_form, params_api


def paginar_lista(lista, pagina, por_pagina):
    total = len(lista)
    total_paginas = max(1, math.ceil(total / por_pagina))
    pagina = max(1, min(pagina, total_paginas))

    inicio = (pagina - 1) * por_pagina
    fim = inicio + por_pagina
    return lista[inicio:fim], total, total_paginas, pagina


@app.route("/", methods=["GET", "POST"])
def index():
    endpoint_key = request.args.get("endpoint") or request.form.get("endpoint") or "municipios"

    if endpoint_key not in ENDPOINTS:
        endpoint_key = "municipios"

    pagina = request.args.get("pagina", 1, type=int)

    filtros_enviados = {}
    dados = []
    colunas = []
    erro = None
    total = 0
    total_paginas = 1

    # POST = consulta inicial pelo botão Consultar
    if request.method == "POST":
        try:
            filtros_enviados, params_api = montar_filtros(endpoint_key, request.form)

            resultado = consultar(
                ENDPOINTS[endpoint_key]["path"],
                **params_api
            )

            if resultado.get("erro"):
                erro = resultado["erro"]
            else:
                dados_completos = resultado.get("data", [])

                if dados_completos:
                    colunas = list(dados_completos[0].keys())

                if ENDPOINTS[endpoint_key].get("usa_paginacao_api"):
                    dados = dados_completos
                    total = len(dados_completos)

                    quantidade = int(params_api.get("quantidade", 100))
                    deslocamento = int(params_api.get("deslocamento", 0))

                    pagina = (deslocamento // quantidade) + 1

                    # como a API não informou total geral, usamos uma lógica simples
                    if len(dados_completos) == quantidade:
                        total_paginas = pagina + 1
                    else:
                        total_paginas = pagina
                else:
                    dados, total, total_paginas, pagina = paginar_lista(
                        dados_completos,
                        1,
                        REGISTROS_POR_PAGINA
                    )

        except ValueError as e:
            erro = str(e)

    # GET = paginação ou retorno com filtros na URL
    elif request.args.get("pagina") and request.args.get("endpoint"):
        try:
            filtros_enviados, params_api = montar_filtros(endpoint_key, request.args)

            # só consulta se houver filtro, paginação, ou endpoint definido
            if params_api or request.args.get("pagina") or request.args.get("endpoint"):
                resultado = consultar(
                    ENDPOINTS[endpoint_key]["path"],
                    **params_api
                )

                if resultado.get("erro"):
                    erro = resultado["erro"]
                else:
                    dados_completos = resultado.get("data", [])

                    if dados_completos:
                        colunas = list(dados_completos[0].keys())

                    dados, total, total_paginas, pagina = paginar_lista(
                        dados_completos,
                        pagina,
                        REGISTROS_POR_PAGINA
                    )

        except ValueError as e:
            erro = str(e)

    return render_template(
        "index.html",
        endpoint_key=endpoint_key,
        filtros_config=ENDPOINTS[endpoint_key]["filtros"],
        filtros_enviados=filtros_enviados,
        dados=dados,
        colunas=colunas,
        erro=erro,
        pagina=pagina,
        total=total,
        total_paginas=total_paginas,
        labels=ENDPOINTS[endpoint_key].get("labels", {}),
        menu_lateral=montar_menu(),
        titulo_endpoint=ENDPOINTS[endpoint_key].get("titulo", endpoint_key),
    )


@app.route("/export/csv")
def export_csv():
    endpoint_key = request.args.get("endpoint_key", "municipios")
    if endpoint_key not in ENDPOINTS:
        endpoint_key = "municipios"

    try:
        filtros_form, params_api = montar_filtros(endpoint_key, request.args)
    except ValueError as e:
        return Response(str(e), status=400, mimetype="text/plain")

    resultado = consultar(ENDPOINTS[endpoint_key]["path"], **params_api)
    dados = resultado.get("data", [])

    output = StringIO()

    if dados:
        writer = csv.DictWriter(output, fieldnames=dados[0].keys())
        writer.writeheader()
        writer.writerows(dados)
    else:
        output.write("Sem dados\n")

    csv_content = output.getvalue()
    output.close()

    return Response(
        csv_content,
        mimetype="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename={endpoint_key}.csv"
        },
    )


@app.route("/export/excel")
def export_excel():
    endpoint_key = request.args.get("endpoint_key", "municipios")
    if endpoint_key not in ENDPOINTS:
        endpoint_key = "municipios"

    try:
        filtros_form, params_api = montar_filtros(endpoint_key, request.args)
    except ValueError as e:
        return Response(str(e), status=400, mimetype="text/plain")

    resultado = consultar(ENDPOINTS[endpoint_key]["path"], **params_api)
    dados = resultado.get("data", [])

    df = pd.DataFrame(dados)

    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="consulta")

    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name=f"{endpoint_key}.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

if __name__ == "__main__":
    app.run(debug=True, use_reloader=True)