# Título
IA no Ensino Superior — Percepções Estudantis e Integridade Acadêmica

# Autor/equipe
Adson Silva

# 1. Caracterização do domínio
O domínio deste trabalho é o uso de tecnologias de escrita assistida e de inteligência artificial generativa (como Grammarly, ChatGPT e QuillBot) por estudantes do ensino superior. A popularização dessas ferramentas criou um problema para docentes e gestores universitários: entender quais ferramentas os estudantes conhecem, para quais finalidades as utilizam ou consideram utilizar, onde eles próprios traçam o limite entre o auxílio legítimo (apoio gramatical) e a violação da integridade acadêmica (redação integral de um trabalho) e que tipo de política institucional preferem. O painel interativo desenvolvido (Python, Dash e Plotly) organiza 13 visualizações em quatro seções — Perfil dos respondentes, Conhecimento e finalidades, Integridade acadêmica e Políticas institucionais — para apoiar a exploração descritiva dessas percepções sem distorcer escalas ordinais, denominadores ou respostas de múltipla escolha.

A base de dados utilizada é o levantamento realizado na University of Liverpool (Reino Unido) entre março e abril de 2023, com 2.555 estudantes respondentes (uma resposta por linha), disponibilizado por Parsons e Johnston (2023) no catálogo de dados da universidade sob licença CC BY 4.0 (DOI: 10.17638/datacat.liverpool.ac.uk/2297) e analisado por Johnston et al. (2024) no International Journal for Educational Integrity (DOI: 10.1007/s40979-024-00149-4). No pré-processamento foram mantidas apenas as respostas fechadas do questionário; o campo de consentimento e as sete colunas de texto livre foram excluídos, sem imputação, ponderação ou deduplicação.

# 2. Abstração de Dados
Tipo de dataset: Tabela (table) — cada item (linha) é um estudante respondente (2.555 itens) e cada atributo (coluna) é uma resposta fechada do questionário ou um valor derivado dela.

**Table 1. Abstração de Dados**

| Nome do atributo | Descrição do atributo | Tipo Abstrato | Domínio |
|---|---|---|---|
| faculty | Faculdade à qual o estudante pertence | Categórico | Humanidades e Ciências Sociais, Saúde e Ciências da Vida, Ciências e Engenharia, Não identificado |
| study_level | Nível de estudo do estudante | Categórico | Graduação, Pós-graduação (disciplinas), Pós-graduação (pesquisa), Preparatório (Foundation), Não identificado |
| confidence | Confiança autodeclarada na própria escrita acadêmica | Ordenado ordinal | {1, 2, 3, 4, 5} (1 = nada confiante; 5 = muito confiante) |
| awareness | Ferramentas que o estudante conhecia (multirresposta) | Categórico (conjunto de valores) | Grammarly, ChatGPT, QuillBot, DALI-E, ChatSonic, Jasper Chat, Outro, Nenhuma das opções |
| purposes | Finalidades para as quais utilizou ou considerou utilizar as ferramentas (multirresposta) | Categórico (conjunto de valores) | Acadêmica, Pessoal, Profissional, Não utilizou nem considerou, Prefere não informar, Outro |
| grammar_attitude | Posição sobre outro estudante usar a tecnologia para apoio gramatical em um trabalho | Ordenado ordinal (5 níveis) + categoria à parte “Outro” | Favorável, Parcialmente favorável, Neutro, Parcialmente contrário, Contrário, Outro |
| essay_attitude | Posição sobre outro estudante usar a tecnologia para redigir integralmente um trabalho | Ordenado ordinal (5 níveis) + categoria à parte “Outro” | Favorável, Parcialmente favorável, Neutro, Parcialmente contrário, Contrário, Outro |
| policy | Política institucional preferida para o uso dessas tecnologias | Categórico | Política única da universidade, Políticas por faculdade, Decisão de cada professor, Liberdade de uso, Banimento completo, Outro |
| tool_count | Número de ferramentas conhecidas (atributo derivado a partir de awareness, excluindo “Nenhuma das opções”) | Ordenado ordinal | 0, 1, 2, 3, 4+ |
| count / percent | Contagem e percentual de respondentes por categoria (atributos derivados por agregação, com denominador explícito) | Ordenado quantitativo | [0, 2.555] / [0%, 100%] |

# 3. Abstração de Tarefas
As tarefas foram abstraídas segundo a taxonomia de ações e alvos de Munzner (2014, cap. 3 — Why: Task Abstraction), que combina ações de análise (discover, present), de busca (lookup, locate, browse, explore) e de consulta (identify, compare, summarize) aplicadas a alvos como distribuições, extremos, relações parte-todo, correlações e dependências.

**Table 2. Abstração de Tarefas**

| Tarefa de domínio | Tarefa abstrata |
|---|---|
| T1. Conhecer a composição da amostra por faculdade e por nível de estudo, separadamente e em conjunto. | Summarize distribuição; identify relação parte-todo; compare distribuições de nível de estudo entre faculdades (faculty, study_level). |
| T2. Analisar como se distribui a confiança dos estudantes na própria escrita acadêmica. | Summarize distribuição de atributo ordinal; identify moda e extremos (confidence). |
| T3. Identificar as ferramentas mais conhecidas e o tamanho do repertório de cada estudante. | Identify extremos (ranking); summarize distribuição (awareness, tool_count). |
| T4. Comparar as finalidades de uso ou de consideração de uso, incluindo não uso e recusa em responder. | Compare valores entre categorias não exclusivas (purposes). |
| T5. Investigar se conhecer uma ferramenta se converte em uso acadêmico e se a confiança na escrita está associada à finalidade acadêmica. | Explore / compare correlação entre atributos (awareness × purposes; confidence × purposes). |
| T6. Comparar a aceitação do apoio gramatical com a da redação integral, no agregado e na combinação de respostas de cada estudante. | Compare distribuições ordinais divergentes; discover dependência na distribuição conjunta (grammar_attitude × essay_attitude). |
| T7. Identificar a política institucional preferida e comparar a aceitação de cada uso entre os grupos de política. | Identify extremos (ranking); compare valores entre grupos (policy × grammar_attitude, essay_attitude). |

# 4. Codificação Visual
## 4.1. Mapeamento tarefas x codificação
As codificações foram escolhidas segundo os critérios de expressividade e eficácia de Munzner (2014): atributos quantitativos são codificados preferencialmente por posição em escala comum e por comprimento, os canais de maior precisão perceptiva; atributos categóricos, por regiões espaciais separadas e matiz; atributos ordinais mantêm sua ordem natural no eixo. Todos os gráficos exibem o valor exato em rótulos ou no tooltip, e o painel permite alternar entre percentuais e contagens e filtrar os dados por faculdade.

**Tabela 3. Lista de codificações visuais**

| ID | Tarefa(s) associada (id) | Codificação visual | Atributos utilizados e Justificativa |
|---|---|---|---|
| 1 | T1 | Gráfico de barras horizontais | faculty (categórico) e count/percent (quantitativo). Comprimento de barras alinhadas em base comum, o canal mais preciso para comparar quantidades entre categorias; barras ordenadas por frequência e orientação horizontal para acomodar os nomes longos das faculdades sem inclinar o texto. |
| 2 | T1 | Gráfico de rosca (donut) | study_level (categórico) e count/percent (quantitativo). Categorias de escolha única que somam 100%, em pequeno número e com forte predominância de uma delas: a rosca comunica a relação parte-todo, e os rótulos com o percentual compensam a menor precisão do ângulo. |
| 3 | T1 | Gráfico de colunas verticais agrupadas | faculty (eixo x), study_level (matiz) e count/percent dentro de cada faculdade (altura). Posição em escala comum permite comparar os níveis de estudo dentro e entre faculdades; cada coluna mostra n e % no topo, inclusive para categorias pequenas. |
| 4 | T2 | Gráfico de colunas verticais ordenadas (1 a 5) | confidence (ordinal) e count/percent (quantitativo). As colunas seguem a ordem natural da escala no eixo x e a altura codifica a frequência; evita-se calcular média de uma escala ordinal ou desenhar curvas contínuas entre valores discretos. |
| 5 | T3 | Gráfico de barras horizontais | awareness (categórico multirresposta) e count/percent (quantitativo). Como um estudante pode marcar várias ferramentas, a soma passa de 100% e gráficos parte-todo seriam incorretos; barras independentes em base comum permitem o ranking. |
| 6 | T4 | Gráfico de barras horizontais | purposes (categórico multirresposta) e count/percent (quantitativo). Mesma justificativa do ID 5; as categorias “Não utilizou nem considerou” e “Prefere não informar” são mantidas para não confundir recusa com ausência de uso. |
| 7 | T5 | Gráfico de dispersão com bolhas | % que conhece a ferramenta (eixo x), % com finalidade acadêmica entre os que a conhecem (eixo y), número de usuários acadêmicos (área da bolha) e ferramenta (rótulo). As duas posições planares cruzam alcance e conversão acadêmica; a área é canal secundário para o volume absoluto. |
| 8 | T3 | Polígono de frequência (linha com marcadores e área) | tool_count (ordinal) e count/percent (quantitativo). Pontos em posição comum ligados por linha e área até a base zero evidenciam a forma da distribuição do número de ferramentas conhecidas. |
| 9 | T5 | Mapa de calor 2 × 5 | confidence (eixo x), seleção da finalidade acadêmica — selecionou/não selecionou (eixo y) — e percentual dentro de cada nível de confiança (luminância + texto na célula). A normalização por coluna torna comparáveis níveis com tamanhos muito diferentes (43 a 1.059 estudantes). |
| 10 | T6 | Barras empilhadas 100% com paleta divergente | grammar_attitude e essay_attitude (ordinais) e percent. Os dois cenários na mesma régua de 0 a 100%; azuis para posições favoráveis, cinza para neutro, vermelhos para contrárias e cinza claro hachurado para “Outro”, que não pertence à escala ordinal. |
| 11 | T6 | Mapa de calor 6 × 6 | grammar_attitude (eixo y), essay_attitude (eixo x) e count/percent sobre o total (luminância + texto). Mostra a distribuição conjunta das duas respostas de cada estudante, que as barras do ID 10 (marginais) não revelam. |
| 12 | T7 | Gráfico de barras horizontais | policy (categórico) e count/percent (quantitativo). Barras em base comum ordenadas por frequência; orientação horizontal para os nomes das políticas. |
| 13 | T7 | Gráfico de barras horizontais agrupadas | policy (eixo y), % favorável ao apoio gramatical (barra azul) e % favorável à redação integral (barra vermelha) dentro de cada política. Duas medidas por categoria comparadas lado a lado em base comum, com o valor impresso na ponta de cada barra. |

## 4.2. Gráficos produzidos
A seguir são apresentados os gráficos listados na Tabela 3, na ordem dos IDs, com os insights extraídos de cada um.

**Figura 1. Faculdade (ID 1)**

![Faculdade (ID 1)](../exports/profile_faculty.png)

A amostra tem maior participação de Humanidades e Ciências Sociais (1.033; 40,4%), seguida por Saúde e Ciências da Vida (759; 29,7%) e Ciências e Engenharia (680; 26,6%); 83 respondentes (3,2%) não identificaram a faculdade. As três áreas estão bem representadas, mas o peso maior de Humanidades deve ser considerado ao ler os resultados agregados.

**Figura 2. Nível de estudo (ID 2)**

![Nível de estudo (ID 2)](../exports/profile_level.png)

A amostra é predominantemente de graduação (1.782; 69,7%), seguida por pós-graduação por disciplinas (579; 22,7%) e por pesquisa (167; 6,5%). Preparatório (17; 0,7%) e não identificado (10; 0,4%) são residuais. Os resultados refletem, portanto, sobretudo a visão de estudantes de graduação.

**Figura 3. Composição demográfica: faculdade × nível de estudo (ID 3)**

![Composição demográfica: faculdade × nível de estudo (ID 3)](../exports/profile_cross.png)

A graduação predomina em todas as faculdades: 72,2% em Humanidades (746) e em Saúde (548) e 65,6% em Ciências e Engenharia (446). A pós-graduação por disciplinas tem maior peso relativo em Ciências e Engenharia (182; 26,8%) do que em Humanidades (216; 20,9%) e Saúde (149; 19,6%). A pós-graduação por pesquisa fica entre 6% e 7% nas três faculdades (62, 53 e 47 estudantes). Entre os que não identificaram a faculdade (83), a proporção de pós-graduação por disciplinas é maior (32; 38,6%).

**Figura 4. Confiança na escrita acadêmica · 1–5 (ID 4)**

![Confiança na escrita acadêmica · 1–5 (ID 4)](../exports/v2.png)

A confiança concentra-se nos níveis intermediário e alto: o nível 4 é a moda (1.059; 41,4%), seguido do nível 3 (952; 37,3%), que juntos somam 78,7% da amostra. Os extremos são minoritários: nível 1 com 43 estudantes (1,7%), nível 2 com 228 (8,9%) e nível 5 com 273 (10,7%).

**Figura 5. Ferramentas conhecidas (ID 5)**

![Ferramentas conhecidas (ID 5)](../exports/v1.png)

Em março–abril de 2023, o Grammarly era a ferramenta mais conhecida (2.260; 88,5%), à frente do ChatGPT (1.761; 68,9%). Em seguida aparecem QuillBot (693; 27,1%) e DALI-E (301; 11,8%); ChatSonic (2,5%), Jasper Chat (2,0%) e Outro (1,0%) são residuais. Apenas 178 estudantes (7,0%) não conheciam nenhuma das opções.

**Figura 6. Finalidades de utilização ou consideração do uso (ID 6)**

![Finalidades de utilização ou consideração do uso (ID 6)](../exports/v3.png)

A finalidade acadêmica lidera (1.302; 51,0%), mas uma parcela expressiva não utilizou nem considerou utilizar as ferramentas (898; 35,1%). O uso pessoal foi marcado por 763 estudantes (29,9%) e o profissional por 444 (17,4%); Outro (1,7%) e Prefere não informar (1,5%) têm baixa incidência.

**Figura 7. Conhecimento da ferramenta × conversão para finalidade acadêmica (ID 7)**

![Conhecimento da ferramenta × conversão para finalidade acadêmica (ID 7)](../exports/v9.png)

Grammarly e ChatGPT dominam em alcance e em número absoluto de estudantes com finalidade acadêmica (1.251 e 920, as maiores bolhas), mas convertem cerca de metade de quem as conhece (55,4% e 52,2%). Entre as ferramentas conhecidas por mais de 10% da amostra, o QuillBot tem a maior conversão (452 de 693; 65,2%) e o DALI-E a menor (147 de 301; 48,8%). Jasper Chat (63,5%) e Outro (72,0%) têm taxas altas, porém com grupos muito pequenos (52 e 25 estudantes).

**Figura 8. Repertório: número de ferramentas conhecidas por estudante (ID 8)**

![Repertório: número de ferramentas conhecidas por estudante (ID 8)](../exports/v10.png)

A distribuição é unimodal, com pico em 2 ferramentas (1.017; 39,8%). Conhecem 1 ferramenta 586 estudantes (22,9%) e 3 ferramentas 622 (24,3%); nos extremos, 174 (6,8%) não conheciam nenhuma e 156 (6,1%) conheciam 4 ou mais. O conhecimento estava, portanto, concentrado em poucas ferramentas.

**Figura 9. Confiança na escrita × seleção da finalidade acadêmica (ID 9)**

![Confiança na escrita × seleção da finalidade acadêmica (ID 9)](../exports/v5.png)

A seleção da finalidade acadêmica é maior nos níveis 2 (131 de 228; 57,5%) e 3 (513 de 952; 53,9%) e diminui à medida que a confiança aumenta: 48,7% no nível 4 e 45,8% no nível 5. O nível 1 tem a menor proporção (17 de 43; 39,5%), mas é um grupo pequeno. Trata-se de associação descritiva, sem implicar causalidade.

**Figura 10. Aceitação: apoio gramatical × redação integral (ID 10)**

![Aceitação: apoio gramatical × redação integral (ID 10)](../exports/v4.png)

Há uma inversão clara conforme o tipo de uso. No apoio gramatical, 53,5% são favoráveis ou parcialmente favoráveis (1.366), 26,2% neutros e 19,0% contrários ou parcialmente contrários. Na redação integral, 70,5% são contrários ou parcialmente contrários (1.800), sendo 48,5% totalmente contrários, e apenas 13,8% (352) são favoráveis. Os estudantes distinguem nitidamente revisão de texto de terceirização da autoria.

**Figura 11. Matriz de transição ética: apoio gramatical × redação integral (ID 11)**

![Matriz de transição ética: apoio gramatical × redação integral (ID 11)](../exports/v7.png)

A combinação mais frequente é “parcialmente favorável ao apoio gramatical e contrário à redação integral” (329; 12,9%), seguida de “neutro × contrário” (294; 11,5%), “parcialmente contrário × contrário” (224; 8,8%) e “favorável × contrário” (197; 7,7%). No total, 866 estudantes (33,9%) são favoráveis ao apoio gramatical e contrários à redação integral, enquanto apenas 132 (5,2%) são favoráveis aos dois usos. A rejeição à redação integral não decorre de rejeição à tecnologia em geral.

**Figura 12. Preferências de políticas institucionais (ID 12)**

![Preferências de políticas institucionais (ID 12)](../exports/v6.png)

Os estudantes preferem regras claras a extremos: política única da universidade (1.049; 41,1%), políticas por faculdade (665; 26,0%) e decisão de cada professor (433; 16,9%) somam 84,0%. Liberdade de uso (246; 9,6%) e banimento completo (116; 4,5%) são minoritários; Outro reúne 1,8%.

**Figura 13. Preferência de política × aceitação de uso (ID 13)**

![Preferência de política × aceitação de uso (ID 13)](../exports/v8.png)

Em todos os grupos, a aceitação do apoio gramatical supera a da redação integral. Quem defende banimento completo (116) praticamente não aceita nenhum dos usos (8,6% e 0,9%). Nos três grupos de regulação (política única, por faculdade e por professor), o apoio gramatical varia de 49,9% a 61,4%, enquanto a redação integral fica entre 8,0% e 17,8%. Já no grupo que defende liberdade de uso (246), a aceitação da redação integral sobe para 47,2% (e a do apoio gramatical para 75,2%), mostrando coerência entre a política preferida e a tolerância ao uso.
