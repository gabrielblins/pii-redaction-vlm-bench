# Conjuntos de dados

Levantamento de 2026-11-27 em Hugging Face, Kaggle, GitHub, Zenodo, TCIA e páginas de projeto. Cada item abaixo teve a página aberta (existência, tamanho, licença, formato); valores marcados com † vêm do artigo, não da página. **Nada foi baixado ainda.**

**Resumo.** Toda modalidade tem ao menos um conjunto baixável hoje sem aprovação, mas só três trazem caixas de PII *tipadas* prontas: `hyperbots-inc/synthetic-pii-redaction` (documentos), `WebPII/webpii` (capturas de tela) e MIDV-2020 (documentos de identidade). A âncora brasileira é o BID (RG/CPF/CNH), com caixas por linha e transcrição, mas sem tipo de campo. PDFs digitalizados e capturas de conversa/e-mail com caixas **não existem publicamente** — por isso o conjunto sintético pareado deste trabalho.

## 1. Seleção para os experimentos

| # | Papel | Conjunto | Licença | Tamanho | Como baixar | Amostra | O que falta fazer |
|---|---|---|---|---|---|---|---|
| 0 | **Núcleo pareado** (texto / limpo / scan / scan ruim / foto), pt-BR e en | sintético próprio (`piibench.synth`) | nossa | gerado | `python -m piibench.synth.generate` | 100–200 por idioma | — |
| 1 | Documentos com caixas tipadas (validação externa do sintético) | `hyperbots-inc/synthetic-pii-redaction` | CC BY 4.0 | 15 MB | `hf download hyperbots-inc/synthetic-pii-redaction --repo-type dataset` | todas as 100 páginas | loader; mapear 9 rótulos |
| 2 | **Documentos de identidade brasileiros** | BID (amostra) | não declarada | 68 MB | `gdown 144EqqmMtCziua9iYo-3afUEvZrJVxUXU` | ~250, balanceado nas 8 classes | atribuir tipo de PII às linhas (regex de CPF/data + adjacência rótulo→valor, ou passe manual); arquivos em Latin-1 |
| 3 | Identidade com campos tipados, scan × foto do mesmo documento | MIDV-2020 | CC BY-SA 2.5 | 1,15 GB (scan) + 4,0 GB (foto) | `ftp://smartengines.com/midv-2020/dataset/{scan_upright,photo}.tar` | 20–30 por tipo, os mesmos nas duas condições | loader; confirmar esquema das caixas |
| 4 | Capturas de tela | `WebPII/webpii`, split de teste | Apache-2.0 | 2 de 14 shards (~1 GB) | `hf download WebPII/webpii --repo-type dataset --include "data/test-*"` | 300–500, estratificado por tipo de página | loader; mapear chaves `PII_*` |
| 5 | Imagens naturais | VISPR Redactions, split val | CC BY-NC 4.0 | 3,16 GB + 30 MB | `https://datasets.d2.mpi-inf.mpg.de/orekondy18cvpr/v1/...` | 300 com atributo textual | loader de máscaras; contém rostos e documentos reais |
| 6 | Texto, inglês (braço de referência) | `nvidia/Nemotron-PII` | CC BY 4.0 | 0,31 GB | `hf download nvidia/Nemotron-PII --repo-type dataset` | 300–500 do teste, por `document_type` | loader |
| 7 | Texto, pt-BR (braço de referência) | `ai-safety-brazil/pii-br-synthetic` | CC BY 4.0 | 6 MB | `hf download ai-safety-brazil/pii-br-synthetic --repo-type dataset` | 300 positivos do teste | loader; texto muito "de molde" (o próprio card avisa) |

**Ordem sugerida.** 0 → 1 → 2 → 4, e só depois 3 e 5 (são os maiores e os que exigem mais trabalho de loader). 6 e 7 são baratos e podem entrar a qualquer momento.

**Opcional:** XFUND-pt (199 formulários reais em português, 120 MB, CC BY-NC-SA) — sem tipos de PII; exigiria rotulagem manual.

## 2. Cuidados

- **Licenças ai4privacy 200k/300k/400k:** acadêmica, não comercial, e **proíbem obras derivadas sem permissão escrita** — renderizar esse texto em imagens e publicar seria derivado. Não usar como fonte de renderização. As versões "open" (500k, 1m) estão marcadas CC BY 4.0, mas o arquivo de licença da 500k não pôde ser lido.
- **BID não declara licença.** Usar para avaliação é razoável; antes de redistribuir qualquer imagem, perguntar aos autores.
- **MIDV-500:** a raiz do FTP contém arquivos alheios com cara de malware (`Photo.scr`, `info.zip`). Baixar só de `dataset/` — ou, melhor, usar apenas o MIDV-2020.
- **VizWiz-Priv:** o conteúdo privado foi *removido* das imagens (preenchido com cor média ou conteúdo falso). Serve para localização de região, não para transcrição.
- **Kaggle** exige conta e token de API (`~/.kaggle/kaggle.json`). Nenhum item da seleção depende disso.
- **Roboflow Universe** bloqueou acesso automatizado; há projetos de detecção de PII lá que só dá para avaliar no navegador.
- A confirmar antes de publicar resultados: licença do FUNSD, do Kleister e do BID.

## 3. Outros conjuntos verificados (não selecionados)

**Texto.** `ai4privacy/pii-masking-openpii-1m` (23 idiomas, 43.819 linhas em pt; 4,6 GB) · `gretelai/synthetic_pii_finance_multilingual` (Apache-2.0) · TAB — Text Anonymization Benchmark (1.268 decisões da CEDH, MIT) · `TonicAI/Privacy-Bench` (e-mails, CC BY 4.0 — boa fonte para renderizar capturas de e-mail) · `RedactionBench/RedactionBench` (200 documentos, só texto) · LeNER-Br (NER jurídico, não PII) · Kaggle "PII Data Detection" (The Learning Agency Lab; exige login e aceite das regras) e conjuntos externos da comunidade (Apache-2.0 / CC BY 4.0).

**Documentos.** FATURA (10 mil faturas sintéticas, caixas por bloco, CC BY 4.0) · SROIE (recibos; PII de empresa) · FUNSD e XFUND (formulários reais, sem tipo de PII) · Kleister-NDA/Charity (sem caixas) · Kaggle `devp1866/noisy-medical-document-images-ocr` (1.000 scans degradados, chave-valor, sem caixas) · CORD (sem PII; controle negativo) · DocILE e PFL-DocVQA (exigem cadastro/aprovação).

**Identidade.** IDNet (sintético, 125 GB; baixar um país só) · DocXPand-25k (18,3 GB em 12 partes) · passaportes sintéticos dos EUA (17–27 GB).

**Imagens naturais / benchmarks de VLM.** VISPR (22 mil fotos, rótulos por imagem) · VizWiz-Priv · Multi-P2A · MLLMU-Bench · `xaddh/multimodal-privacy`.

**Médico.** Pseudo-PHI-DICOM-Data (TCIA, 1,24 GB; PHI em cabeçalhos — caixas em pixel não confirmadas) · MIDI-B (71 GB).

## 4. Pistas não verificadas

`daniyel222/pii_redaction_unified` (HF, 7,1 GB, CC BY 4.0, com acesso manual) · LeakageBench (dados prometidos sob acordo de uso, sem link) · BIV-Priv-Seg e DIPA2 (páginas fora do ar) · PrivBench (repositório com acesso manual, 624 GB, sem card) · VPD-100K · SIDTD (servidor recusou conexão) · `sc0v1n0/electronic-tax-document` (Kaggle, imagens de OCR em português, CC0).
