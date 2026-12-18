# Ranking Enade 2004 a 2025

Site para consultar a posição no ranking nacional das notas do Enade, por área de curso, e ver quais faculdades têm mais alunos entre as 100 maiores notas de cada curso.

**Acesse:** https://varela101.github.io/ranking-enade/

> **Aviso:** este ranking compara apenas as notas individuais dos estudantes. Ele não mede a qualidade dos cursos nem das faculdades: uma faculdade com muitos participantes tende a ter mais alunos no top 100 só por isso. Para avaliar cursos, o Inep publica indicadores próprios, como o Conceito Enade e o CPC.

## O que o site mostra

- **Minha posição:** escolha o ano (de 2004 a 2025), a área do curso e digite a nota geral. O site mostra a posição no Brasil e, se quiser, no estado, além da distribuição das notas.
- **Faculdades com mais alunos no top 100, por curso:** ranking das IES pela quantidade de alunos entre as 100 maiores notas de cada área, com a lista dessas notas. O ano e o curso escolhidos valem para as duas seções.
- **Compartilhar:** botões para LinkedIn, X e WhatsApp e um link que abre o site já com o ano, o curso e a nota preenchidos.

## Como ver sua nota individual

A nota de cada estudante não está nos microdados (que são anônimos). Ela aparece no boletim de desempenho, no Sistema Enade do Inep:

1. Acesse https://enade.inep.gov.br/enade/#!/index (o Inep recomenda Google Chrome ou Mozilla Firefox).
2. Clique em **Entrar no Sistema Enade** e faça login com sua conta gov.br.
3. Abra o boletim de desempenho (resultado individual) da edição em que você fez a prova.
4. Use a **nota geral** do boletim no site, escolhendo o mesmo ano e a área do seu curso.

## Dados e método

- Fonte: Inep, microdados do Enade de 2004 a 2025 (não houve Enade em 2020; de 2024 o Inep publicou só os microdados de licenciaturas). Nomes das IES das planilhas de Conceito Enade (2025, 2023, 2022, 2021 e 2019).
- Entram só os concluintes presentes com resultado válido (`TP_PRES = 555`) com nota geral (`NT_GER`) preenchida. Ingressantes, que fizeram a prova até 2009, ficam de fora.
- De 2004 a 2008 a prova era amostral: nesses anos a posição é entre os concluintes que fizeram a prova.
- A composição da nota geral muda entre edições, por isso cada ano tem seu próprio ranking.
- Posição = 1 + número de estudantes da mesma área e ano com nota maior. Empates dividem a posição. No top 100 entra também quem empatou com a 100ª nota.
- Os microdados são anônimos: a posição é calculada a partir da nota digitada.

## Arquivos

- `index.html` — o site (HTML, CSS e JavaScript, sem dependências além de fontes do Google Fonts).
- `data/anos.json` — lista das edições; `data/<ano>.json` — dados agregados de cada edição (histogramas de notas por área e estado e listas do top 100), carregados só quando o ano é escolhido.
- `build_data.py` — gera a pasta `data` a partir dos microdados do Inep (não incluídos aqui por causa do tamanho). Requer `pandas` e `odfpy`.

Para rodar localmente: `python -m http.server` nesta pasta e abra http://localhost:8000.

## Autor

Feito por José R Varela (UFABC) — [github.com/Varela101](https://github.com/Varela101).
