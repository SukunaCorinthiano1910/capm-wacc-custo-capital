"""Testes da matemática financeira."""

from __future__ import annotations

import pytest
from modulo_matematica_financeira import MatematicaFinanceira


class TestMatematicaFinanceira:
    def setup_method(self):
        self.mf = MatematicaFinanceira()

    def test_juros_compostos_fv(self):
        # PV = 1000, i = 10% (0.10), n = 2 -> FV = 1000 * 1.1^2 = 1210
        fv = self.mf.juros_compostos_fv(1000.0, 0.10, 2)
        assert pytest.approx(fv, 0.01) == 1210.0

    def test_taxa_equivalente(self):
        # Equivalência de taxa anual 10% para mensal: (1+0.10)^(1/12) - 1
        i_ano = 0.10
        i_mes = self.mf.taxa_equivalente(i_ano, 1, 12)
        expected = ((1 + 0.10) ** (1 / 12)) - 1
        assert pytest.approx(i_mes, 0.0001) == expected

    def test_formula_fisher_taxa_real(self):
        # Taxa nominal 11.75%, inflação 4% -> (1 + 0.1175)/(1 + 0.04) - 1 = 7.4519%
        real = self.mf.formula_fisher_taxa_real(0.1175, 0.04)
        expected = (1.1175 / 1.04) - 1
        assert pytest.approx(real, 0.0001) == expected

    def test_valor_presente_liquido(self):
        # Fluxo: -50000, 15000, 18000, 20000, 22000 com taxa de desconto 10%
        fluxos = [-50000, 15000, 18000, 20000, 22000]
        vpl = self.mf.valor_presente_liquido(0.10, fluxos)
        # Manually: -50000 + 15000/1.1 + 18000/1.1^2 + 20000/1.1^3 + 22000/1.1^4
        assert vpl > 0
        assert pytest.approx(vpl, 1.0) == 8565.04

    def test_taxa_interna_retorno(self):
        # Para o fluxo [-50000, 15000, 18000, 20000, 22000], TIR é ~17.19%
        fluxos = [-50000, 15000, 18000, 20000, 22000]
        tir = self.mf.taxa_interna_retorno(fluxos)
        assert pytest.approx(tir, abs=1e-3) == 0.1719

    def test_tabela_price(self):
        pv = 10000.0
        i = 0.01  # 1% ao mês
        n = 12
        df = self.mf.tabela_price(pv, i, n)

        assert len(df) == 12
        assert "Parcela (PMT)" in df.columns
        assert "Juros" in df.columns
        assert "Amortização" in df.columns
        assert "Saldo Devedor" in df.columns

        # Na Tabela Price, as parcelas (PMT) são fixas
        pmt_values = df["Parcela (PMT)"].unique()
        assert len(pmt_values) == 1
        # Saldo devedor final deve ser próximo a 0
        assert df["Saldo Devedor"].iloc[-1] == 0.0

    def test_tabela_sac(self):
        pv = 12000.0
        i = 0.01
        n = 12
        df = self.mf.tabela_sac(pv, i, n)

        assert len(df) == 12
        assert "Parcela (PMT)" in df.columns
        assert "Amortização" in df.columns
        # Na Tabela SAC, a amortização é constante
        amort_values = df["Amortização"].unique()
        assert len(amort_values) == 1
        assert amort_values[0] == 1000.0
        # Saldo devedor final é 0
        assert df["Saldo Devedor"].iloc[-1] == 0.0
