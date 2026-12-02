"""Preenche o modelo oficial do relatório (documentos/modelo) com o conteúdo do projeto.

O arquivo .docx do modelo é usado como base: estilos, cabeçalhos, rodapés, seções,
títulos, legendas e tabelas são preservados; apenas os textos de instrução e as
linhas das tabelas são substituídos pelo conteúdo do projeto, e os prints dos
gráficos são inseridos na seção 4.2. Também gera uma cópia em Markdown.

Uso (a partir da raiz do projeto):
    .venv/bin/python scripts/build_report.py
"""
import re
import struct
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
EXPORTS = ROOT / "exports"
DOCS = ROOT / "documentos"
TEMPLATE = DOCS / "modelo" / "Template_relatorio_TALP_(DataVis).docx"
OUT_DOCX = DOCS / "relatorio_visualizacao_dados.docx"
OUT_MD = DOCS / "relatorio_visualizacao_dados.md"

# ---------------------------------------------------------------------------
# Conteúdo do relatório
# ---------------------------------------------------------------------------
TITLE = "IA no Ensino Superior — Percepções Estudantis e Integridade Acadêmica"
AUTHOR = "Adson Silva"

DOMAIN = [
    "O domínio deste trabalho é o uso de tecnologias de escrita assistida e de inteligência artificial generativa "
    "(como Grammarly, ChatGPT e QuillBot) por estudantes do ensino superior. A popularização dessas ferramentas "
    "criou um problema para docentes e gestores universitários: entender quais ferramentas os estudantes conhecem, "
    "para quais finalidades as utilizam ou consideram utilizar, onde eles próprios traçam o limite entre o auxílio "
    "legítimo (apoio gramatical) e a violação da integridade acadêmica (redação integral de um trabalho) e que tipo "
    "de política institucional preferem. O painel interativo desenvolvido (Python, Dash e Plotly) organiza 13 "
    "visualizações em quatro seções — Perfil dos respondentes, Conhecimento e finalidades, Integridade acadêmica e "
    "Políticas institucionais — para apoiar a exploração descritiva dessas percepções sem distorcer escalas "
    "ordinais, denominadores ou respostas de múltipla escolha.",
    "A base de dados utilizada é o levantamento realizado na University of Liverpool (Reino Unido) entre março e "
    "abril de 2023, com 2.555 estudantes respondentes (uma resposta por linha), disponibilizado por Parsons e "
    "Johnston (2023) no catálogo de dados da universidade sob licença CC BY 4.0 "
    "(DOI: 10.17638/datacat.liverpool.ac.uk/2297) e analisado por Johnston et al. (2024) no International Journal "
    "for Educational Integrity (DOI: 10.1007/s40979-024-00149-4). No pré-processamento foram mantidas apenas as "
    "respostas fechadas do questionário; o campo de consentimento e as sete colunas de texto livre foram excluídos, "
    "sem imputação, ponderação ou deduplicação.",
]

DATASET_TYPE = (
    "Tipo de dataset: Tabela (table) — cada item (linha) é um estudante respondente (2.555 itens) e cada atributo "
    "(coluna) é uma resposta fechada do questionário ou um valor derivado dela."
)

DATA_ROWS = [
    ["faculty", "Faculdade à qual o estudante pertence", "Categórico",
     "Humanidades e Ciências Sociais, Saúde e Ciências da Vida, Ciências e Engenharia, Não identificado"],
    ["study_level", "Nível de estudo do estudante", "Categórico",
     "Graduação, Pós-graduação (disciplinas), Pós-graduação (pesquisa), Preparatório (Foundation), Não identificado"],
    ["confidence", "Confiança autodeclarada na própria escrita acadêmica", "Ordenado ordinal",
     "{1, 2, 3, 4, 5} (1 = nada confiante; 5 = muito confiante)"],
    ["awareness", "Ferramentas que o estudante conhecia (multirresposta)", "Categórico (conjunto de valores)",
     "Grammarly, ChatGPT, QuillBot, DALI-E, ChatSonic, Jasper Chat, Outro, Nenhuma das opções"],
    ["purposes", "Finalidades para as quais utilizou ou considerou utilizar as ferramentas (multirresposta)",
     "Categórico (conjunto de valores)",
     "Acadêmica, Pessoal, Profissional, Não utilizou nem considerou, Prefere não informar, Outro"],
    ["grammar_attitude", "Posição sobre outro estudante usar a tecnologia para apoio gramatical em um trabalho",
     "Ordenado ordinal (5 níveis) + categoria à parte “Outro”",
     "Favorável, Parcialmente favorável, Neutro, Parcialmente contrário, Contrário, Outro"],
    ["essay_attitude", "Posição sobre outro estudante usar a tecnologia para redigir integralmente um trabalho",
     "Ordenado ordinal (5 níveis) + categoria à parte “Outro”",
     "Favorável, Parcialmente favorável, Neutro, Parcialmente contrário, Contrário, Outro"],
    ["policy", "Política institucional preferida para o uso dessas tecnologias", "Categórico",
     "Política única da universidade, Políticas por faculdade, Decisão de cada professor, Liberdade de uso, "
     "Banimento completo, Outro"],
    ["tool_count", "Número de ferramentas conhecidas (atributo derivado a partir de awareness, excluindo "
     "“Nenhuma das opções”)", "Ordenado ordinal", "0, 1, 2, 3, 4+"],
    ["count / percent", "Contagem e percentual de respondentes por categoria (atributos derivados por agregação, "
     "com denominador explícito)", "Ordenado quantitativo", "[0, 2.555] / [0%, 100%]"],
]

TASK_INTRO = (
    "As tarefas foram abstraídas segundo a taxonomia de ações e alvos de Munzner (2014, cap. 3 — Why: Task "
    "Abstraction), que combina ações de análise (discover, present), de busca (lookup, locate, browse, explore) e "
    "de consulta (identify, compare, summarize) aplicadas a alvos como distribuições, extremos, relações "
    "parte-todo, correlações e dependências."
)

TASK_ROWS = [
    ["T1. Conhecer a composição da amostra por faculdade e por nível de estudo, separadamente e em conjunto.",
     "Summarize distribuição; identify relação parte-todo; compare distribuições de nível de estudo entre "
     "faculdades (faculty, study_level)."],
    ["T2. Analisar como se distribui a confiança dos estudantes na própria escrita acadêmica.",
     "Summarize distribuição de atributo ordinal; identify moda e extremos (confidence)."],
    ["T3. Identificar as ferramentas mais conhecidas e o tamanho do repertório de cada estudante.",
     "Identify extremos (ranking); summarize distribuição (awareness, tool_count)."],
    ["T4. Comparar as finalidades de uso ou de consideração de uso, incluindo não uso e recusa em responder.",
     "Compare valores entre categorias não exclusivas (purposes)."],
    ["T5. Investigar se conhecer uma ferramenta se converte em uso acadêmico e se a confiança na escrita está "
     "associada à finalidade acadêmica.",
     "Explore / compare correlação entre atributos (awareness × purposes; confidence × purposes)."],
    ["T6. Comparar a aceitação do apoio gramatical com a da redação integral, no agregado e na combinação de "
     "respostas de cada estudante.",
     "Compare distribuições ordinais divergentes; discover dependência na distribuição conjunta "
     "(grammar_attitude × essay_attitude)."],
    ["T7. Identificar a política institucional preferida e comparar a aceitação de cada uso entre os grupos de "
     "política.",
     "Identify extremos (ranking); compare valores entre grupos (policy × grammar_attitude, essay_attitude)."],
]

VIS_INTRO = (
    "As codificações foram escolhidas segundo os critérios de expressividade e eficácia de Munzner (2014): "
    "atributos quantitativos são codificados preferencialmente por posição em escala comum e por comprimento, os "
    "canais de maior precisão perceptiva; atributos categóricos, por regiões espaciais separadas e matiz; atributos "
    "ordinais mantêm sua ordem natural no eixo. Todos os gráficos exibem o valor exato em rótulos ou no tooltip, "
    "e o painel permite alternar entre percentuais e contagens e filtrar os dados por faculdade."
)

VIS_ROWS = [
    ["1", "T1", "Gráfico de barras horizontais",
     "faculty (categórico) e count/percent (quantitativo). Comprimento de barras alinhadas em base comum, o canal "
     "mais preciso para comparar quantidades entre categorias; barras ordenadas por frequência e orientação "
     "horizontal para acomodar os nomes longos das faculdades sem inclinar o texto."],
    ["2", "T1", "Gráfico de rosca (donut)",
     "study_level (categórico) e count/percent (quantitativo). Categorias de escolha única que somam 100%, em pequeno "
     "número e com forte predominância de uma delas: a rosca comunica a relação parte-todo, e os rótulos com o "
     "percentual compensam a menor precisão do ângulo."],
    ["3", "T1", "Gráfico de colunas verticais agrupadas",
     "faculty (eixo x), study_level (matiz) e count/percent dentro de cada faculdade (altura). Posição em escala "
     "comum permite comparar os níveis de estudo dentro e entre faculdades; cada coluna mostra n e % no topo, "
     "inclusive para categorias pequenas."],
    ["4", "T2", "Gráfico de colunas verticais ordenadas (1 a 5)",
     "confidence (ordinal) e count/percent (quantitativo). As colunas seguem a ordem natural da escala no eixo x e "
     "a altura codifica a frequência; evita-se calcular média de uma escala ordinal ou desenhar curvas contínuas "
     "entre valores discretos."],
    ["5", "T3", "Gráfico de barras horizontais",
     "awareness (categórico multirresposta) e count/percent (quantitativo). Como um estudante pode marcar várias "
     "ferramentas, a soma passa de 100% e gráficos parte-todo seriam incorretos; barras independentes em base comum "
     "permitem o ranking."],
    ["6", "T4", "Gráfico de barras horizontais",
     "purposes (categórico multirresposta) e count/percent (quantitativo). Mesma justificativa do ID 5; as "
     "categorias “Não utilizou nem considerou” e “Prefere não informar” são mantidas para não confundir recusa com "
     "ausência de uso."],
    ["7", "T5", "Gráfico de dispersão com bolhas",
     "% que conhece a ferramenta (eixo x), % com finalidade acadêmica entre os que a conhecem (eixo y), número de "
     "usuários acadêmicos (área da bolha) e ferramenta (rótulo). As duas posições planares cruzam alcance e "
     "conversão acadêmica; a área é canal secundário para o volume absoluto."],
    ["8", "T3", "Polígono de frequência (linha com marcadores e área)",
     "tool_count (ordinal) e count/percent (quantitativo). Pontos em posição comum ligados por linha e área até a "
     "base zero evidenciam a forma da distribuição do número de ferramentas conhecidas."],
    ["9", "T5", "Mapa de calor 2 × 5",
     "confidence (eixo x), seleção da finalidade acadêmica — selecionou/não selecionou (eixo y) — e percentual "
     "dentro de cada nível de confiança (luminância + texto na célula). A normalização por coluna torna comparáveis "
     "níveis com tamanhos muito diferentes (43 a 1.059 estudantes)."],
    ["10", "T6", "Barras empilhadas 100% com paleta divergente",
     "grammar_attitude e essay_attitude (ordinais) e percent. Os dois cenários na mesma régua de 0 a 100%; azuis "
     "para posições favoráveis, cinza para neutro, vermelhos para contrárias e cinza claro hachurado para “Outro”, "
     "que não pertence à escala ordinal."],
    ["11", "T6", "Mapa de calor 6 × 6",
     "grammar_attitude (eixo y), essay_attitude (eixo x) e count/percent sobre o total (luminância + texto). "
     "Mostra a distribuição conjunta das duas respostas de cada estudante, que as barras do ID 10 (marginais) não "
     "revelam."],
    ["12", "T7", "Gráfico de barras horizontais",
     "policy (categórico) e count/percent (quantitativo). Barras em base comum ordenadas por frequência; orientação "
     "horizontal para os nomes das políticas."],
    ["13", "T7", "Gráfico de barras horizontais agrupadas",
     "policy (eixo y), % favorável ao apoio gramatical (barra azul) e % favorável à redação integral (barra "
     "vermelha) dentro de cada política. Duas medidas por categoria comparadas lado a lado em base comum, com o "
     "valor impresso na ponta de cada barra."],
]

FIG_INTRO = (
    "A seguir são apresentados os gráficos listados na Tabela 3, na ordem dos IDs, com os insights extraídos de "
    "cada um."
)

FIGURES = [
    ("Faculdade (ID 1)", "profile_faculty.png", [
        "A amostra tem maior participação de Humanidades e Ciências Sociais (1.033; 40,4%), seguida por Saúde e "
        "Ciências da Vida (759; 29,7%) e Ciências e Engenharia (680; 26,6%); 83 respondentes (3,2%) não "
        "identificaram a faculdade. As três áreas estão bem representadas, mas o peso maior de Humanidades deve ser "
        "considerado ao ler os resultados agregados.",
    ]),
    ("Nível de estudo (ID 2)", "profile_level.png", [
        "A amostra é predominantemente de graduação (1.782; 69,7%), seguida por pós-graduação por disciplinas "
        "(579; 22,7%) e por pesquisa (167; 6,5%). Preparatório (17; 0,7%) e não identificado (10; 0,4%) são "
        "residuais. Os resultados refletem, portanto, sobretudo a visão de estudantes de graduação.",
    ]),
    ("Composição demográfica: faculdade × nível de estudo (ID 3)", "profile_cross.png", [
        "A graduação predomina em todas as faculdades: 72,2% em Humanidades (746) e em Saúde (548) e 65,6% em "
        "Ciências e Engenharia (446). A pós-graduação por disciplinas tem maior peso relativo em Ciências e "
        "Engenharia (182; 26,8%) do que em Humanidades (216; 20,9%) e Saúde (149; 19,6%). A pós-graduação por "
        "pesquisa fica entre 6% e 7% nas três faculdades (62, 53 e 47 estudantes). Entre os que não identificaram a "
        "faculdade (83), a proporção de pós-graduação por disciplinas é maior (32; 38,6%).",
    ]),
    ("Confiança na escrita acadêmica · 1–5 (ID 4)", "v2.png", [
        "A confiança concentra-se nos níveis intermediário e alto: o nível 4 é a moda (1.059; 41,4%), seguido do "
        "nível 3 (952; 37,3%), que juntos somam 78,7% da amostra. Os extremos são minoritários: nível 1 com 43 "
        "estudantes (1,7%), nível 2 com 228 (8,9%) e nível 5 com 273 (10,7%).",
    ]),
    ("Ferramentas conhecidas (ID 5)", "v1.png", [
        "Em março–abril de 2023, o Grammarly era a ferramenta mais conhecida (2.260; 88,5%), à frente do ChatGPT "
        "(1.761; 68,9%). Em seguida aparecem QuillBot (693; 27,1%) e DALI-E (301; 11,8%); ChatSonic (2,5%), Jasper "
        "Chat (2,0%) e Outro (1,0%) são residuais. Apenas 178 estudantes (7,0%) não conheciam nenhuma das opções.",
    ]),
    ("Finalidades de utilização ou consideração do uso (ID 6)", "v3.png", [
        "A finalidade acadêmica lidera (1.302; 51,0%), mas uma parcela expressiva não utilizou nem considerou "
        "utilizar as ferramentas (898; 35,1%). O uso pessoal foi marcado por 763 estudantes (29,9%) e o profissional "
        "por 444 (17,4%); Outro (1,7%) e Prefere não informar (1,5%) têm baixa incidência.",
    ]),
    ("Conhecimento da ferramenta × conversão para finalidade acadêmica (ID 7)", "v9.png", [
        "Grammarly e ChatGPT dominam em alcance e em número absoluto de estudantes com finalidade acadêmica (1.251 e "
        "920, as maiores bolhas), mas convertem cerca de metade de quem as conhece (55,4% e 52,2%). Entre as "
        "ferramentas conhecidas por mais de 10% da amostra, o QuillBot tem a maior conversão (452 de 693; 65,2%) e "
        "o DALI-E a menor (147 de 301; 48,8%). Jasper Chat (63,5%) e Outro (72,0%) têm taxas altas, porém com "
        "grupos muito pequenos (52 e 25 estudantes).",
    ]),
    ("Repertório: número de ferramentas conhecidas por estudante (ID 8)", "v10.png", [
        "A distribuição é unimodal, com pico em 2 ferramentas (1.017; 39,8%). Conhecem 1 ferramenta 586 estudantes "
        "(22,9%) e 3 ferramentas 622 (24,3%); nos extremos, 174 (6,8%) não conheciam nenhuma e 156 (6,1%) "
        "conheciam 4 ou mais. O conhecimento estava, portanto, concentrado em poucas ferramentas.",
    ]),
    ("Confiança na escrita × seleção da finalidade acadêmica (ID 9)", "v5.png", [
        "A seleção da finalidade acadêmica é maior nos níveis 2 (131 de 228; 57,5%) e 3 (513 de 952; 53,9%) e "
        "diminui à medida que a confiança aumenta: 48,7% no nível 4 e 45,8% no nível 5. O nível 1 tem a menor "
        "proporção (17 de 43; 39,5%), mas é um grupo pequeno. Trata-se de associação descritiva, sem implicar "
        "causalidade.",
    ]),
    ("Aceitação: apoio gramatical × redação integral (ID 10)", "v4.png", [
        "Há uma inversão clara conforme o tipo de uso. No apoio gramatical, 53,5% são favoráveis ou parcialmente "
        "favoráveis (1.366), 26,2% neutros e 19,0% contrários ou parcialmente contrários. Na redação integral, 70,5% "
        "são contrários ou parcialmente contrários (1.800), sendo 48,5% totalmente contrários, e apenas 13,8% (352) "
        "são favoráveis. Os estudantes distinguem nitidamente revisão de texto de terceirização da autoria.",
    ]),
    ("Matriz de transição ética: apoio gramatical × redação integral (ID 11)", "v7.png", [
        "A combinação mais frequente é “parcialmente favorável ao apoio gramatical e contrário à redação integral” "
        "(329; 12,9%), seguida de “neutro × contrário” (294; 11,5%), “parcialmente contrário × contrário” (224; "
        "8,8%) e “favorável × contrário” (197; 7,7%). No total, 866 estudantes (33,9%) são favoráveis ao apoio "
        "gramatical e contrários à redação integral, enquanto apenas 132 (5,2%) são favoráveis aos dois usos. A "
        "rejeição à redação integral não decorre de rejeição à tecnologia em geral.",
    ]),
    ("Preferências de políticas institucionais (ID 12)", "v6.png", [
        "Os estudantes preferem regras claras a extremos: política única da universidade (1.049; 41,1%), políticas "
        "por faculdade (665; 26,0%) e decisão de cada professor (433; 16,9%) somam 84,0%. Liberdade de uso (246; "
        "9,6%) e banimento completo (116; 4,5%) são minoritários; Outro reúne 1,8%.",
    ]),
    ("Preferência de política × aceitação de uso (ID 13)", "v8.png", [
        "Em todos os grupos, a aceitação do apoio gramatical supera a da redação integral. Quem defende banimento "
        "completo (116) praticamente não aceita nenhum dos usos (8,6% e 0,9%). Nos três grupos de regulação "
        "(política única, por faculdade e por professor), o apoio gramatical varia de 49,9% a 61,4%, enquanto a "
        "redação integral fica entre 8,0% e 17,8%. Já no grupo que defende liberdade de uso (246), a aceitação da "
        "redação integral sobe para 47,2% (e a do apoio gramatical para 75,2%), mostrando coerência entre a política "
        "preferida e a tolerância ao uso.",
    ]),
]

# ---------------------------------------------------------------------------
# Manipulação do XML do modelo
# ---------------------------------------------------------------------------
RPR_RE = re.compile(r"<w:rPr>.*?</w:rPr>|<w:rPr/>", re.S)


def top_level_elements(body: str):
    """Divide o conteúdo de <w:body> em elementos de primeiro nível (p, tbl, sectPr)."""
    items, i = [], 0
    while i < len(body):
        if body.startswith("<w:p>", i) or body.startswith("<w:p ", i):
            end = body.index("</w:p>", i) + len("</w:p>")
        elif body.startswith("<w:tbl>", i):
            end = body.index("</w:tbl>", i) + len("</w:tbl>")
        elif body.startswith("<w:sectPr", i):
            end = body.index("</w:sectPr>", i) + len("</w:sectPr>")
        else:
            raise ValueError(f"Elemento inesperado em {i}: {body[i:i + 60]}")
        items.append(body[i:end])
        i = end
    return items


def paragraph_parts(p: str):
    """Retorna (tag de abertura, pPr, rPr do primeiro run com texto ou da marca de parágrafo)."""
    open_tag = re.match(r"<w:p[^>]*>", p).group(0)
    ppr_m = re.search(r"<w:pPr>.*?</w:pPr>", p, re.S)
    ppr = ppr_m.group(0) if ppr_m else ""
    rest = p[ppr_m.end():] if ppr_m else p
    rpr = None
    for run in re.findall(r"<w:r>.*?</w:r>|<w:r .*?</w:r>", rest, re.S):
        if "<w:t" in run:
            m = RPR_RE.search(run)
            rpr = m.group(0) if m else "<w:rPr/>"
            break
    if rpr is None:
        inner = re.search(r"<w:rPr>(?:(?!<w:sectPr).)*?</w:rPr>", ppr, re.S)
        rpr = inner.group(0) if inner else "<w:rPr/>"
    return open_tag, ppr, rpr


def with_format(rpr: str, bold=None, italic=None) -> str:
    if bold is None and italic is None:
        return rpr
    inner = "" if rpr == "<w:rPr/>" else rpr[len("<w:rPr>"):-len("</w:rPr>")]
    fonts = re.search(r"<w:rFonts[^>]*/>", inner)
    fonts_xml = fonts.group(0) if fonts else ""
    inner = inner.replace(fonts_xml, "", 1) if fonts else inner
    current_b = re.search(r'<w:b w:val="1"/>|<w:b/>', inner) is not None
    current_i = re.search(r'<w:i w:val="1"/>|<w:i/>', inner) is not None
    inner = re.sub(r"<w:(b|bCs|i|iCs)( w:val=\"[01]\")?/>", "", inner)
    b = current_b if bold is None else bold
    it = current_i if italic is None else italic
    props = ""
    props += '<w:b w:val="1"/><w:bCs w:val="1"/>' if b else '<w:b w:val="0"/><w:bCs w:val="0"/>'
    props += '<w:i w:val="1"/><w:iCs w:val="1"/>' if it else '<w:i w:val="0"/><w:iCs w:val="0"/>'
    return f"<w:rPr>{fonts_xml}{props}{inner}</w:rPr>"


def runs(text: str, rpr: str, leading_tab=False) -> str:
    out = []
    if leading_tab:
        out.append(f"<w:r>{rpr}<w:tab/></w:r>")
    for tok in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
        if not tok:
            continue
        if tok.startswith("**"):
            out.append(f'<w:r>{with_format(rpr, bold=True)}<w:t xml:space="preserve">{escape(tok[2:-2])}</w:t></w:r>')
        elif tok.startswith("*"):
            out.append(f'<w:r>{with_format(rpr, italic=True)}<w:t xml:space="preserve">{escape(tok[1:-1])}</w:t></w:r>')
        else:
            out.append(f'<w:r>{rpr}<w:t xml:space="preserve">{escape(tok)}</w:t></w:r>')
    return "".join(out)


def rewrite(p: str, text: str, leading_tab=False) -> str:
    open_tag, ppr, rpr = paragraph_parts(p)
    return f"{open_tag}{ppr}{runs(text, rpr, leading_tab)}</w:p>"


def fill_table(tbl: str, rows: list[list[str]], template_row_index: int, first_col_bold=None) -> str:
    trs = re.findall(r"<w:tr>.*?</w:tr>|<w:tr .*?</w:tr>", tbl, re.S)
    head_end = tbl.index(trs[0])
    tail_start = tbl.rindex(trs[-1]) + len(trs[-1])
    header, model = trs[0], trs[template_row_index]
    cells = re.findall(r"<w:tc>.*?</w:tc>", model, re.S)
    tr_open = model[: model.index(cells[0])]
    new_rows = []
    for row in rows:
        tcs = []
        for c, value in enumerate(row):
            cell = cells[c]
            tcpr = re.match(r"<w:tc>(<w:tcPr>.*?</w:tcPr>)?", cell, re.S).group(0)
            p = re.search(r"<w:p[ >].*?</w:p>", cell, re.S).group(0)
            open_tag, ppr, rpr = paragraph_parts(p)
            if c == 0 and first_col_bold is not None:
                rpr = with_format(rpr, bold=first_col_bold)
            tcs.append(f"{tcpr}{open_tag}{ppr}{runs(value, rpr)}</w:p></w:tc>")
        new_rows.append(tr_open + "".join(tcs) + "</w:tr>")
    return tbl[:head_end] + header + "".join(new_rows) + tbl[tail_start:]


def png_size(path: Path):
    with open(path, "rb") as fh:
        head = fh.read(24)
    return struct.unpack(">II", head[16:24])


def image_paragraph(ppr_center: str, rel_id: str, pic_id: int, name: str, path: Path) -> str:
    w_px, h_px = png_size(path)
    cx = 5400000  # largura útil da página do modelo (~15 cm)
    cy = int(cx * h_px / w_px)
    descr = escape(name)
    return (
        f"<w:p>{ppr_center}<w:r><w:drawing>"
        f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
        f'<wp:effectExtent l="0" t="0" r="0" b="0"/>'
        f'<wp:docPr id="{pic_id}" name="Figura {pic_id}" descr="{descr}"/>'
        f'<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
        f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        f'<pic:pic><pic:nvPicPr><pic:cNvPr id="{pic_id}" name="{path.name}" descr="{descr}"/><pic:cNvPicPr/></pic:nvPicPr>'
        f'<pic:blipFill><a:blip r:embed="{rel_id}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
        f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
        f"</a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>"
    )


def build_docx():
    with zipfile.ZipFile(TEMPLATE) as zin:
        files = {n: zin.read(n) for n in zin.namelist()}
    doc = files["word/document.xml"].decode("utf-8")
    b0 = doc.index("<w:body>") + len("<w:body>")
    b1 = doc.index("</w:body>")
    el = top_level_elements(doc[b0:b1])

    def text_of(x):
        return "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", x))

    # Localiza os elementos do modelo pelo texto (robusto a pequenas variações).
    def find(prefix, start=0):
        for k in range(start, len(el)):
            if text_of(el[k]).startswith(prefix):
                return k
        raise KeyError(prefix)

    i_title = find("Título")
    i_author = find("Autor/equipe")
    i_dom = find("Aqui deve conter uma breve descrição")
    i_dom2 = find("(equivalente aos resultados")
    i_data_instr = find("Aqui deve conter os resultados da etapa Data")
    i_dtype = find("Tipo de dataset")
    i_tbl1 = find("Nome do atributo")
    i_task_instr = find("Aqui deve conter os resultados da etapa Operation")
    i_tbl2 = find("Tarefa de domínio")
    i_vis_instr = find("Aqui serão apresentados")
    i_cap3 = find("Tabela 3.")
    i_tbl3 = find("ID")
    i_fig_instr = find("Para cada gráfico listado")
    i_cap1 = find("Table 1.")

    el[i_title] = rewrite(el[i_title], TITLE)
    el[i_author] = rewrite(el[i_author], AUTHOR)
    el[i_dom] = rewrite(el[i_dom], DOMAIN[0])
    el[i_dom2] = rewrite(el[i_dom2], DOMAIN[1])
    el[i_data_instr] = None  # instrução removida; o tipo de dataset vem a seguir
    el[i_dtype] = rewrite(el[i_dtype], DATASET_TYPE, leading_tab=True)
    el[i_tbl1] = fill_table(el[i_tbl1], DATA_ROWS, template_row_index=1)
    el[i_task_instr] = rewrite(el[i_task_instr], TASK_INTRO)
    el[i_tbl2] = fill_table(el[i_tbl2], TASK_ROWS, template_row_index=1)
    el[i_vis_instr] = rewrite(el[i_vis_instr], VIS_INTRO)
    el[i_tbl3] = fill_table(el[i_tbl3], VIS_ROWS, template_row_index=1)

    # 4.2 — figuras: legenda (formato das legendas do modelo), print e insights (formato do texto do modelo).
    body_model = el[i_fig_instr]
    caption_model = el[i_cap3]
    open_b, ppr_b, rpr_b = paragraph_parts(body_model)
    ppr_center = ppr_b.replace("<w:rPr", '<w:jc w:val="center"/><w:rPr', 1)
    open_c, ppr_c, rpr_c = paragraph_parts(caption_model)
    ppr_c = ppr_c.replace("<w:pPr>", '<w:pPr><w:keepNext w:val="1"/>', 1) if "<w:keepNext" not in ppr_c else ppr_c.replace('<w:keepNext w:val="0"/>', '<w:keepNext w:val="1"/>')

    rels = files["word/_rels/document.xml.rels"].decode("utf-8")
    fig_xml = [rewrite(body_model, FIG_INTRO)]
    for n, (name, img, insights) in enumerate(FIGURES, start=1):
        rel_id = f"rIdFig{n}"
        rels = rels.replace(
            "</Relationships>",
            f'<Relationship Id="{rel_id}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
            f'Target="media/fig_{img}"/></Relationships>',
        )
        files[f"word/media/fig_{img}"] = (EXPORTS / img).read_bytes()
        fig_xml.append(f"{open_c}{ppr_c}{runs(f'Figura {n}. {name}', rpr_c)}</w:p>")
        fig_xml.append(image_paragraph(ppr_center, rel_id, 1000 + n, name, EXPORTS / img))
        for paragraph in insights:
            fig_xml.append(f"{open_b}{ppr_b}{runs(paragraph, rpr_b)}</w:p>")
    el[i_fig_instr] = "".join(fig_xml)

    new_body = "".join(x for x in el if x)
    files["word/document.xml"] = (doc[:b0] + new_body + doc[b1:]).encode("utf-8")
    files["word/_rels/document.xml.rels"] = rels.encode("utf-8")

    DOCS.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT_DOCX, "w", zipfile.ZIP_DEFLATED) as zout:
        for name, data in files.items():
            zout.writestr(name, data)
    print(f"DOCX gerado a partir do modelo: {OUT_DOCX}")


def build_md():
    md = [f"# Título\n{TITLE}\n", f"# Autor/equipe\n{AUTHOR}\n", "# 1. Caracterização do domínio"]
    md += [p + "\n" for p in DOMAIN]
    md += ["# 2. Abstração de Dados", DATASET_TYPE + "\n", "**Table 1. Abstração de Dados**\n",
           "| Nome do atributo | Descrição do atributo | Tipo Abstrato | Domínio |", "|---|---|---|---|"]
    md += ["| " + " | ".join(r) + " |" for r in DATA_ROWS]
    md += ["", "# 3. Abstração de Tarefas", TASK_INTRO + "\n", "**Table 2. Abstração de Tarefas**\n",
           "| Tarefa de domínio | Tarefa abstrata |", "|---|---|"]
    md += ["| " + " | ".join(r) + " |" for r in TASK_ROWS]
    md += ["", "# 4. Codificação Visual", "## 4.1. Mapeamento tarefas x codificação", VIS_INTRO + "\n",
           "**Tabela 3. Lista de codificações visuais**\n",
           "| ID | Tarefa(s) associada (id) | Codificação visual | Atributos utilizados e Justificativa |",
           "|---|---|---|---|"]
    md += ["| " + " | ".join(r) + " |" for r in VIS_ROWS]
    md += ["", "## 4.2. Gráficos produzidos", FIG_INTRO + "\n"]
    for n, (name, img, insights) in enumerate(FIGURES, start=1):
        md += [f"**Figura {n}. {name}**\n", f"![{name}](../exports/{img})\n"] + [p + "\n" for p in insights]
    OUT_MD.write_text("\n".join(md), encoding="utf-8")
    print(f"Markdown gerado: {OUT_MD}")


if __name__ == "__main__":
    build_docx()
    build_md()
