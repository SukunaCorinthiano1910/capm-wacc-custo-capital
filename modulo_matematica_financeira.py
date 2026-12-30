"""Matemática financeira: juros compostos, taxa equivalente, Fisher, VPL, TIR, PRICE e SAC."""

from __future__ import annotations

import numpy_financial as npf
import pandas as pd


class MatematicaFinanceira:
    """Classe utilitária para cálculos de Matemática Financeira."""

    @staticmethod
    def juros_compostos_fv(pv: float, i: float, n: float) -> float:
        return pv * ((1 + i) ** n)

    @staticmethod
    def taxa_equivalente(i_conhecida: float, n_quero: float, n_tenho: float) -> float:
        return ((1 + i_conhecida) ** (n_quero / n_tenho)) - 1

    @staticmethod
    def formula_fisher_taxa_real(i_nominal: float, inflacao: float) -> float:
        return ((1 + i_nominal) / (1 + inflacao)) - 1

    @staticmethod
    def valor_presente_liquido(taxa_desconto: float, fluxos_caixa: list) -> float:
        return float(npf.npv(rate=taxa_desconto, values=fluxos_caixa))

    @staticmethod
    def taxa_interna_retorno(fluxos_caixa: list) -> float:
        return float(npf.irr(values=fluxos_caixa))

    @staticmethod
    def tabela_price(pv: float, i: float, n: int) -> pd.DataFrame:
        pmt = npf.pmt(i, n, -pv)
        saldo_devedor = pv
        cronograma = []

        for t in range(1, n + 1):
            juros = saldo_devedor * i
            amortizacao = pmt - juros
            saldo_devedor -= amortizacao
            cronograma.append({
                "Período": t,
                "Parcela (PMT)": round(pmt, 2),
                "Juros": round(juros, 2),
                "Amortização": round(amortizacao, 2),
                "Saldo Devedor": round(max(0, saldo_devedor), 2)
            })
        return pd.DataFrame(cronograma)

    @staticmethod
    def tabela_sac(pv: float, i: float, n: int) -> pd.DataFrame:
        amortizacao_fixa = pv / n
        saldo_devedor = pv
        cronograma = []

        for t in range(1, n + 1):
            juros = saldo_devedor * i
            pmt = amortizacao_fixa + juros
            saldo_devedor -= amortizacao_fixa
            cronograma.append({
                "Período": t,
                "Parcela (PMT)": round(pmt, 2),
                "Juros": round(juros, 2),
                "Amortização": round(amortizacao_fixa, 2),
                "Saldo Devedor": round(max(0, saldo_devedor), 2)
            })
        return pd.DataFrame(cronograma)
