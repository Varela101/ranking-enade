# Ranking Enade 2025 e 2023

Site para consultar a posição no ranking nacional das notas do Enade, por área de curso, e ver quais faculdades têm mais alunos entre as 100 maiores notas de cada curso.

**Acesse:** https://varela101.github.io/ranking-enade/

> **Aviso:** este ranking compara apenas as notas individuais dos estudantes. Ele não mede a qualidade dos cursos nem das faculdades: uma faculdade com muitos participantes tende a ter mais alunos no top 100 só por isso. Para avaliar cursos, o Inep publica indicadores próprios, como o Conceito Enade e o CPC.

## O que o site mostra

- **Minha posição:** escolha o ano (2025 ou 2023), a área do curso e digite a nota geral. O site mostra a posição no Brasil e, se quiser, no estado, além da distribuição das notas.
- **Faculdades com mais alunos no top 100, por curso:** ranking das IES pela quantidade de alunos entre as 100 maiores notas de cada área, com a lista dessas notas.

## Dados e método

- Fonte: Inep, microdados do Enade 2025 (bacharelados e CST) e do Enade 2023; nomes das IES das planilhas de Conceito Enade 2025 e 2023.
- Entram só os estudantes presentes com resultado válido (`TP_PRES = 555`) com nota geral (`NT_GER`) preenchida.
- Posição = 1 + número de estudantes da mesma área e ano com nota maior. Empates dividem a posição. No top 100 entra também quem empatou com a 100ª nota.
- Os microdados são anônimos: a posição é calculada a partir da nota digitada.

## Arquivos

- `index.html` — o site (HTML, CSS e JavaScript, sem dependências além de fontes do Google Fonts).
- `data.json` — dados agregados (histogramas de notas por área e estado, e listas do top 100).
- `build_data.py` — gera o `data.json` a partir dos microdados do Inep (não incluídos aqui por causa do tamanho). Requer `pandas` e `odfpy`.

Para rodar localmente: `python -m http.server` nesta pasta e abra http://localhost:8000.
