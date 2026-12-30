"""Custo de capital: Selic (Banco Central), beta (Yahoo Finance), CAPM com risco-país e WACC."""

from __future__ import annotations

import json
import urllib.request
from datetime import date, timedelta
from typing import Optional

import numpy as np
import pandas as pd

INDICES_BCB = {
    "IPCA":    433,
    "IGP-M":   189,
    "INPC":    188,
    "CDI":     12,
    "Poupança": 195,
    "SELIC":   432,
    "TR":      226,
}


def _bcb_serie(codigo: int, data_inicio: date, data_fim: date) -> pd.DataFrame:
    """Baixa série do SGS/BCB entre data_inicio e data_fim."""
    fmt = "%d/%m/%Y"
    url = (
        f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
        f"?formato=json&dataInicial={data_inicio.strftime(fmt)}"
        f"&dataFinal={data_fim.strftime(fmt)}"
    )
    with urllib.request.urlopen(url, timeout=15) as resp:
        dados = json.loads(resp.read().decode("utf-8"))
    df = pd.DataFrame(dados)
    df["data"] = pd.to_datetime(df["data"], format="%d/%m/%Y")
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
    return df.dropna(subset=["valor"]).set_index("data")


def taxa_selic_atual() -> float:
    """Retorna a última taxa SELIC meta (% a.a.) via BCB."""
    hoje = date.today()
    inicio = hoje - timedelta(days=60)
    df = _bcb_serie(INDICES_BCB["SELIC"], inicio, hoje)
    return float(df["valor"].iloc[-1]) if not df.empty else 10.5


def embi_brasil_pontos() -> float:
    """
    Retorna a última leitura do EMBI+ Brasil em pontos-base (via IPEADATA).
    Converte automaticamente para % a.a. (divide por 100).
    """
    url = "http://ipeadata.gov.br/api/odata4/ValoresSerie(SERCODIGO='EMBI_BR')?$top=1&$orderby=VALDATA%20desc"
    try:
        with urllib.request.urlopen(url, timeout=15) as resp:
            dados = json.loads(resp.read().decode("utf-8"))
        valor = float(dados["value"][0]["VALVALOR"])
        return valor  # em pontos-base
    except Exception:
        # fallback: EMBI+ histórico ≈ 200 pontos
        return 200.0


def calcular_beta(ticker_sa: str, periodo: str = "1y") -> float:
    """
    Calcula o Beta de *ticker_sa* contra o IBOVESPA (^BVSP)
    usando retornos diários no período especificado.
    """
    import yfinance as yf

    dados = yf.download([ticker_sa, "^BVSP"], period=periodo, progress=False, auto_adjust=True)["Close"]
    if dados.empty or ticker_sa not in dados.columns or "^BVSP" not in dados.columns:
        raise ValueError(f"Não foi possível baixar dados para {ticker_sa}.")

    ret = dados.pct_change().dropna()
    acao_ret = ret[ticker_sa].values
    ibov_ret = ret["^BVSP"].values

    cov = np.cov(acao_ret, ibov_ret)[0, 1]
    var_ibov = np.var(ibov_ret, ddof=1)
    if var_ibov == 0:
        raise ValueError("Variância do IBOV é zero — período muito curto.")
    return float(cov / var_ibov)


def calcular_capm(
    beta: float,
    rf_pct: float,          # taxa livre de risco % a.a.
    premio_mercado_pct: float = 5.5,  # prêmio de risco histórico IBOV ≈ 5-6%
    risco_pais_pontos: Optional[float] = None,  # EMBI+ em pontos-base
) -> dict:
    """
    Calcula o custo do capital próprio (Ke) pelo CAPM com Risco País.

    Fórmula: Ke = Rf + β × (Rm − Rf) + Risco_País

    Args:
        beta: coeficiente de sensibilidade ao mercado
        rf_pct: taxa livre de risco em % a.a. (ex: Selic)
        premio_mercado_pct: prêmio de risco de mercado em % a.a.
        risco_pais_pontos: EMBI+ em pontos-base (1 ponto = 0,01%)

    Returns:
        dict com Ke, Rf, Beta, prêmio de mercado e risco país
    """
    rf = rf_pct / 100
    pm = premio_mercado_pct / 100

    if risco_pais_pontos is None:
        risco_pais_pontos = embi_brasil_pontos()

    risco_pais = risco_pais_pontos / 10_000  # pontos-base → decimal

    ke = rf + beta * pm + risco_pais
    return {
        "Ke (Custo do Capital Próprio) %": ke * 100,
        "Rf (Taxa Livre de Risco) %": rf_pct,
        "Beta": beta,
        "Prêmio de Mercado %": premio_mercado_pct,
        "Risco País (EMBI+) pontos": risco_pais_pontos,
        "Risco País %": risco_pais * 100,
    }


def calcular_wacc(
    ke_pct: float,      # custo do capital próprio % a.a.
    kd_pct: float,      # custo da dívida bruta % a.a.
    aliquota_ir_pct: float,  # alíquota do IR (%)
    peso_equity_pct: float,  # % de capital próprio na estrutura (E/V)
) -> dict:
    """
    Calcula o WACC (Custo Médio Ponderado de Capital).

    WACC = Ke × (E/V) + Kd × (1 − t) × (D/V)
    """
    ke = ke_pct / 100
    kd = kd_pct / 100
    t = aliquota_ir_pct / 100
    e_v = peso_equity_pct / 100
    d_v = 1 - e_v

    wacc = ke * e_v + kd * (1 - t) * d_v
    return {
        "WACC %": wacc * 100,
        "Ke (Capital Próprio) %": ke_pct,
        "Kd (Dívida Bruta) %": kd_pct,
        "Kd líquido de IR %": kd * (1 - t) * 100,
        "Peso Equity (E/V) %": peso_equity_pct,
        "Peso Dívida (D/V) %": d_v * 100,
        "Alíquota IR %": aliquota_ir_pct,
    }
