# Avaliação de Modelos de Visão-Linguagem (VLMs) na Detecção e Anonimização de Dados Pessoais (PII) em Cenários Multimodais: Texto, Imagens e Documentos Digitalizados

Trabalho final — Visão Computacional (PPGTI3007), 2026.2 — categoria 9 (Uso de LLMs e VLMs).

> **Estado atual:** revisão da literatura feita; estudo principal em documentos sintéticos pareados (12 modelos, 4 variantes de imagem), três conjuntos externos, baselines sem LLM (regex, GLiNER-PII, Presidio) e um modelo rodando localmente. O foco da análise é **inglês**; português entra como verificação curta. O que falta está em [3.8](#38-limitações).

**Apresentação (15 min):** [docs/apresentacao.html](docs/apresentacao.html) — um único arquivo, funciona sem internet; baixe e abra no navegador. Setas ou espaço avançam, `N` mostra as notas do apresentador, `T` zera o cronômetro, `F` entra em tela cheia. O slide 13 é a demonstração interativa, com saídas reais dos modelos.

## 1. Introdução

Documentos com dados pessoais (PII) raramente chegam como texto limpo: chegam como fotos de formulários, PDFs digitalizados, capturas de tela de conversas. Antes de compartilhar, arquivar ou enviar esse material a um serviço de IA, é preciso **anonimizá-lo** — localizar cada dado pessoal e cobri-lo. A LGPD (Lei 13.709/2018) torna isso uma obrigação prática para qualquer organização brasileira.

Para texto, o problema é bem estudado (NER, Presidio, LLMs). Para imagens, o caminho clássico é OCR → NER → caixas pretas. Os VLMs prometem um atalho: ler a imagem e apontar o que é sensível, sem OCR. A pergunta deste trabalho é **o quanto essa promessa se sustenta**:

- **QP1 — Lacuna de modalidade.** Dado o *mesmo documento*, quanto um modelo perde ao ler pixels em vez de texto?
- **QP2 — Localização.** VLMs conseguem dizer *onde* está o dado (caixas) com precisão suficiente para redigir a imagem? Como se comparam a OCR+NER e a um híbrido (VLM diz *o quê*, OCR diz *onde*)?
- **QP3 — Robustez.** O que acontece quando o documento é digitalizado com ruído, baixa resolução, inclinação, ou fotografado com perspectiva?
- **QP4 — Abertos × proprietários.** Modelos abertos que rodam localmente (sem enviar o documento a terceiros — o cenário que faz sentido para privacidade) chegam perto dos modelos de API? A que custo e latência?
- **QP5 — Fora do sintético e fora do inglês.** As conclusões valem em conjuntos externos (documentos empresariais, capturas de tela)? E, como verificação secundária, em documentos em português com identificadores brasileiros (CPF, RG)?

O foco é o inglês: é nele que estão as amostras maiores, os dois conjuntos externos principais e as conclusões. O português repete o mesmo desenho em escala menor, só para verificar se o quadro muda.

A revisão da literatura ([review/REVIEW.md](review/REVIEW.md)) mostra que as peças existem separadamente, mas não encontramos nenhum estudo que passe os **mesmos documentos** por (a) um redator de texto sobre o texto verdadeiro, (b) um pipeline OCR+NER e (c) um VLM sobre os pixels, com métricas comuns.

## 2. Desenvolvimento

### 2.1 Desenho experimental: modalidades pareadas

O núcleo do benchmark é um conjunto sintético em que **cada documento existe em cinco formas com exatamente o mesmo conteúdo**:

| Variante | O que é | Arquivo |
|---|---|---|
| `text` | texto puro + spans de caracteres de cada PII | campo `text` |
| `clean` | página "nascida digital" renderizada | PNG |
| `scan` | digitalização leve: tons de cinza, inclinação ±2°, desfoque, ruído, JPEG q55 | JPG + PDF de 1 página |
| `scan_hard` | digitalização ruim: 60% da resolução, inclinação 3–6°, ruído forte, manchas, JPEG q28 | JPG + PDF |
| `photo` | foto de celular: perspectiva, fundo, tom amarelado, sombra | JPG |

![O mesmo documento nas quatro variantes de imagem](docs/figures/data_variants.jpg)

*O mesmo documento nas quatro variantes de imagem. Abaixo, as mesmas linhas em tamanho real: o scan ruim ainda é legível para uma pessoa, com esforço.*

![As mesmas linhas em cada variante, em tamanho real](docs/figures/data_variants_zoom.jpg)

Como o conteúdo é idêntico, qualquer diferença de acerto entre variantes é causada pela modalidade, não pelo documento. As caixas de cada PII são conhecidas por construção (o renderizador registra a caixa de cada palavra e as transformações geométricas são aplicadas também às caixas).

São cinco tipos de documento, em português (pt-BR) e inglês (en-US): ficha cadastral, carta/notificação, recibo/nota de serviço, receituário médico e captura de tela de conversa. Cada um contém **negativos difíceis** — CNPJ, telefone 0800, número de protocolo, data de emissão, valores — que parecem PII mas não são dados de pessoa natural, para medir excesso de redação.

O estudo principal usa 100 documentos em inglês (982 menções de PII, cerca de 10 por documento) e, para a verificação em português, outros 100 (986 menções).

![Os cinco tipos de documento](docs/figures/data_doc_types.jpg)

*Os cinco tipos de documento (versão em inglês, variante limpa). Os equivalentes em português estão na seção [3.6](#36-verificação-em-português).*

A referência de cada documento é uma lista de menções, cada uma com tipo, texto e caixa:

![Referência: uma caixa tipada por menção de PII](docs/figures/data_ground_truth.jpg)

*Nome da empresa, EIN, linha 1-800, número de referência e data de emissão ficam de fora de propósito: são os negativos difíceis.*

O que se pede ao modelo é a mesma lista. Para o documento acima, uma resposta correta do pipeline `vlm` começa assim (o pipeline `vlm_box` acrescenta `"box": [x1, y1, x2, y2]` a cada item):

```json
{"entities": [
  {"type": "PERSON",     "text": "Mario Hernandez"},
  {"type": "BIRTH_DATE", "text": "01/27/1977"},
  {"type": "GOV_ID",     "text": "824-62-8194"},
  {"type": "GOV_ID",     "text": "T219-9351-8190"},
  {"type": "PERSON",     "text": "Debra Jones"},
  {"type": "ADDRESS",    "text": "6281 Castro Springs"}
]}
```

Código: [piibench/synth/templates.py](piibench/synth/templates.py), [piibench/synth/generate.py](piibench/synth/generate.py). As figuras deste README são geradas por [scripts/make_figures.py](scripts/make_figures.py).

Conjuntos externos (documentos reais) entram para validade externa — ver seção 2.5.

### 2.2 Taxonomia

Nove rótulos unificados, usados nos prompts, nos dados e nas métricas ([piibench/taxonomy.py](piibench/taxonomy.py)): `PERSON`, `EMAIL`, `PHONE`, `ADDRESS`, `BIRTH_DATE`, `GOV_ID` (CPF, RG, CNH, SSN…), `FINANCIAL` (cartão, conta), `CREDENTIAL` (usuário, senha), `OTHER_ID` (placa, prontuário, IP).

### 2.3 Pipelines comparados

| Pipeline | Entrada do modelo | Papel na comparação |
|---|---|---|
| `regex` | texto verdadeiro | piso: quanto da tarefa é só casar padrões |
| `text` | texto verdadeiro → LLM | teto: nenhuma visão envolvida |
| `ocr_regex` | OCR → regex | piso clássico em imagem |
| `ocr_llm` | OCR → LLM | pipeline clássico em dois estágios |
| `vlm` | imagem → VLM devolve os valores de PII | VLM como leitor; a localização vem depois (OCR ou oráculo) |
| `vlm_box` | imagem → VLM devolve valores **e caixas** | redação visual ponta a ponta |
| `vlm_box_all` | igual, pedindo uma caixa **por ocorrência** | páginas que repetem o mesmo valor (conjuntos externos) |
| `vlm_pdf` | PDF digitalizado enviado como arquivo | tratamento de PDF pelo provedor |
| `gliner`, `ocr_gliner` | texto verdadeiro ou OCR → GLiNER-PII + regex | baseline clássico OCR + NER, sem LLM |
| `presidio` | imagem → Presidio Image Redactor (Tesseract + spaCy) | ferramenta aberta de referência, como distribuída |

Todos os modelos usam o mesmo prompt ([piibench/prompts.py](piibench/prompts.py)), temperatura 0 e uma única execução; só a entrada muda. OpenRouter, API direta da OpenAI e modelos locais (Ollama) passam pelo mesmo cliente compatível com OpenAI ([piibench/llm.py](piibench/llm.py)), com cache em disco para nunca pagar duas vezes pela mesma chamada. O pipeline `vlm_pdf` está implementado, mas não foi executado.

Modelos avaliados ([configs/models.toml](configs/models.toml)). "Docs" é o número de documentos em inglês do conjunto sintético; nos três modelos mais caros são os primeiros 50, por orçamento:

| Grupo | Modelo | Acesso | Docs (inglês) |
|---|---|---|---|
| Proprietário, fronteira | Gemini 4 Hydrogen | OpenRouter | 50 |
| | Claude Sonnet 5.5 | OpenRouter | 50 |
| | GPT-6.1 Sol | OpenAI | 50 |
| Proprietário, econômico | Gemini 3.8 Flash | OpenRouter | 100 |
| | Claude Haiku 5.5 | OpenRouter | 100 |
| | GPT-5.6 Terra | OpenAI | 100 |
| | GPT-5.6 Luna | OpenAI | 100 |
| Pesos abertos, servidos por API | Qwen 3.8 27B | OpenRouter | 100 |
| | Gemma 4 31B | OpenRouter | 100 |
| | Gemma 4 26B-A4B | OpenRouter | 100 |
| | Mistral Small 2603 | OpenRouter | 100 |
| | Qwen3-VL 8B | OpenRouter | 100 |
| Pesos abertos, local | Qwen3-VL 8B, 4 bits (`qwen3-vl:8b-instruct`, Ollama, RTX 4060 Ti 16 GB) | local | 100 |

Onde o provedor expõe o controle, o raciocínio foi fixado em "baixo" (em testes, os tokens de raciocínio ocultos eram a maior parte do custo). Nos modelos da OpenAI as imagens foram enviadas com `detail: high`.

**Grounding.** Para os pipelines que devolvem apenas strings, as caixas são obtidas casando cada valor com palavras da página ([piibench/grounding.py](piibench/grounding.py)): `oracle` usa as caixas verdadeiras das palavras (isola *reconhecimento* de *localização*); `ocr` usa as caixas de palavra do OCR (RapidOCR; o que um sistema híbrido implantável faria); `native` usa as caixas emitidas pelo próprio VLM (o prompt pede `[x1, y1, x2, y2]` normalizado de 0 a 1000). Toda caixa prevista recebe 2 px de margem.

### 2.4 Métricas

Implementadas sem dependências em [piibench/metrics.py](piibench/metrics.py); micro-média sobre documentos.

1. **Detecção por valor** (`det_precision/recall/f1`, e versão tipada): o modelo *nomeou* cada valor de PII? Comparação normalizada (sem acento, caixa ou pontuação) com tolerância de similaridade ≥ 0,85. Independe de modalidade — é a métrica que permite comparar texto × imagem × scan diretamente (QP1, QP3).
2. **Vazamento** (`leak_rate`): fração de caracteres (texto) ou de área (imagem) de PII que ficou descoberta após a redação.
3. **Excesso de redação** (`over_redaction`): fração do conteúdo não sensível que foi coberta — o custo de utilidade.
4. **Redação por menção** (`mention_redaction_recall`): menções com ≥ 90% cobertos.
5. **Documento totalmente redigido** (`doc_fully_redacted`): fração de documentos sem nenhuma menção vazada. É a métrica que importa na prática: uma página com um único CPF visível continua insegura.
6. **F1 de caixas** (`box_f1`, IoU ≥ 0,5): calculado, mas não usado nas conclusões — ver [3.8](#38-limitações).
7. **Custo e latência** por documento.

Detecção e página totalmente redigida vêm com intervalo de 95% por bootstrap sobre documentos ([piibench/evaluate.py](piibench/evaluate.py)).

### 2.5 Dados externos

Três conjuntos externos testam se as conclusões do conjunto sintético valem fora dele. Os documentos entram como vieram, sem degradação adicional; levantamento completo, licenças e comandos de download em [review/DATASETS.md](review/DATASETS.md), loaders em [piibench/data/](piibench/data/).

| Conjunto | O que é | Uso aqui | Limite da anotação |
|---|---|---|---|
| **BID** (amostra) | fotos e scans de RG, CPF e CNH brasileiros, com valores pessoais sintéticos sobre o layout real; texto muitas vezes girado 90° | 120 imagens, 20 de cada uma de 6 classes | a fonte traz caixa e transcrição por linha, sem tipo. Tipamos por conteúdo só o que é confiável: números (CPF, RG, registros), nomes e a data de nascimento do cartão de CPF. O resto fica sem rótulo, então **só recall, vazamento e página totalmente redigida valem**; precisão não |
| **hyperbots** `synthetic-pii-redaction` (inglês) | 100 páginas empresariais sintéticas (KYC, ficha de paciente, holerite, extrato…), parte com fonte manuscrita; 66 delas repetem um valor (por exemplo, o nome na assinatura) | todas as 100, com texto verdadeiro e caixas | taxonomia própria, mais estreita que a nossa (um "Member ID" não é PII para eles), o que rebaixa a precisão |
| **WebPII** (inglês) | capturas de tela de páginas de compra com dados pessoais sintéticos | 100 páginas "completas" do primeiro shard de teste | a noção de PII deles é mais larga (país, estado, código promocional, endereços de lojas): só as chaves que cabem na nossa taxonomia viram referência. Valores digitados em campos de formulário vêm com a caixa do campo inteiro: contam para detecção, não para redação |

![Exemplos dos conjuntos externos em inglês](docs/figures/data_external.jpg)

*Uma página do hyperbots (Hyperbots Inc., CC BY 4.0) e uma captura do WebPII (Apache-2.0). Imagens do BID não são reproduzidas aqui porque o conjunto não declara licença.*

Nenhum deles tem caixas por palavra, então não há grounding `oracle` nem medida de excesso de redação. As caixas de referência do hyperbots e do WebPII incluem margem em volta do texto (uma caixa justa e correta cobria só ~65% delas); os loaders as encolhem até a tinta. No BID, desenhado à mão por linha, a menção conta como redigida com 75% de cobertura. Por serem scans de documentos reais, as imagens do BID não foram enviadas à API da OpenAI (cota do programa de compartilhamento de dados).

Não usados ainda: MIDV-2020 (5 GB), VISPR Redactions (fotos reais de pessoas), Nemotron-PII e pii-br-synthetic (só texto).

### 2.6 Baselines sem LLM

- **Regex** ([piibench/baselines.py](piibench/baselines.py)): CPF, RG, SSN, cartão, telefone, CEP, placa, IP, e-mail, data de nascimento por contexto.
- **GLiNER-PII + regex**: `urchade/gliner_multi_pii-v1` (NER zero-shot multilíngue, 20 rótulos mapeados para a taxonomia, limiar 0,5), unido aos padrões de regex. Sobre o texto verdadeiro (`gliner`) ou sobre o OCR (`ocr_gliner`).
- **Presidio Image Redactor** como distribuído: Tesseract 5 (`eng`/`por`), spaCy (`en_core_web_lg`, `pt_core_news_lg`) e os reconhecedores de padrão do próprio Presidio, com o filtro de rótulos padrão. O Presidio não tem reconhecedor de CPF nem de RG, e marca toda data como entidade.

Ainda fora: uma ferramenta de nuvem (Google SDP ou Textract + Comprehend) e um LayoutLMv3 ajustado.

## 3. Resultados

Cerca de 30 mil chamadas a modelos: 10,3 mil no conjunto sintético em inglês, 8,2 mil no português, 11,7 mil nos três conjuntos externos. Custo: US$ 36 pagos no OpenRouter; as chamadas à OpenAI couberam na cota gratuita diária e custariam cerca de US$ 31 a preço de tabela. Tabelas completas em [outputs/summary.md](outputs/summary.md) (geradas por [scripts/summarize.py](scripts/summarize.py)); uma linha por execução, com intervalos de confiança, em [outputs/results.csv](outputs/results.csv).

**Todas as tabelas das seções 3.1 a 3.4 são do inglês.** Como ler as diferenças: com 100 documentos, o intervalo de 95% da fração de páginas totalmente redigidas tem até ±10 pontos; com 50 documentos (os três modelos de fronteira), até ±13. No F1 de detecção, ±0,006. Diferenças menores que isso não são ranking.

### 3.0 Resumo

1. **Ler a imagem não custa nada em páginas legíveis.** O mesmo modelo detecta PII no texto, na página limpa, no scan leve e na foto com o mesmo F1 (diferença até 0,009 em 11 de 12 modelos).
2. **O scan ruim separa os modelos**: Gemini e Claude seguem acima de 0,94; os três modelos da OpenAI caem para 0,52–0,69.
3. **Detectar bem não é redigir bem.** Com F1 ≥ 0,96, a fração de páginas sem nenhum dado visível vai de 46% a 92%.
4. **Quem localiza importa mais do que quem lê.** No conjunto sintético, caixas do OCR igualam ou superam as desenhadas pelo modelo em todos os 12 modelos; só o GPT-6.1 Sol desenha caixas confiáveis.
5. **Em páginas legíveis, a visão do VLM não acrescenta redação**: OCR → LLM empata com VLM + OCR. No scan ruim e em capturas de tela, OCR → LLM é melhor, porque a string do VLM nem sempre casa com o que o OCR leu.
6. **Nada chega a 100%.** A melhor configuração implantável redige 92–96% das páginas legíveis e 64% dos scans ruins.
7. **Baselines:** GLiNER-PII + regex redige 59% das páginas limpas, no nível dos modelos intermediários; o Presidio como distribuído, 0%.
8. **Os resultados se repetem nos dois conjuntos externos em inglês** e, em escala menor, no português.

### 3.1 Detecção: o modelo nomeia cada dado pessoal? (QP1, QP3)

F1 por valor. As cinco primeiras colunas são o mesmo modelo lendo o mesmo documento em formas diferentes; as duas últimas são o pipeline clássico OCR → LLM.

| Modelo | Docs | Texto | Imagem limpa | Scan leve | Foto | Scan ruim | OCR→LLM, scan leve | OCR→LLM, scan ruim |
|---|---|---|---|---|---|---|---|---|
| Gemini 4 Hydrogen | 50 | 0,996 | 0,994 | 0,993 | 0,994 | 0,983 | 0,993 | 0,841 |
| Claude Sonnet 5.5 | 50 | 0,989 | 0,990 | 0,993 | 0,995 | 0,978 | 0,990 | 0,831 |
| GPT-6.1 Sol | 50 | 0,988 | 0,992 | 0,990 | 0,990 | 0,685 | 0,992 | 0,835 |
| Gemini 3.8 Flash | 100 | 0,994 | 0,985 | 0,987 | 0,988 | 0,970 | 0,988 | 0,845 |
| Claude Haiku 5.5 | 100 | 0,986 | 0,988 | 0,988 | 0,984 | 0,943 | 0,983 | 0,847 |
| GPT-5.6 Terra | 100 | 0,988 | 0,981 | 0,979 | 0,982 | 0,586 | 0,983 | 0,846 |
| GPT-5.6 Luna | 100 | 0,985 | 0,979 | 0,978 | 0,979 | 0,522 | 0,983 | 0,836 |
| Qwen 3.8 27B (aberto) | 100 | 0,988 | 0,982 | 0,983 | 0,982 | 0,867 | 0,982 | 0,830 |
| Gemma 4 31B (aberto) | 100 | 0,990 | 0,985 | 0,985 | 0,983 | 0,944 | 0,986 | 0,838 |
| Gemma 4 26B-A4B (aberto) | 100 | 0,989 | 0,962 | 0,968 | 0,956 | 0,902 | 0,985 | 0,830 |
| Mistral Small 2603 (aberto) | 100 | 0,981 | 0,975 | 0,974 | 0,971 | 0,813 | 0,977 | 0,792 |
| Qwen3-VL 8B (aberto) | 100 | 0,959 | 0,959 | 0,960 | 0,959 | 0,867 | 0,950 | 0,775 |

- **Não há lacuna de modalidade em páginas legíveis (QP1).** De texto para imagem limpa, a queda é de no máximo 0,009 para 11 modelos. A exceção é o Gemma 4 26B-A4B (0,989 → 0,962).
- **Scan leve e foto de celular não mudam nada (QP3).** Inclinação de ±2°, ruído, JPEG q55 e perspectiva ficam a até 0,006 da imagem limpa.
- **O scan ruim separa os modelos.** Gemini, Claude e Gemma 4 31B ficam entre 0,94 e 0,98; Gemma 26B, Qwen e Mistral entre 0,81 e 0,90; os três modelos da OpenAI entre 0,52 e 0,69. Os modelos da OpenAI leem bem o scan leve e já recebiam a imagem com `detail: high`; a causa da queda não foi investigada.
- **Ler direto ou passar por OCR depende do modelo.** No scan ruim, a leitura direta supera OCR → LLM para todos menos os da OpenAI, para os quais o OCR é o melhor caminho (0,84).
- **O rótulo fraco é `OTHER_ID`** (prontuário, placa, IP): recall entre 0,29 e 0,55 para dez dos doze modelos em imagem limpa; os outros rótulos ficam em 0,94 ou mais, com exceção de `FINANCIAL` nos três modelos menores (0,74–0,84).

### 3.2 Redação: a página sai sem nenhum dado visível? (QP2)

O produto final é a página com tarjas. Um caso que dá certo:

![Entrada e saída de uma redação bem-sucedida](docs/figures/redaction_before_after.jpg)

Nas figuras de exemplo desta seção, a tarja preta é o que o sistema esconderia; cada menção de PII aparece **contornada em verde** quando ao menos 90% dela está coberta e **em vermelho** quando continua legível.

Porcentagem de **documentos totalmente redigidos** (toda menção com pelo menos 90% da área coberta). As colunas comparam quem lê e quem localiza.

| Modelo | Docs | Limpa: caixas do próprio VLM | Limpa: VLM lê, OCR localiza | Scan leve: OCR → LLM | Scan ruim: VLM lê, OCR localiza | Scan ruim: OCR → LLM | Scan ruim: VLM lê, caixas verdadeiras |
|---|---|---|---|---|---|---|---|
| Gemini 4 Hydrogen | 50 | 60% | 92% | 96% | 40% | 64% | 84% |
| Claude Sonnet 5.5 | 50 | 52% | 76% | 80% | 40% | 48% | 78% |
| GPT-6.1 Sol | 50 | 86% | 92% | 96% | 4% | 62% | 18% |
| Gemini 3.8 Flash | 100 | 61% | 79% | 93% | 38% | 59% | 78% |
| Claude Haiku 5.5 | 100 | 23% | 68% | 66% | 34% | 55% | 65% |
| GPT-5.6 Terra | 100 | 7% | 71% | 71% | 2% | 51% | 5% |
| GPT-5.6 Luna | 100 | 6% | 58% | 66% | 1% | 48% | 3% |
| Qwen 3.8 27B (aberto) | 100 | 10% | 64% | 51% | 21% | 41% | 45% |
| Gemma 4 31B (aberto) | 100 | 0% | 55% | 54% | 29% | 40% | 61% |
| Gemma 4 26B-A4B (aberto) | 100 | 0% | 54% | 59% | 27% | 39% | 47% |
| Mistral Small 2603 (aberto) | 100 | 0% | 49% | 53% | 13% | 32% | 27% |
| Qwen3-VL 8B (aberto) | 100 | 14% | 46% | 55% | 20% | 34% | 40% |

- **Detectar bem não basta para redigir bem.** Todos têm F1 ≥ 0,96 em páginas legíveis, mas a fração de páginas totalmente redigidas vai de 46% a 92%. Com cerca de 10 menções por documento, um recall de 0,97 por menção já deixa uma em cada quatro páginas com algo visível.
- **Caixas desenhadas pelo próprio VLM só são confiáveis no GPT-6.1 Sol**: 86% das páginas limpas (intervalo 76–94%) e 0,5% da área de PII à mostra. Gemini 4 Hydrogen, Gemini Flash e Claude Sonnet ficam entre 52% e 61%; os demais, em 23% ou menos; os modelos abertos, entre 0% e 14%.
![Quem desenha as caixas: o próprio modelo ou o OCR](docs/figures/redaction_who_draws.jpg)

*O mesmo documento, três arranjos. O Claude Haiku nomeia todos os valores certos, mas as caixas que ele desenha saem deslocadas; com as caixas do OCR, o mesmo modelo cobre tudo.*

- **Margem maior ajuda só quem já acerta por pouco.** Com 16 px de margem (em vez de 2), o GPT-6.1 Sol chega a 100% e o Gemini 4 Hydrogen a 80%; Claude Haiku (28%), GPT-5.6 Terra (33%) e Qwen 27B (23%) continuam longe. Ler as coordenadas em outra convenção (yxyx, pixels) não melhora nenhum modelo.
- **O híbrido (VLM diz o quê, OCR diz onde) iguala ou supera as caixas do VLM em todos os modelos** (no GPT-6.1 Sol por 6 pontos, dentro do intervalo) e chega a 92% com Gemini 4 Hydrogen e GPT-6.1 Sol.
- **Em páginas legíveis, o pipeline clássico empata com o híbrido.** No scan leve, OCR → LLM e VLM + OCR ficam a poucos pontos um do outro: quando o OCR funciona, a visão do VLM não acrescenta redação. As melhores configurações chegam a 96%.
- **No scan ruim, quem lê melhor não redige melhor.** Os VLMs fortes leem quase tudo (F1 0,98), mas o híbrido só redige 40% das páginas: a string correta do VLM não casa com o que o OCR leu errado, e a menção fica sem caixa. O OCR → LLM redige mais (48–64%) mesmo com F1 de 0,84, porque a string errada que ele devolve casa com as próprias caixas. Com as caixas verdadeiras, os mesmos VLMs chegariam a 78–84%: **o gargalo é localizar, não reconhecer.** Nenhuma configuração testada sem caixas verdadeiras passa de 64% (caixas do VLM não foram testadas no scan ruim).

![Scan ruim: quem lê melhor não redige melhor](docs/figures/redaction_bad_scan.jpg)

*Scan ruim de uma conversa. À esquerda, o Gemini lê a senha corretamente, mas o OCR leu outra coisa e a string não encontra caixa. No centro, o pipeline só de texto cobre a senha porque usa a própria leitura do OCR. À direita, as caixas verdadeiras. O nome no topo fica com menos de 90% de cobertura nos dois arranjos implantáveis.*

Vazamento de área e excesso de redação estão em [outputs/summary.md](outputs/summary.md). Em resumo: com caixas do OCR, 1–9% da área de PII fica à mostra em páginas legíveis e 0,4–4% das palavras não sensíveis são cobertas; no scan ruim, o excesso sobe para 4–12%.

### 3.3 Baselines sem LLM

Mesmos documentos em inglês; GLiNER e regex localizam com as caixas do OCR, o Presidio com as do Tesseract.

| Sistema | Entrada | F1 | Precisão | Recall | Área de PII vazada | Palavras não sensíveis cobertas | Documentos totalmente redigidos |
|---|---|---|---|---|---|---|---|
| Regex | Imagem limpa | 0,627 | 1,000 | 0,457 | 63,2% | 0,5% | 0% |
| GLiNER-PII + regex | Texto | 0,941 | 0,906 | 0,980 | 3,8% | 3,7% | 62% |
| GLiNER-PII + regex | Imagem limpa | 0,936 | 0,908 | 0,966 | 5,6% | 2,6% | 59% |
| GLiNER-PII + regex | Scan ruim | 0,752 | 0,804 | 0,706 | 14,7% | 10,0% | 24% |
| Presidio (Tesseract + spaCy) | Imagem limpa | 0,574 | 0,481 | 0,713 | 29,5% | 10,5% | 0% |
| Presidio (Tesseract + spaCy) | Scan ruim | 0,111 | 0,278 | 0,069 | 87,9% | 1,9% | 0% |

![Presidio, GLiNER e um VLM no mesmo documento](docs/figures/redaction_baselines.jpg)

*O Presidio cobre rótulos de campo ("Date", "Address:") e deixa endereço, telefone e placa; o GLiNER deixa passar uma menção; o Gemini com caixas do OCR cobre todas.*

- **OCR + GLiNER-PII + regex é um baseline sério.** 59% das páginas limpas totalmente redigidas: acima de cinco dos doze modelos no arranjo híbrido, sem nenhuma API. O que lhe falta é precisão (0,91) e os scans ruins (24%).
- **Fora do conjunto sintético, ele cai mais do que os LLMs** (seção 3.4): 54% no hyperbots, 22% no WebPII.
- **O Presidio como distribuído não redige nenhuma página por inteiro.** Em páginas limpas encontra 71% dos valores com precisão de 0,48 (marca toda data e muitos rótulos de campo como entidade) e cobre 10% do texto não sensível. No scan ruim o Tesseract quase não lê (recall 0,07).
- **Regex sozinho encontra metade**: precisão 1,00, recall 0,46. Pega SSN, e-mail, telefone e cartão, mas não nomes nem endereços.

### 3.4 Conjuntos externos em inglês (QP5)

Documentos totalmente redigidos. "Caixas do VLM" aqui usa o prompt que pede uma caixa por ocorrência (ver nota abaixo).

| Modelo | Docs | hyperbots: caixas do VLM | hyperbots: VLM + OCR | hyperbots: OCR → LLM | WebPII: caixas do VLM | WebPII: VLM + OCR | WebPII: OCR → LLM |
|---|---|---|---|---|---|---|---|
| Gemini 4 Hydrogen | 50 | 84% | 82% | 80% | 72% | 60% | 90% |
| Claude Sonnet 5.5 | 25 | 68% | 88% | 84% | 65% | 45% | 75% |
| GPT-6.1 Sol | 20 | 90% | 80% | 80% | 100% | 53% | 94% |
| Gemini 3.8 Flash | 100 | 73% | 76% | 75% | 53% | 54% | 82% |
| Claude Haiku 5.5 | 100 | 47% | 83% | 80% | 28% | 46% | 65% |
| GPT-5.6 Terra | 100 | 44% | 80% | 81% | 29% | 42% | 66% |
| GPT-5.6 Luna | 100 | 14% | 74% | 71% | 8% | 36% | 53% |
| Qwen 3.8 27B (aberto) | 100 | 32% | 72% | 76% | 34% | 46% | 49% |
| Gemma 4 31B (aberto) | 100 | 0% | 74% | 75% | 7% | 21% | 32% |
| Gemma 4 26B-A4B (aberto) | 100 | 3% | 41% | 47% | 11% | 21% | 44% |
| Mistral Small 2603 (aberto) | 100 | 0% | 45% | 49% | 0% | 24% | 42% |
| Qwen3-VL 8B (aberto) | 100 | 34% | 77% | 76% | 31% | 42% | 44% |
| GLiNER-PII + regex | 100 | – | – | 54% | – | – | 22% |
| Presidio | 100 | 14% | – | – | 0% | – | – |

- **O quadro do conjunto sintético se repete.** No hyperbots, ler a imagem e ler o texto verdadeiro dão o mesmo F1 (0,92–0,95 nos dois casos); caixas do OCR levam os modelos maiores a 72–88%; caixas do próprio VLM só funcionam nos modelos de fronteira; Presidio e regex ficam perto de zero.
- **Em capturas de tela, OCR → LLM é claramente o melhor arranjo** (90–94% com Gemini 4 Hydrogen e GPT-6.1 Sol) e o híbrido é o pior (36–60% para os modelos proprietários). O motivo é o mesmo do scan ruim: o VLM devolve "255 Barbara Cove", a página mostra também "255 BARBARA COVE", e a segunda forma fica sem caixa quando o modelo não a lista em separado.
- **O prompt de caixas importa tanto quanto o modelo.** O prompt original pedia cada valor distinto uma única vez. Em páginas que repetem um valor (66% das do hyperbots), um modelo obediente desenha uma caixa só e deixa a segunda ocorrência à mostra: GPT-6.1 Sol redigia 25% das páginas do hyperbots e Gemini 4 Hydrogen 30%. Pedindo uma caixa por ocorrência, passam a 90% e 84%. O conjunto sintético não repete valores, então os números da seção 3.2 não mudam.
- **Amostras pequenas nos modelos de fronteira** (20 a 50 páginas): o intervalo do GPT-6.1 Sol no hyperbots é de 75% a 100%.

![Efeito do prompt de caixas em uma página que repete o nome](docs/figures/redaction_occurrences.jpg)

*GPT-6.1 Sol na mesma página do hyperbots. Com o prompt original, o nome repetido na linha de assinatura fica à mostra; pedindo uma caixa por ocorrência, a página sai completa.*

### 3.5 Abertos × proprietários, e um modelo local (QP4)

- **Na detecção, os melhores abertos empatam com os proprietários em páginas legíveis.** Gemma 4 31B e Qwen 3.8 27B ficam a até 0,012 de F1 dos modelos de fronteira, e o Gemma 31B resiste ao scan ruim (0,94) melhor que qualquer modelo da OpenAI.
- **Na redação, ficam atrás.** Com caixas do OCR em páginas limpas: 46–64% de páginas totalmente redigidas, contra 76–92% de Gemini, Claude Sonnet e GPT-6.1 Sol. A diferença vem de poucas menções perdidas por documento, principalmente `OTHER_ID` e, nos modelos menores, `FINANCIAL`.
- **As caixas dos modelos abertos não servem para redigir** (0–14% das páginas).
- **Rodar localmente não muda o resultado.** O Qwen3-VL 8B quantizado em 4 bits, em uma RTX 4060 Ti de 16 GB, repete o mesmo modelo servido por API:

| Qwen3-VL 8B | F1 texto | F1 imagem limpa | F1 scan ruim | Limpa: VLM + OCR, totalmente redigidos | Segundos por página |
|---|---|---|---|---|---|
| API (OpenRouter) | 0,959 | 0,959 | 0,867 | 46% | 13,2 |
| Local, 4 bits | 0,944 | 0,956 | 0,866 | 50% | 7,0 |

Só um modelo local foi medido, e é o mais fraco dos abertos. Os melhores abertos (Gemma 31B, Qwen 27B) não cabem em 16 GB; o Gemma 4 26B-A4B, que caberia, foi medido por API.

### 3.6 Verificação em português

O mesmo desenho, com 100 documentos em pt-BR (ficha, carta, recibo, receituário, conversa; CPF, RG, CEP, placa).

![Os cinco tipos de documento em português](docs/figures/data_portuguese.jpg)

![Referência em um documento em português](docs/figures/data_portuguese_ground_truth.jpg)

*CNPJ, SAC 0800, protocolo e data de emissão são os negativos difíceis: não são dados de pessoa natural.*

| Modelo | F1 imagem limpa, en | F1 imagem limpa, pt | F1 scan ruim, en | F1 scan ruim, pt | Limpa, VLM + OCR: en | Limpa, VLM + OCR: pt |
|---|---|---|---|---|---|---|
| Gemini 4 Hydrogen | 0,994 | 1,000 | 0,983 | 0,988 | 92% | 96% |
| Claude Sonnet 5.5 | 0,990 | 0,993 | 0,978 | 0,987 | 76% | 96% |
| GPT-6.1 Sol | 0,992 | 0,991 | 0,685 | 0,618 | 92% | 100% |
| Gemini 3.8 Flash | 0,985 | 0,991 | 0,970 | 0,963 | 79% | 90% |
| Claude Haiku 5.5 | 0,988 | 0,983 | 0,943 | 0,950 | 68% | 63% |
| GPT-5.6 Terra | 0,981 | 0,986 | 0,586 | 0,531 | 71% | 78% |
| Gemma 4 31B (aberto) | 0,985 | 0,971 | 0,944 | 0,915 | 55% | 51% |
| Qwen 3.8 27B (aberto) | 0,982 | 0,987 | 0,867 | 0,857 | 64% | 76% |

![Presidio, GLiNER e um VLM no mesmo documento em português](docs/figures/redaction_portuguese.jpg)

*A mesma ficha nos três sistemas (tarja preta = o que seria escondido; verde = menção coberta; vermelho = menção legível). O Presidio deixa CPF, RG, endereço, CEP, telefone e conta; o GLiNER + regex deixa passar o bairro e a cidade e cobre o número do banco, que não é PII; o Gemini com caixas do OCR cobre todas as menções.*

- **O quadro não muda em português.** F1 em imagem limpa a até 0,014 do inglês, ora para um lado, ora para o outro; a mesma separação no scan ruim; CPF e RG detectados tão bem quanto SSN. Em português os modelos de fronteira rodaram em 20 a 50 documentos.
- **Em documentos de identidade brasileiros reais (BID)**, com texto girado 90° e fundo de segurança, o melhor resultado é 72% dos cartões totalmente redigidos (Gemini Flash + caixas do OCR; 70% com as caixas do próprio Gemini 4 Hydrogen). O melhor arranjo de cada modelo aberto fica entre 32% e 60%, GLiNER + regex em 21% e Presidio em 0%, com recall de 0,06: ele não tem reconhecedor de CPF ou RG e o Tesseract não lê o texto girado. Nesse conjunto só as medidas de recall valem (seção 2.5), e os modelos da OpenAI não foram testados.

### 3.7 Custo e latência

Por 1.000 documentos em inglês, pelo preço de tabela de novembro de 2026. Nos modelos proprietários, ler a imagem custa de 1,4 a 2,9 vezes o que custa mandar o texto do OCR; pedir caixas custa ainda mais, porque a resposta é mais longa. A latência de API inclui a fila do provedor.

| Modelo | VLM lê a imagem (US$) | VLM lê e desenha caixas (US$) | OCR → LLM (US$) | Latência, imagem (s) |
|---|---|---|---|---|
| Gemini 4 Hydrogen | 7,69 | 10,66 | 5,58 | 5,8 |
| Claude Sonnet 5.5 | 8,77 | 9,97 | 4,00 | 2,5 |
| GPT-6.1 Sol | 6,97 | 9,35 | 2,41 | 3,8 |
| Gemini 3.8 Flash | 2,10 | 2,64 | 1,12 | 5,4 |
| Claude Haiku 5.5 | 0,44 | 0,73 | 0,21 | 1,9 |
| GPT-5.6 Terra | 7,64 | 13,11 | 3,26 | 2,5 |
| GPT-5.6 Luna | 0,96 | 2,42 | 0,42 | 4,0 |
| Qwen 3.8 27B | 1,63 | 3,52 | 1,19 | 3,9 |
| Gemma 4 31B | 0,15 | 0,22 | 0,16 | 3,2 |
| Gemma 4 26B-A4B | 0,10 | 0,14 | 0,11 | 2,1 |
| Mistral Small 2603 | 0,48 | 0,60 | 0,16 | 2,0 |
| Qwen3-VL 8B | 0,71 | 0,87 | 0,28 | 13,2 |
| Qwen3-VL 8B, local | eletricidade | eletricidade | eletricidade | 7,0 |

- **Os três modelos da OpenAI rodaram na cota gratuita diária**; os valores acima são tokens medidos × preço de tabela (GPT-6.1 Sol US$ 2 / 10 por milhão de tokens de entrada / saída, GPT-5.6 Terra 2 / 12, GPT-5.6 Luna 0,20 / 1,20). Pelo mesmo cálculo, todas as chamadas deste estudo a esses modelos custariam cerca de US$ 31 (Terra 22, Sol 5, Luna 3).
- **O GPT-5.6 Terra custa o mesmo que os modelos de fronteira** (US$ 7,64 por mil páginas lidas), mas redige no nível do Claude Haiku (US$ 0,44) e abaixo do Gemini Flash (US$ 2,10).
- **Melhor relação custo-resultado em páginas legíveis:** OCR → Gemini Flash (US$ 1,12 por mil páginas, 93% das páginas de scan leve totalmente redigidas) e, entre os proprietários de fronteira, OCR → GPT-6.1 Sol (US$ 2,41, 96%).

### 3.8 Limitações

- **O núcleo é sintético.** Cinco modelos de documento, fontes impressas, sem carimbo ou layout real. Dois dos três conjuntos externos também são sintéticos; o único com documentos fotografados de verdade (BID) é em português e tem anotação parcial. Faltam documentos reais em inglês com PII anotada: os candidatos (MIDV-2020, VISPR Redactions) não foram usados.
- **Amostras pequenas nos modelos de fronteira**: 50 documentos no conjunto sintético, 20 a 50 nos externos. Os intervalos estão em `outputs/results.csv` e na tabela T11 de `outputs/summary.md`.
- **Um prompt por braço, uma execução, temperatura 0.** A seção 3.4 mostra que uma frase do prompt de caixas muda o resultado de 25% para 90%; não medimos outras variações.
- **Um único OCR para localizar (RapidOCR).** Todo resultado "caixas do OCR" e "OCR → LLM" depende dele.
- **A métrica de página totalmente redigida é sensível à caixa.** A primeira versão do adaptador de OCR aproximava as caixas de palavra a partir das caixas de linha, e o híbrido parecia redigir 42% das páginas limpas em vez de 94% (Gemini 4 Hydrogen, português e inglês juntos). Nos conjuntos externos, as caixas de referência com margem produziam o mesmo efeito até serem encolhidas à tinta.
- **F1 de caixas não é informativo como definido.** Com as caixas verdadeiras ele fica em 0,79 mesmo para um modelo que acerta tudo, porque um endereço devolvido como uma única string vira uma caixa contra três de referência. Por isso as conclusões usam cobertura de área.
- **Modelos da OpenAI no scan ruim:** a queda foi medida, não explicada.
- **Taxonomias externas diferentes da nossa** rebaixam a precisão no hyperbots e no WebPII; ali, as medidas de recall e de redação são as comparáveis.
- **Fora do escopo até aqui:** PDF enviado como arquivo (`vlm_pdf`), ferramenta de nuvem (Google SDP, Textract + Comprehend), LayoutLMv3 ajustado.
- **Dados enviados a APIs:** apenas documentos com dados pessoais sintéticos. As chamadas à OpenAI usaram a cota gratuita do programa de compartilhamento de dados, e por isso não receberam as imagens do BID.

## 4. Como reproduzir

```bash
uv venv && uv pip install -e ".[ocr,data,report,baselines,dev]"
```

```bash
cp .env.example .env   # preencher OPENROUTER_API_KEY e, para os modelos GPT, OPENAI_API_KEY
```

Gerar os dados sintéticos (repetir com `--lang pt` para a verificação em português):

```bash
python -m piibench.synth.generate --lang en --n 100
```

Conjuntos externos: baixar conforme o cabeçalho de cada loader em [piibench/data/](piibench/data/) e converter:

```bash
python -m piibench.data.hyperbots && python -m piibench.data.webpii && python -m piibench.data.bid
```

OCR de todas as imagens e baselines sem LLM (não usa chave). O Presidio precisa do Tesseract com os idiomas `eng` e `por` e dos modelos `en_core_web_lg` e `pt_core_news_lg` do spaCy:

```bash
python scripts/ocr_all.py --datasets synth_en synth_pt hyperbots bid webpii
```

```bash
python scripts/main_study.py --baselines && python scripts/main_study.py --study external --baselines
```

Modelos, com teto de gasto por modelo definido em [scripts/main_study.py](scripts/main_study.py); as execuções são retomáveis:

```bash
python scripts/main_study.py --study main --models claude-haiku gemma-31b
```

```bash
python scripts/main_study.py --study external --models claude-haiku gemma-31b
```

Modelo local: com o Ollama servindo em `localhost:11434` e `OLLAMA_CONTEXT_LENGTH=16384`:

```bash
ollama pull qwen3-vl:8b-instruct && python scripts/main_study.py --study main_en --models local-qwen3vl-8b
```

Pontuar tudo e gerar as tabelas (sem custo):

```bash
python -m piibench.evaluate --grounding oracle ocr && python scripts/summarize.py
```

Ver a redação de alguns documentos (imagem redigida e sobreposição de auditoria):

```bash
python -m piibench.redact outputs/preds/synth_en__scan__vlm__claude-haiku.jsonl --n 5
```

Figuras do README e apresentação:

```bash
python scripts/make_figures.py && python scripts/make_slides.py
```

Testes sem dependências externas: `python3 tests/test_core.py`.

Revisão da literatura (reprodutível, só biblioteca padrão): `python3 review/harvest_arxiv.py && python3 review/screen.py`.

## 5. Estrutura

```
docs/            apresentação em HTML (scripts/make_slides.py) e figuras deste README (scripts/make_figures.py)
piibench/        código do benchmark (taxonomia, métricas, pipelines, baselines, cliente, gerador sintético, loaders)
configs/         registro de modelos (API e locais)
scripts/         estudos com teto de gasto, OCR em lote, tabelas de resumo, figuras
review/          protocolo, strings de busca, triagem e síntese da revisão
tests/           testes das partes puras
data/, outputs/  gerados; no git ficam só outputs/results.csv e outputs/summary.md
```

## Referências

Ver [review/REVIEW.md](review/REVIEW.md).
