# CAPM e WACC

App em [Streamlit](https://streamlit.io) que calcula o custo de capital de uma empresa e usa o resultado para avaliar um projeto.

## O que ele faz

- **CAPM com risco-país:** Ke = Rf + β × prêmio de mercado + risco-país. O beta é calculado contra o Ibovespa, em 1 a 5 anos.
- **WACC:** Ke × E/V + Kd × (1 − t) × D/V. O Ke calculado no CAPM entra sozinho.
- **Viabilidade:** VPL e TIR do projeto, descontados ao WACC.
- **Memória de cálculo** em cada etapa.

## Como rodar

Precisa de Python 3.9 ou mais novo.

```bash
git clone https://github.com/SukunaCorinthiano1910/capm-wacc-custo-capital.git
cd capm-wacc-custo-capital
python -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

O beta vem do Yahoo Finance, a Selic do Banco Central e o risco-país do IPEADATA. Todos os campos podem ser editados.

## Limitações

- A taxa livre de risco sugerida é a Selic, que já embute parte do risco Brasil. Somar o risco-país a ela pode contar esse risco duas vezes: use um título americano como Rf ou zere o risco-país.
- A série pública do EMBI+ termina em jul/2024; confira o valor antes de usar.
- É uma ferramenta educacional.

## Estrutura

| Arquivo | Conteúdo |
|---|---|
| `app.py` | Ponto de entrada do Streamlit |
| `aba_capm_wacc.py` | Tela |
| `modulo_capm_wacc.py` | Selic, beta, CAPM e WACC |
| `modulo_risco_soberano.py` | Risco-país (EMBI+) |
| `modulo_matematica_financeira.py` | VPL e TIR |
| `formatacao.py` | Números no padrão brasileiro (R$ 1.234,56) |
| `test_*.py` | Testes (sem internet) |
| `pagina.py` | Evita a tradução automática do navegador, que deixa textos desatualizados na tela |

## Contribuindo

Ideias, correções e melhorias são bem-vindas. Bons pontos de partida:

- beta desalavancado e realavancado;
- fonte atual para o risco-país.

Para contribuir:

1. Faça um *fork* e crie um branch para a sua mudança.
2. Rode os testes: `python -m pytest -q`.
3. Abra um *pull request* explicando o que mudou e por quê.

## Licença

[MIT](LICENSE): use, modifique e distribua à vontade, mantendo o aviso de autoria.
