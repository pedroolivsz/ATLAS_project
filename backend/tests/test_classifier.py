import pytest

from app.ai.classifier import Complexity, classify_task


def test_simples():
    c = classify_task("Que horas são?")
    assert c.complexity is Complexity.SIMPLE and c.signals == ()


def test_limite_de_caracteres():
    assert classify_task("x" * 599).complexity is Complexity.SIMPLE
    assert classify_task("x" * 600).signals == ("tamanho",)


def test_limite_de_linhas():
    assert classify_task("a\nb\nc\nd").complexity is Complexity.SIMPLE
    assert classify_task("a\nb\nc\nd\ne").signals == ("linhas",)


def test_bloco_de_codigo():
    assert classify_task("```py\nprint(1)\n```").signals == ("codigo",)


@pytest.mark.parametrize("text", [
    "Analise este texto", "preciso analisar isso", "Compare A e B", "comparar preços",
    "Explique em detalhe como funciona", "faça passo a passo", "Refatore a função",
    "Depure este erro", "Revise o código abaixo", "Resuma o documento anexo",
    "quais os PRÓS E CONTRAS?", "explique   em   detalhe",
])
def test_palavras_chave(text):
    c = classify_task(text)
    assert c.complexity is Complexity.COMPLEX and c.signals == ("palavra_chave",)


@pytest.mark.parametrize("text", ["Eu comparei os preços", "Já analisei isso", "o que é um processo?"])
def test_palavra_parcial_nao_dispara(text):
    assert classify_task(text).complexity is Complexity.SIMPLE


def test_varios_sinais_em_ordem():
    c = classify_task("compare\n" + "x" * 600 + "\n```\na\nb")
    assert c.signals == ("tamanho", "codigo", "linhas", "palavra_chave")