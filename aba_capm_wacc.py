"""Tela de CAPM com risco-país, WACC e análise de viabilidade (VPL e TIR)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from formatacao import brl, pct
from modulo_matematica_financeira import MatematicaFinanceira
from modulo_capm_wacc import calcular_beta, calcular_capm, calcular_wacc, taxa_selic_atual
from modulo_risco_soberano import risco_pais_atual_pct


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def risco_pais_atual_cache() -> tuple:
    return risco_pais_atual_pct()


def mostrar():
    st.subheader("📈 CAPM com Risco País (EMBI+) e WACC")

    sub_capm, sub_wacc = st.tabs(["CAPM — Custo do Capital Próprio (Ke)", "WACC — Custo Médio Ponderado"])

    # ── Sub-aba CAPM ──────────────────────────────────
    with sub_capm:
        st.markdown(
            "### Fórmula  \n"
            r"$$K_e = R_f + \beta \times (R_m - R_f) + \text{Risco País}$$"
        )
        col_c1, col_c2 = st.columns(2)
        with col_c1:
            ticker_capm = st.text_input("Ticker da ação (para calcular β automaticamente):", value="BBAS3", key="capm_ticker")
            periodo_beta = st.selectbox("Período para cálculo do Beta:", ["1y", "2y", "3y", "5y"], key="capm_periodo")
            st.markdown("---")
            st.markdown("**Parâmetros do CAPM**")

            # Selic via BCB (com fallback)
            try:
                selic_default = taxa_selic_atual()
            except Exception:
                selic_default = 10.5

            rf_input = st.number_input("Rf — Taxa Livre de Risco (% a.a.):", value=round(selic_default, 2), step=0.25, key="capm_rf",
                                       help="Preenchido automaticamente com a SELIC atual via BCB")
            pm_input = st.number_input("Prêmio de Risco de Mercado (% a.a.):", value=5.5, step=0.25, key="capm_pm",
                                       help="Prêmio histórico do IBOV ≈ 5–6% a.a.")

        with col_c2:
            risco_pais_pct_atual, fonte_risco_pais = risco_pais_atual_cache()
            risco_pais_input = st.number_input(
                "Risco País (p.b.) — editável:", value=float(round(risco_pais_pct_atual * 100)), step=10.0, key="capm_rp",
                help=f"1 ponto-base = 0,01% a.a. Preenchido com: {fonte_risco_pais}.")

        btn_capm = st.button("▶ Calcular CAPM", key="btn_capm")
        if btn_capm:
            with st.spinner(f"Calculando Beta de {ticker_capm.upper()} vs. IBOV..."):
                try:
                    ticker_sa = ticker_capm.strip().upper()
                    if not ticker_sa.endswith(".SA"):
                        ticker_sa += ".SA"
                    beta = calcular_beta(ticker_sa, periodo_beta)
                    resultado = calcular_capm(
                        beta=beta,
                        rf_pct=rf_input,
                        premio_mercado_pct=pm_input,
                        risco_pais_pontos=risco_pais_input,
                    )
                    # Salva Ke na session_state para usar no WACC
                    st.session_state["capm_ke"] = resultado["Ke (Custo do Capital Próprio) %"]
                    st.session_state["capm_ticker_nome"] = ticker_capm.upper()

                    st.success(f"✅ Beta calculado com dados de {periodo_beta}")
                    col_r1, col_r2, col_r3, col_r4 = st.columns(4)
                    col_r1.metric("β (Beta)", f"{resultado['Beta']:.4f}")
                    col_r2.metric("Rf (SELIC)", f"{resultado['Rf (Taxa Livre de Risco) %']:.2f}%")
                    col_r3.metric("Risco País", f"{resultado['Risco País %']:.2f}% a.a.")
                    col_r4.metric("🎯 Ke (Custo do Capital)", f"{resultado['Ke (Custo do Capital Próprio) %']:.2f}% a.a.",
                                  help="Use esse valor como entrada no WACC →")

                    with st.expander("🔢 Memória de cálculo"):
                        st.markdown(
                            f"**Ke** = {resultado['Rf (Taxa Livre de Risco) %']:.2f}% "
                            f"+ {resultado['Beta']:.4f} × {resultado['Prêmio de Mercado %']:.2f}% "
                            f"+ {resultado['Risco País %']:.2f}%  \n"
                            f"**Ke** = **{resultado['Ke (Custo do Capital Próprio) %']:.2f}% a.a.**"
                        )

                    st.info("💡 O **Ke** foi salvo automaticamente — vá para a aba **WACC** para continuar o cálculo.")

                except Exception as e:
                    st.error(f"Erro ao calcular CAPM: {e}")

    # ── Sub-aba WACC ──────────────────────────────────
    with sub_wacc:
        mf = MatematicaFinanceira()
        st.markdown(
            "### Fórmula  \n"
            r"$$WACC = K_e \times \frac{E}{V} + K_d \times (1 - t) \times \frac{D}{V}$$"
        )

        ke_salvo = st.session_state.get("capm_ke")
        ticker_ke = st.session_state.get("capm_ticker_nome", "")
        if ke_salvo:
            st.success(f"✅ Ke do CAPM ({ticker_ke}): **{ke_salvo:.2f}% a.a.** — importado automaticamente")

        col_w1, col_w2 = st.columns(2)
        with col_w1:
            ke_wacc = st.number_input(
                "Ke — Custo do Capital Próprio (% a.a.):",
                value=round(ke_salvo, 2) if ke_salvo else 15.0,
                step=0.25, key="wacc_ke"
            )
            kd_wacc = st.number_input("Kd — Custo da Dívida Bruta (% a.a.):", value=12.0, step=0.25, key="wacc_kd",
                                      help="Taxa média dos empréstimos/debêntures da empresa")
        with col_w2:
            aliquota_wacc = st.number_input("Alíquota de IR + CSLL (%):", value=34.0, step=1.0, key="wacc_ir",
                                            help="Para empresas do Lucro Real: IR 15% + adicional 10% + CSLL 9% = 34%")
            peso_equity = st.number_input("Peso do Capital Próprio — E/V (%):", value=60.0, step=5.0,
                                          min_value=1.0, max_value=99.0, key="wacc_ev",
                                          help="% do valor da empresa financiada por capital próprio (E/V = 100% − D/V)")

        btn_wacc = st.button("▶ Calcular WACC", key="btn_wacc")
        if btn_wacc:
            try:
                resultado_w = calcular_wacc(
                    ke_pct=ke_wacc,
                    kd_pct=kd_wacc,
                    aliquota_ir_pct=aliquota_wacc,
                    peso_equity_pct=peso_equity,
                )
                # O WACC vira a TMA da análise de viabilidade logo abaixo
                st.session_state["wacc_calculado"] = resultado_w["WACC %"]
                st.session_state["wacc_tma"] = round(resultado_w["WACC %"], 2)
                col_wm1, col_wm2, col_wm3 = st.columns(3)
                col_wm1.metric("💰 WACC", f"{resultado_w['WACC %']:.2f}% a.a.")
                col_wm2.metric("Kd líquido de IR", f"{resultado_w['Kd líquido de IR %']:.2f}% a.a.")
                col_wm3.metric("Peso Dívida (D/V)", f"{resultado_w['Peso Dívida (D/V) %']:.1f}%")

                with st.expander("🔢 Memória de cálculo"):
                    st.markdown(
                        f"**WACC** = {resultado_w['Ke (Capital Próprio) %']:.2f}% × {resultado_w['Peso Equity (E/V) %']:.1f}%"
                        f" + {resultado_w['Kd (Dívida Bruta) %']:.2f}% × (1 − {resultado_w['Alíquota IR %']:.1f}%) × {resultado_w['Peso Dívida (D/V) %']:.1f}%  \n"
                        f"**WACC** = **{resultado_w['WACC %']:.2f}% a.a.**"
                    )

                st.info(
                    "💡 **Interpretação:** O WACC é a taxa mínima de retorno que a empresa deve gerar para "
                    "criar valor aos acionistas. Use-o como taxa de desconto no fluxo de caixa descontado (DCF/FCD)."
                )
            except Exception as e:
                st.error(f"Erro ao calcular WACC: {e}")

        # ── Análise de Viabilidade (VPL & TIR), descontada ao WACC ──
        st.markdown("---")
        st.markdown("### Análise de Viabilidade (VPL & TIR)")
        st.markdown(r"$$VPL = \sum_{t=0}^{n} \frac{FC_t}{(1 + TMA)^t} \qquad "
                    r"TIR:\ \sum_{t=0}^{n} \frac{FC_t}{(1 + TIR)^t} = 0$$")
        wacc_calculado = st.session_state.get("wacc_calculado")
        st.caption("A TMA é o WACC: o projeto cria valor quando o VPL descontado ao WACC é positivo, ou seja, "
                   "quando a TIR supera o custo médio do capital. "
                   + (f"Preenchida com o WACC calculado acima ({pct(wacc_calculado)} a.a.)."
                      if wacc_calculado else "Calcule o WACC acima para preenchê-la automaticamente."))
        st.session_state.setdefault("wacc_tma", 10.0)
        col_vpl1, col_vpl2 = st.columns([1, 1])

        with col_vpl1:
            tma = st.number_input("Taxa Mínima de Atratividade - TMA = WACC (% a.p.):", step=0.5,
                                  key="wacc_tma") / 100.0
            fluxos_str = st.text_input("Fluxos de Caixa separados por vírgula (Investimento inicial em negativo):",
                                       value="-50000, 15000, 18000, 20000, 22000", key="wacc_fluxos")
            fluxos = None
            try:
                fluxos = [float(x.strip()) for x in fluxos_str.split(",")]
                vpl = mf.valor_presente_liquido(tma, fluxos)
                tir = mf.taxa_interna_retorno(fluxos)

                st.write(f"**VPL (Valor Presente Líquido):** {brl(vpl)}")
                if np.isnan(tir):
                    st.write("**TIR (Taxa Interna de Retorno):** indefinida para este fluxo (sem troca de sinal)")
                else:
                    st.write(f"**TIR (Taxa Interna de Retorno):** {pct(tir * 100)} "
                             f"({'acima' if tir > tma else 'abaixo'} da TMA de {pct(tma * 100)})")

                if vpl > 0:
                    st.success("✅ Projeto Viável (VPL > 0): cria valor acima do custo do capital")
                else:
                    st.error("❌ Projeto Inviável (VPL < 0): não remunera o custo do capital")
            except Exception:
                st.warning("Verifique o formato dos números no fluxo de caixa.")

        with col_vpl2:
            if fluxos:
                df_fluxo = pd.DataFrame({"Período": list(range(len(fluxos))), "Fluxo de Caixa": fluxos})
                fig_bar = px.bar(df_fluxo, x="Período", y="Fluxo de Caixa", title="Fluxo de Caixa do Projeto",
                                 color="Fluxo de Caixa", color_continuous_scale="RdYlGn")
                st.plotly_chart(fig_bar, use_container_width=True, key="wacc_fluxo_caixa")
