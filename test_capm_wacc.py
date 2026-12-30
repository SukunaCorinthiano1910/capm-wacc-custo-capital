"""Testes de CAPM, WACC e beta (sem internet)."""

from __future__ import annotations

from unittest.mock import patch

import pandas as pd
import pytest

from modulo_capm_wacc import calcular_beta, calcular_capm, calcular_wacc


class TestCalcularCAPM:
    """Testa a fórmula CAPM: Ke = Rf + β*(Rm-Rf) + Risco País."""

    def test_formula_basica(self):
        resultado = calcular_capm(beta=1.0, rf_pct=10.0, premio_mercado_pct=5.0, risco_pais_pontos=200)
        # Ke = 10% + 1.0 * 5% + 2% = 17%
        assert pytest.approx(resultado["Ke (Custo do Capital Próprio) %"], rel=1e-6) == 17.0

    def test_beta_zero(self):
        resultado = calcular_capm(beta=0.0, rf_pct=10.0, premio_mercado_pct=5.0, risco_pais_pontos=0)
        # Ke = Rf quando beta=0 e sem risco país
        assert pytest.approx(resultado["Ke (Custo do Capital Próprio) %"], rel=1e-6) == 10.0

    def test_beta_maior_que_um_aumenta_ke(self):
        r1 = calcular_capm(beta=1.0, rf_pct=10.0, premio_mercado_pct=5.0, risco_pais_pontos=100)
        r2 = calcular_capm(beta=1.5, rf_pct=10.0, premio_mercado_pct=5.0, risco_pais_pontos=100)
        assert r2["Ke (Custo do Capital Próprio) %"] > r1["Ke (Custo do Capital Próprio) %"]

    def test_risco_pais_fallback_ipeadata(self):
        """Sem risco_pais_pontos, usa o valor do IPEADATA (mockado)."""
        with patch("modulo_capm_wacc.embi_brasil_pontos", return_value=300.0):
            resultado = calcular_capm(beta=1.0, rf_pct=10.0, premio_mercado_pct=5.0)
        # Ke = 10% + 1.0 * 5% + 3% = 18%
        assert pytest.approx(resultado["Ke (Custo do Capital Próprio) %"], rel=1e-6) == 18.0

    def test_campos_retornados(self):
        resultado = calcular_capm(beta=1.2, rf_pct=11.0, premio_mercado_pct=5.5, risco_pais_pontos=150)
        campos = [
            "Ke (Custo do Capital Próprio) %",
            "Rf (Taxa Livre de Risco) %",
            "Beta",
            "Prêmio de Mercado %",
            "Risco País (EMBI+) pontos",
            "Risco País %",
        ]
        for c in campos:
            assert c in resultado, f"Campo '{c}' ausente no resultado"


class TestCalcularWACC:
    """Testa WACC = Ke*(E/V) + Kd*(1-t)*(D/V)."""

    def test_formula_exata(self):
        # Ke=15%, Kd=12%, IR=34%, E/V=60% → D/V=40%
        # WACC = 15%*0.6 + 12%*(1-0.34)*0.4 = 9.0% + 3.168% = 12.168%
        r = calcular_wacc(ke_pct=15.0, kd_pct=12.0, aliquota_ir_pct=34.0, peso_equity_pct=60.0)
        assert pytest.approx(r["WACC %"], rel=1e-6) == 12.168

    def test_sem_divida(self):
        """100% equity → WACC = Ke."""
        r = calcular_wacc(ke_pct=14.0, kd_pct=10.0, aliquota_ir_pct=34.0, peso_equity_pct=100.0)
        assert pytest.approx(r["WACC %"], rel=1e-6) == 14.0

    def test_apenas_divida(self):
        """100% dívida → WACC = Kd*(1-t)."""
        r = calcular_wacc(ke_pct=15.0, kd_pct=10.0, aliquota_ir_pct=25.0, peso_equity_pct=0.0)
        assert pytest.approx(r["WACC %"], rel=1e-6) == 10.0 * 0.75

    def test_wacc_menor_que_ke(self):
        """WACC sempre menor que Ke quando há benefício fiscal da dívida."""
        r = calcular_wacc(ke_pct=16.0, kd_pct=11.0, aliquota_ir_pct=34.0, peso_equity_pct=50.0)
        assert r["WACC %"] < 16.0

    def test_campos_retornados(self):
        r = calcular_wacc(ke_pct=15.0, kd_pct=12.0, aliquota_ir_pct=34.0, peso_equity_pct=60.0)
        campos = ["WACC %", "Ke (Capital Próprio) %", "Kd (Dívida Bruta) %",
                  "Kd líquido de IR %", "Peso Equity (E/V) %", "Peso Dívida (D/V) %", "Alíquota IR %"]
        for c in campos:
            assert c in r

    def test_kd_liquido_correto(self):
        r = calcular_wacc(ke_pct=15.0, kd_pct=10.0, aliquota_ir_pct=34.0, peso_equity_pct=60.0)
        assert pytest.approx(r["Kd líquido de IR %"], rel=1e-6) == 10.0 * (1 - 0.34)


class TestCalcularBeta:
    """Testa cálculo de Beta sem chamar YFinance de verdade."""

    def _mock_download(self, ret_acao: list[float], ret_ibov: list[float]):
        """Retorna mock de yf.download com preços sintéticos."""
        n = len(ret_acao) + 1
        precos_acao = [100.0]
        precos_ibov = [10000.0]
        for r in ret_acao:
            precos_acao.append(precos_acao[-1] * (1 + r))
        for r in ret_ibov:
            precos_ibov.append(precos_ibov[-1] * (1 + r))

        df = pd.DataFrame({
            "BBAS3.SA": precos_acao,
            "^BVSP": precos_ibov,
        })
        return df

    def test_beta_perfeito(self):
        """Retornos idênticos → Beta = 1."""
        rets = [0.01, -0.02, 0.015, -0.005, 0.008]
        df = self._mock_download(rets, rets)

        with patch("yfinance.download", return_value={"Close": df}):
            beta = calcular_beta("BBAS3.SA", "1y")

        assert pytest.approx(beta, abs=0.001) == 1.0

    def test_beta_ativo_estavel(self):
        """Ativo sem volatilidade → Beta ≈ 0."""
        rets_ibov = [0.01, -0.02, 0.015, -0.005, 0.008]
        rets_acao = [0.0] * 5
        df = self._mock_download(rets_acao, rets_ibov)

        with patch("yfinance.download", return_value={"Close": df}):
            beta = calcular_beta("BBAS3.SA", "1y")

        assert pytest.approx(beta, abs=0.001) == 0.0

    def test_ticker_invalido_levanta_erro(self):
        df_vazio = pd.DataFrame()
        with patch("yfinance.download", return_value={"Close": df_vazio}):
            with pytest.raises(ValueError, match="Não foi possível"):
                calcular_beta("XXXXX.SA", "1y")
