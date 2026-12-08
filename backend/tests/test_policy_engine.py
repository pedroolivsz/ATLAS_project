import pytest

from app.ai.policy_engine import Category, classify


@pytest.mark.parametrize("text, reason", [
    ("minha chave é gsk_abcdefghijklmnopqrstuvwx", "chave_api"),
    ("use AIzaSyA1234567890abcdefghijklmnopqrstuv", "chave_api"),
    ("eyJhbGciOiJIUzI1.eyJzdWIiOiIxMjM0.SflKxwRJSMeKKF2QT4", "jwt"),
    ("-----BEGIN RSA PRIVATE KEY-----", "chave_privada"),
    ("Authorization: Bearer abcdefghijklmnopqrstuvwxyz", "bearer"),
    ("minha senha é hunter2", "senha"),
    ("password: hunter2", "senha"),
    ("API_KEY=abc123", "segredo"),
    ("meu cpf é 529.982.247-25", "cpf"),
    ("cpf 52998224725", "cpf"),
    ("cartão 4111 1111 1111 1111", "cartao"),
])
def test_detecta_sensivel(text, reason):
    d = classify(text)
    assert d.category is Category.SENSITIVE and d.reason == reason
    assert not d.allows_external


@pytest.mark.parametrize("text", [
    "Explique a diferença entre processo e thread.",
    "Qual a diferença entre senha e hash?",
    "cpf 123.456.789-00",
    "o número 1234567890123456 não é cartão",
    "o valor é 11111111111",
])
def test_publico(text):
    d = classify(text)
    assert d.category is Category.PUBLIC and d.allows_external


def test_marcacao_do_usuario_forca_confidencial():
    d = classify("assunto qualquer", confidential=True)
    assert d.category is Category.CONFIDENTIAL and d.reason == "marcacao_do_usuario"
    assert not d.allows_external


def test_sensivel_tem_precedencia_sobre_marcacao():
    assert classify("senha: x", confidential=True).category is Category.SENSITIVE