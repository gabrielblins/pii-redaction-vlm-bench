# Revisão sistemática: VLMs para detecção e redação de PII em entradas visuais

Última atualização: 2026-11-27. Revisor único, triagem assistida por LLM — ver limitações na seção 6.

## 1. Protocolo

**Pergunta da revisão.** O que se sabe sobre a capacidade de modelos de visão-linguagem (VLMs/MLLMs) de detectar, localizar e redigir dados pessoais (PII) em imagens, capturas de tela, fotos de documentos e PDFs digitalizados, e como isso se compara a pipelines OCR+NER e à redação de texto puro?

**Fontes.** (i) arXiv, via API, com strings versionadas em [harvest_arxiv.py](harvest_arxiv.py); (ii) busca manual complementar na web (ACL Anthology, páginas de editoras, Crossref, OpenAlex, Europe PMC), com registro de cada string usada (seção 7).

**Período.** Submissões de 2022-01-01 a 2026-11-27 na busca automática. Trabalhos clássicos anteriores (2017–2021) entram só como contexto, pela busca manual.

**Critérios de inclusão.**
- **C1 (núcleo):** VLM/MLLM usado para detectar, localizar ou redigir PII em entrada visual; ou sistema que redige a imagem antes de um VLM vê-la.
- **C2 (contexto):** benchmarks de consciência de privacidade ou de vazamento de PII de VLMs sobre entrada visual.
- **C3 (baselines):** redação de PII em imagens de documentos ou imagens médicas sem VLM.

**Critérios de exclusão.**
- **E1:** privacidade *do modelo* (unlearning, inferência de pertinência, aprendizado federado, privacidade diferencial, mitigação interna ao modelo).
- **E2:** somente texto (tratado à parte como braço de referência textual).
- **E3:** não trata de proteção de PII/privacidade visual (coincidência de palavras-chave).
- **E4:** outra modalidade, aplicação ou abordagem (vídeo-analítica, AR, comunicações, 3D, áudio, perturbações adversariais sem detecção/redação).

**Triagem.** Estágio 1 automático por palavras-chave em título+resumo; estágio 2 manual por título+resumo. Regras e todas as decisões estão em [screen.py](screen.py), que regenera `data/screening.csv` e `data/prisma_counts.json`.

## 2. Strings de busca (arXiv, campos `abs:`/`ti:`)

| ID | Intenção | Registros |
|---|---|---|
| Q1 | termos de PII/redação × termos de VLM | 263 |
| Q2 | "privacy/private/PII" no título × VLM × termos visuais | 80 |
| Q3 | termos de PII/redação × imagem de documento/OCR/DICOM | 64 |
| Q4 | termo de PII no título × LLM (referência textual) | 153 |
| Q5 | screenshot/GUI × privacy/PII × VLM ou LLM | 41 |

Strings completas e data/hora de execução: `data/search_log.json`.

## 3. Fluxo (estilo PRISMA)

| Etapa | n |
|---|---|
| Registros recuperados (5 consultas) | 601 |
| Únicos após deduplicação | 541 |
| Excluídos no estágio 1 (automático) | 405 |
| Triados no estágio 2 (título+resumo) | 136 |
| Excluídos no estágio 2 | 76 (E1 33 · E2 10 · E3 7 · E4 26) |
| **Incluídos pela busca automática** | **60** (C1 16 · C2 29 · C3 15) |
| Acrescentados pela busca manual (fora do arXiv, anteriores a 2022, ou não capturados pelas strings) | ver seção 4 |

**Verificação de sensibilidade.** Uma busca manual independente verificou 33 trabalhos relevantes indexados no arXiv a partir de 2022. As cinco consultas recuperaram 27 deles (82%). Os seis não recuperados: 2511.02014, 2406.07057, 2602.05023, 2601.08235, 2407.18243, 2601.18842. A primeira versão do filtro do estágio 1 descartava 7 dos 27 recuperados; a regra foi alargada e hoje descarta 3, recuperados manualmente (`RESCUED` em `screen.py`).

## 4. Trabalhos-chave

Os números abaixo vêm dos resumos, exceto os marcados com †, lidos no texto completo em HTML por um modelo auxiliar — **conferir no PDF antes de citar**.

### 4.1 Os mais próximos deste trabalho

| Trabalho | Ano / veículo | O que faz | Resultado principal | Diferença para o nosso |
|---|---|---|---|---|
| **LeakageBench**† — Vijaya Kumar et al., [arXiv:2609.02207](https://arxiv.org/abs/2609.02207) | 2026, arXiv | 500 páginas reais (inglês/EUA), 11.954 caixas de PII; compara OCR+NER (Presidio, GLiNER, Comprehend, Google DLP…) com VLMs sem OCR (Qwen3-VL-32B, InternVL3-38B, GPT-5.4/5.5) | VLMs zero-shot localizam pior (F1loc 0,01–0,09 em IoU ≥ 0,75) que OCR+NER (0,08–0,30); ≥ 97% das páginas ainda vazam um identificador crítico | sem teto de texto verdadeiro, sem scans degradados/fotos pareados, sem português; dados ainda não públicos |
| **VisShield / OPTIC**† — Chen et al., [Findings of ACL 2025](https://aclanthology.org/2025.findings-acl.236) | 2025 | Kosmos-2.5 ajustado para emitir caixas de texto sensível; dataset sintético OPTIC | F1 de nome 0,97 / IoU 0,91 contra 0,70 / 0,67 de OCR+LLM; cai para ~0,70 em dados reais | modelo ajustado, não zero-shot; texto renderizado sobre imagens naturais |
| **Lee et al.**, [Radiology 315(3)](https://doi.org/10.1148/radiol.243664) | 2025 | GPT-4o, Gemini 1.5 Pro, Claude 3 Haiku, Llama 3.2 Vision em PHI "queimado" em imagens médicas; compara entrada-imagem com entrada-texto-do-Tesseract | entrada direta em imagem supera texto do Tesseract para GPT-4o e Gemini; GPT-4o cobriu 81,1% de 375 itens | domínio médico; sem métricas de caixa |
| **WebPII**† — Zhao, [arXiv:2603.17357](https://arxiv.org/abs/2603.17357) | 2026, workshop ICLR | 44.865 capturas sintéticas de e-commerce, 993 mil caixas | detector treinado atinge 0,753 mAP@50 contra 0,183 de OCR+Presidio | não avalia VLMs zero-shot com grounding |
| **GUIGuard-Bench**† — Wang et al., [arXiv:2601.18842](https://arxiv.org/abs/2601.18842) | 2026, NeurIPS (pôster) | capturas Android/PC em 6 idiomas (sem português); 8 VLMs de API | detecção binária 89% / 63%, mas correspondência estrita 8,8% / 0,6% | capturas de tela de agentes; sem documentos |
| **Truong et al.**† — [arXiv:2511.02014](https://arxiv.org/abs/2511.02014) | 2025 | GPT-4o, Gemini 2.5 Flash, Qwen2.5-VL 7B contra EasyOCR em PHI em imagens médicas | OCR dos LMMs é muito melhor (WER 0,03–0,05 contra 0,29), mas isso não melhora de forma consistente a detecção de PHI; localização por LMM "permanece um desafio" | domínio médico |

### 4.2 O que está estabelecido

- **Consciência de privacidade em nível de imagem é bem coberta e mediana.** PrivBench ([2405.17423](https://arxiv.org/abs/2405.17423)), Multi-PA ([2412.19496](https://arxiv.org/abs/2412.19496)), MultiTrust ([2406.07057](https://arxiv.org/abs/2406.07057)) e outros mostram VLMs zero-shot moderados e inconsistentes; classificadores pequenos dedicados ainda vencem. Nenhum mede localização.
- **Vazamento e inferência são bem documentados.** VLMs leem, inferem e propagam PII a partir de imagens: VIP ([2404.10618](https://arxiv.org/abs/2404.10618)), DoxBench ([2504.19373](https://arxiv.org/abs/2504.19373)), MultiPriv ([2511.16940](https://arxiv.org/abs/2511.16940)), PII-VisBench ([2601.05739](https://arxiv.org/abs/2601.05739)), VisualLeakBench ([2603.13385](https://arxiv.org/abs/2603.13385)), PriMobiBench ([2609.13873](https://arxiv.org/abs/2609.13873)). Quase toda essa literatura trata o VLM como **ameaça**, não como ferramenta de redação.
- **Localização é o elo fraco.** LeakageBench, GUIGuard-Bench, Truong et al. e BIV-Priv-Seg ([2407.18243](https://arxiv.org/abs/2407.18243)) convergem: o VLM sabe *que* há PII, mas não sabe dizer *onde* com precisão. Detectores treinados vão bem melhor, mas só dentro do domínio e em dados sintéticos.
- **Capturas de tela e agentes de GUI são a área que mais cresce (2025–2026).** Padrão comum: detecção local → máscara ou marcador → VLM na nuvem. O compromisso relatado é privacidade × utilidade do agente, não acurácia de redação.
- **Antecedentes pré-VLM:** VISPR ([1703.10660](https://arxiv.org/abs/1703.10660)), redação por segmentação ([1712.01066](https://arxiv.org/abs/1712.01066)), VizWiz-Priv (CVPR 2019), BIV-Priv (CHI 2023), DIPA2 (IMWUT 2023).

### 4.3 Lacunas que este trabalho ataca

1. **Comparação pareada entre modalidades.** Não encontramos estudo que passe os mesmos documentos por redator de texto sobre texto verdadeiro, OCR+NER e VLM sobre pixels, com métricas comuns. Há evidências parciais e em direções diferentes (Lee et al.: imagem > texto de OCR; Truong et al.: OCR melhor não implica detecção melhor).
2. **Português / Brasil.** Nenhum recurso visual de PII em português foi encontrado, em buscas em inglês e em português.
3. **Robustez à degradação controlada** (scan leve × scan ruim × foto) sobre o mesmo conteúdo.
4. **Híbrido "VLM diz o quê, OCR diz onde".** A literatura compara VLM ponta a ponta com OCR+NER, mas a decomposição reconhecimento × localização quase não é medida.
5. **Métricas não padronizadas.** MCC/F1 em nível de imagem, taxas de recusa e de sucesso de ataque, mAP@50, F1 de caixa em IoU 0,5 / 0,6 / 0,75, vazamento por página. Relatamos juntos: F1 por entidade, F1 de caixa em IoU declarado e vazamento por documento.
6. **Não há revisão dedicada.** As revisões encontradas cobrem privacidade visual pré-LVLM, segurança geral de MLLMs ou confiança em agentes de GUI.

### 4.4 Baselines, ferramentas e metodologia de avaliação

Itens marcados [M] tiveram só os metadados confirmados (Crossref/OpenAlex); os demais tiveram resumo, página ou repositório abertos.

**Redação em imagens de documentos — pouco medida e não resolvida.**
- LeakageBench (acima) é o único benchmark dedicado: melhor F1 de localização 0,304 (Comprehend sobre OCR do Textract); melhor VLM 0,249 (GPT-5.5 com Code Interpreter); vazamento crítico por página ≥ 0,968 em todos os sistemas. Modelos tipo LayoutLM ficaram explicitamente de fora.
- Eberhardinger et al., [arXiv:2501.07334](https://arxiv.org/abs/2501.07334): anonimização de documentos digitalizados para uso policial com detectores (rostos, texto, carimbos) e um documento de referência redigido à mão; mHIoU 0,741 contra 0,486 só com detecção automática. Dados privados.
- Young, [arXiv:2511.18272](https://arxiv.org/abs/2511.18272): mascarar tokens visuais no DeepSeek-OCR reduz PHI em no máximo 42,9% — nomes, datas e endereços somem, mas prontuário, SSN, e-mail e conta vazam por inteiro.
- Larson et al., [EMNLP 2024](https://aclanthology.org/2024.emnlp-main.1198/): inspeção manual achou milhares de SSNs, datas de nascimento e endereços em conjuntos padrão de document AI derivados do IIT-CDIP (inclusive RVL-CDIP).
- Hamdi et al., [NLE 2022](https://doi.org/10.1017/s1351324922000110) [M]: efeito de erros de OCR sobre NER — base do argumento de propagação de erro.
- Lacuna: nenhum estudo revisado por pares ajustando LayoutLMv3, LiLT, Donut ou UDOP para redação de PII em documentos digitalizados; e, entre os OCR-VLMs abertos (GOT-OCR, olmOCR, PaddleOCR-VL, Granite-Docling), só o DeepSeek-OCR tem estudo de privacidade.

**PHI "queimado" em imagens médicas.** MIDI-B ([arXiv:2507.23608](https://arxiv.org/abs/2507.23608)): 10 equipes, 97,91%–99,93% de ações corretas — mas é majoritariamente cabeçalho DICOM e regras. Truong et al. ([arXiv:2501.09552](https://arxiv.org/abs/2501.09552)): YOLOv11 + EasyOCR + GPT-4o atinge precisão/revocação por instância de 0,987/0,981, contra 0,300/0,302 do Presidio; GPT-4o ponta a ponta não devolve coordenadas.

**Referência textual (o problema maduro).**
- TAB, [arXiv:2202.00443](https://arxiv.org/abs/2202.00443): Presidio padrão tem revocação de identificadores diretos de 0,460, contra 0,940 de um NER RoBERTa genérico.
- PRvL, [arXiv:2508.05545](https://arxiv.org/abs/2508.05545): LLMs abertos ajustados por instrução chegam a ~0,99 e generalizam entre idiomas, onde BERT-NER cai para 0,72.
- Ji et al., [arXiv:2501.09765](https://arxiv.org/abs/2501.09765): GPT-4o-mini ajustado tem revocação 0,9589 no CRAPII (o conjunto da competição do Kaggle), com ~3× a precisão e um décimo do custo do Azure AI Language.
- REDACT, [arXiv:2606.19881](https://arxiv.org/abs/2606.19881): 25 idiomas; revocação do Presidio em categorias de alta sensibilidade é 0,07.
- Kocaman et al., [arXiv:2503.20794](https://arxiv.org/abs/2503.20794): em texto clínico, GPT-4o zero-shot (79% F1) fica atrás de sistemas especializados (96%) — os autores são o fornecedor do sistema vencedor.
- Staab et al., [ICLR 2025](https://arxiv.org/abs/2402.13846); RAT-Bench ([arXiv:2602.12806](https://arxiv.org/abs/2602.12806)); SPIA ([ACL 2026](https://aclanthology.org/2026.acl-long.778/)): métricas de span superestimam a proteção — com mais de 90% dos spans mascarados, a proteção no nível do sujeito pode cair a 33%.

**Português / LGPD — pouco e só texto.**
- AnonyMed-BR, [Frontiers in Public Health 2026](https://doi.org/10.3389/fpubh.2025.1717303): prontuários em pt-BR; BERTimbau-leNER F1 0,927 contra 0,920 do GPT-4o.
- Anselmo & Ribas, BRACIS 2024: pseudonimização de textos jurídicos; F1 0,86; CPF com revocação 100%; endereço com F1 de apenas 0,377.
- de Almeida et al., [KDMiLe 2026](https://sol.sbc.org.br/index.php/kdmile/article/view/44984): boletins de ocorrência; qwen3:8b local via Ollama tem "revocação de segurança" 0,966; vazamento concentrado em quase-identificadores de localização.
- BID ([SIBGRAPI 2020](https://doi.org/10.5753/sibgrapi.est.2020.12997)) e NBID (SIBGRAPI 2023 [M]): documentos de identidade brasileiros sintéticos. Mattos et al. ([SEMISH 2025](https://doi.org/10.5753/semish.2025.7349)) é o único trabalho achado comparando OCR clássico com GPT em campos de CNH.
- Nada foi encontrado sobre redação de **imagens** de documentos brasileiros.

**Ferramentas (baselines) e suas limitações documentadas.**

| Ferramenta | Limitação relevante |
|---|---|
| [Presidio Image Redactor](https://github.com/microsoft/presidio/blob/main/docs/image-redactor/index.md) | a própria documentação diz "beta, não pronto para produção"; sem caminho para PDF; sem reconhecedores brasileiros (CPF/CNPJ) |
| [Google Sensitive Data Protection](https://docs.cloud.google.com/sensitive-data-protection/docs/concepts-image-redaction) | devolve caixas e imagem redigida para bmp/gif/jpeg/png; redação não suportada para TIFF nem PDF |
| [Amazon Comprehend PII](https://docs.aws.amazon.com/ai/responsible-ai/comprehend-detectpii/overview.html) | só texto (precisa de Textract); tipos por país apenas para EUA/Reino Unido/Canadá/Índia — sem CPF |
| [Azure AI Language (PII em documentos)](https://learn.microsoft.com/en-us/azure/ai-services/language-service/personally-identifiable-information/document-based-pii-overview) | páginas da Microsoft se contradizem sobre PDFs totalmente digitalizados; testar antes de confiar |
| [OpenAI Privacy Filter](https://github.com/openai/privacy-filter) | Apache-2.0, classificador de tokens; principalmente inglês |
| [doc_redaction](https://github.com/seanpedrick-case/doc_redaction) | AGPL; o README avisa que "não é 100% preciso" e exige revisão humana |

**Um alerta de engenharia.** Bland et al. ([arXiv:2206.02285](https://arxiv.org/abs/2206.02285)) recuperam nomes de PDFs redigidos a partir da posição dos glifos, mesmo com o texto removido sob a caixa. Qualquer saída em PDF deve ser rasterizada.

### 4.5 Metodologia de avaliação: o que adotamos e de onde vem

| Métrica | Origem | No nosso código |
|---|---|---|
| P/R/F1 por entidade, estrito (tipo certo) e agnóstico a tipo | i2b2 2014 (Stubbs et al. [M]); "Span-Correct × Label-Exact" no PRvL; F1_loc × F1_type no LeakageBench | `det_*` e `det_typed_*` |
| Casamento por valor normalizado para entrada em imagem (não há offsets de caractere) | Young 2025 | `match_values` |
| Vazamento (fração de PII não coberta) | SPriV (PRvL); ER_di/ER_qi (TAB) | `leak_rate` |
| Vazamento por documento | DocLeak (LeakageBench) | `1 − doc_fully_redacted` |
| Excesso de redação / utilidade | precisão ponderada (TAB); retenção de texto (de Almeida et al.) | `over_redaction` |
| F1 de caixas em IoU fixo | LeakageBench (0,75), VisShield (0,5), WebPII (mAP@50) | `box_f1` (0,5; falta relatar também 0,75) |
| Cobertura de máscara (caixa conta como redigida se ≥ 90% da área coberta) | proposta nossa — o LeakageBench admite que IoU "não mede cobertura de pixels" e não define excesso de redação | `mention_redaction_recall` |
| **Ainda não implementado:** re-OCR da imagem redigida; CER/WER do OCR como covariável; intervalos de confiança por bootstrap; passe de atacante LLM (re-identificação) | LeakageBench; Truong et al.; de Almeida et al.; Staab et al. | — |

## 5. Divergências a resolver antes de citar

- DoxBench: 11 modelos no resumo da v5, 13–14 em versões anteriores.
- GUIGuard-Bench: 630 trajetórias / 13.830 capturas (v1) → 241 / 4.080 (v3).
- OPTIC: o artigo fala em 50M de amostras, mas descreve a geração de 20 mil imagens.
- VisualLeakBench: dois artigos diferentes no arXiv com o mesmo nome (2603.13385 e 2606.07595).
- WebPII é artigo de workshop, não da trilha principal do ICLR.

## 6. Limitações desta revisão

- Um único revisor; decisões do estágio 2 tomadas por título+resumo, com apoio de LLM. Não houve dupla triagem nem leitura integral de todos os incluídos.
- Só o arXiv foi consultado de forma automática e reprodutível. Google Scholar, Semantic Scholar, IEEE Xplore e ACM DL não foram consultados sistematicamente (a API anônima do OpenAlex estava com limite de taxa no dia da coleta).
- Sensibilidade medida de 82% contra um conjunto conhecido pequeno (33 itens); as strings perdem trabalhos cujo resumo não usa os termos de VLM listados.

## 7. Registro da busca manual

Três levantamentos manuais em 2026-11-27, com mecanismo de busca geral na web e verificação por API do arXiv, Crossref, OpenAlex, Europe PMC e páginas de editoras. Google Scholar não foi consultado; a API do Semantic Scholar devolveu HTTP 429 em todas as tentativas.

| Levantamento | Strings usadas | Itens verificados |
|---|---|---|
| VLMs e privacidade visual | 48 | 45 tabulados + ~25 verificados fora da tabela |
| Imagens de documentos, OCR, baselines, português, métricas | 41 | 45 tabulados + ~30 verificados fora da tabela |
| Conjuntos de dados | — (APIs do HF, Kaggle, GitHub, Zenodo) | ver [DATASETS.md](DATASETS.md) |

Resultados nulos que valem registro: nenhuma revisão sistemática sobre redação multimodal de PII com VLMs; nenhum trabalho sobre VLMs redigindo documentos brasileiros (buscas em inglês e português); nenhum Florence-2/PaliGemma ajustado para PII; nenhuma avaliação zero-shot de grounding de VLM em RG/CNH/passaporte.

As strings completas e as contagens por string estão nos relatórios dos levantamentos; ainda não foram transcritas para um arquivo em `data/`.
