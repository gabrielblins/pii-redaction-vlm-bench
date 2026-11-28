### T1. Detecção: F1 por valor

| Modelo | Docs | Texto | Imagem limpa | Scan leve | Foto | Scan ruim | OCR→LLM, scan leve | OCR→LLM, scan ruim |
|---|---|---|---|---|---|---|---|---|
| Gemini 4 Hydrogen | 50 | 0.996 | 0.994 | 0.993 | 0.994 | 0.983 | 0.993 | 0.841 |
| Claude Sonnet 5.5 | 50 | 0.989 | 0.990 | 0.993 | 0.995 | 0.978 | 0.990 | 0.831 |
| GPT-6.1 Sol | 50 | 0.988 | 0.992 | 0.990 | 0.990 | 0.685 | 0.992 | 0.835 |
| Gemini 3.8 Flash | 100 | 0.994 | 0.985 | 0.987 | 0.988 | 0.970 | 0.988 | 0.845 |
| Claude Haiku 5.5 | 100 | 0.986 | 0.988 | 0.988 | 0.984 | 0.943 | 0.983 | 0.847 |
| GPT-5.6 Terra | 100 | 0.988 | 0.981 | 0.979 | 0.982 | 0.586 | 0.983 | 0.846 |
| GPT-5.6 Luna | 100 | 0.985 | 0.979 | 0.978 | 0.979 | 0.522 | 0.983 | 0.836 |
| Qwen 3.8 27B (aberto) | 100 | 0.988 | 0.982 | 0.983 | 0.982 | 0.867 | 0.982 | 0.830 |
| Gemma 4 31B (aberto) | 100 | 0.990 | 0.985 | 0.985 | 0.983 | 0.944 | 0.986 | 0.838 |
| Gemma 4 26B-A4B (aberto) | 100 | 0.989 | 0.962 | 0.968 | 0.956 | 0.902 | 0.985 | 0.830 |
| Mistral Small 2603 (aberto) | 100 | 0.981 | 0.975 | 0.974 | 0.971 | 0.813 | 0.977 | 0.792 |
| Qwen3-VL 8B (aberto) | 100 | 0.959 | 0.959 | 0.960 | 0.959 | 0.867 | 0.950 | 0.775 |

### T2. Redação: documentos totalmente redigidos

| Modelo | Docs | Limpa: caixas do VLM | Limpa: VLM + caixas do OCR | Limpa: VLM + caixas verdadeiras | Scan leve: caixas do VLM | Scan leve: VLM + caixas do OCR | Scan leve: OCR→LLM | Foto: VLM + caixas do OCR | Scan ruim: VLM + caixas do OCR | Scan ruim: OCR→LLM | Scan ruim: VLM + caixas verdadeiras |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Gemini 4 Hydrogen | 50 | 60% | 92% | 100% | 60% | 96% | 96% | 98% | 40% | 64% | 84% |
| Claude Sonnet 5.5 | 50 | 52% | 76% | 84% | 62% | 82% | 80% | 88% | 40% | 48% | 78% |
| GPT-6.1 Sol | 50 | 86% | 92% | 100% | 80% | 94% | 96% | 90% | 4% | 62% | 18% |
| Gemini 3.8 Flash | 100 | 61% | 79% | 86% | 58% | 81% | 93% | 88% | 38% | 59% | 78% |
| Claude Haiku 5.5 | 100 | 23% | 68% | 75% | 24% | 74% | 66% | 74% | 34% | 55% | 65% |
| GPT-5.6 Terra | 100 | 7% | 71% | 77% | 2% | 70% | 71% | 76% | 2% | 51% | 5% |
| GPT-5.6 Luna | 100 | 6% | 58% | 65% | 0% | 60% | 66% | 66% | 1% | 48% | 3% |
| Qwen 3.8 27B (aberto) | 100 | 10% | 64% | 70% | 6% | 65% | 51% | 65% | 21% | 41% | 45% |
| Gemma 4 31B (aberto) | 100 | 0% | 55% | 62% | 0% | 63% | 54% | 67% | 29% | 40% | 61% |
| Gemma 4 26B-A4B (aberto) | 100 | 0% | 54% | 60% | 1% | 58% | 59% | 60% | 27% | 39% | 47% |
| Mistral Small 2603 (aberto) | 100 | 0% | 49% | 55% | 0% | 50% | 53% | 54% | 13% | 32% | 27% |
| Qwen3-VL 8B (aberto) | 100 | 14% | 46% | 52% | 10% | 48% | 55% | 54% | 20% | 34% | 40% |

### T2. Redação: área de PII vazada

| Modelo | Docs | Limpa: caixas do VLM | Limpa: VLM + caixas do OCR | Limpa: VLM + caixas verdadeiras | Scan leve: caixas do VLM | Scan leve: VLM + caixas do OCR | Scan leve: OCR→LLM | Foto: VLM + caixas do OCR | Scan ruim: VLM + caixas do OCR | Scan ruim: OCR→LLM | Scan ruim: VLM + caixas verdadeiras |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Gemini 4 Hydrogen | 50 | 2.5% | 3.1% | 0.0% | 3.2% | 1.7% | 1.7% | 0.9% | 11.3% | 3.8% | 0.6% |
| Claude Sonnet 5.5 | 50 | 3.0% | 4.1% | 1.0% | 2.6% | 2.6% | 2.7% | 1.4% | 10.5% | 5.8% | 0.8% |
| GPT-6.1 Sol | 50 | 0.5% | 3.1% | 0.0% | 1.4% | 1.8% | 1.7% | 1.3% | 28.1% | 3.2% | 17.9% |
| Gemini 3.8 Flash | 100 | 9.6% | 3.0% | 0.8% | 23.7% | 2.5% | 1.9% | 1.3% | 10.1% | 3.7% | 1.2% |
| Claude Haiku 5.5 | 100 | 17.2% | 3.9% | 1.7% | 21.7% | 3.1% | 3.4% | 2.5% | 11.2% | 4.7% | 3.2% |
| GPT-5.6 Terra | 100 | 8.5% | 3.7% | 1.3% | 10.8% | 3.2% | 3.0% | 2.0% | 36.1% | 4.7% | 30.6% |
| GPT-5.6 Luna | 100 | 10.0% | 5.7% | 3.5% | 20.3% | 4.7% | 3.7% | 3.8% | 41.0% | 4.7% | 36.7% |
| Qwen 3.8 27B (aberto) | 100 | 31.3% | 4.3% | 2.0% | 31.5% | 3.8% | 5.3% | 2.9% | 15.8% | 6.3% | 7.0% |
| Gemma 4 31B (aberto) | 100 | 33.7% | 4.6% | 2.3% | 41.4% | 3.9% | 4.0% | 2.4% | 11.2% | 5.8% | 2.5% |
| Gemma 4 26B-A4B (aberto) | 100 | 48.8% | 5.3% | 3.1% | 54.5% | 4.4% | 4.5% | 3.5% | 12.8% | 7.6% | 4.5% |
| Mistral Small 2603 (aberto) | 100 | 84.0% | 5.8% | 3.4% | 86.1% | 5.1% | 3.9% | 4.2% | 18.2% | 7.5% | 10.7% |
| Qwen3-VL 8B (aberto) | 100 | 17.9% | 9.0% | 7.0% | 13.9% | 7.8% | 6.3% | 6.5% | 18.5% | 7.3% | 10.5% |

### T2. Redação: palavras não sensíveis cobertas

| Modelo | Docs | Limpa: caixas do VLM | Limpa: VLM + caixas do OCR | Limpa: VLM + caixas verdadeiras | Scan leve: caixas do VLM | Scan leve: VLM + caixas do OCR | Scan leve: OCR→LLM | Foto: VLM + caixas do OCR | Scan ruim: VLM + caixas do OCR | Scan ruim: OCR→LLM | Scan ruim: VLM + caixas verdadeiras |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Gemini 4 Hydrogen | 50 | 0.3% | 0.4% | 0.2% | 0.2% | 1.1% | 1.0% | 2.2% | 6.3% | 8.3% | 2.6% |
| Claude Sonnet 5.5 | 50 | 1.0% | 0.4% | 0.2% | 0.9% | 1.1% | 0.9% | 2.1% | 6.3% | 7.9% | 2.7% |
| GPT-6.1 Sol | 50 | 0.2% | 0.4% | 0.2% | 0.2% | 1.1% | 1.1% | 2.1% | 4.6% | 8.2% | 1.6% |
| Gemini 3.8 Flash | 100 | 2.5% | 1.2% | 0.6% | 2.2% | 1.7% | 1.7% | 2.5% | 7.3% | 9.2% | 3.2% |
| Claude Haiku 5.5 | 100 | 5.0% | 1.0% | 0.5% | 5.1% | 1.6% | 1.6% | 2.5% | 7.1% | 8.9% | 2.9% |
| GPT-5.6 Terra | 100 | 3.5% | 1.0% | 0.5% | 3.5% | 1.7% | 1.5% | 2.6% | 4.2% | 8.7% | 1.8% |
| GPT-5.6 Luna | 100 | 2.3% | 1.1% | 0.5% | 2.8% | 1.7% | 1.3% | 2.6% | 4.0% | 9.1% | 1.7% |
| Qwen 3.8 27B (aberto) | 100 | 5.8% | 1.2% | 0.7% | 5.0% | 1.8% | 1.5% | 2.7% | 6.8% | 8.5% | 3.1% |
| Gemma 4 31B (aberto) | 100 | 6.4% | 1.1% | 0.5% | 5.2% | 1.7% | 1.5% | 2.6% | 7.0% | 8.8% | 3.3% |
| Gemma 4 26B-A4B (aberto) | 100 | 7.0% | 1.2% | 0.7% | 6.0% | 1.6% | 1.6% | 2.7% | 7.3% | 8.6% | 3.3% |
| Mistral Small 2603 (aberto) | 100 | 12.7% | 1.9% | 1.4% | 11.0% | 2.5% | 2.1% | 3.3% | 7.6% | 10.3% | 4.3% |
| Qwen3-VL 8B (aberto) | 100 | 11.9% | 1.7% | 1.3% | 10.0% | 2.5% | 3.1% | 3.5% | 7.4% | 12.1% | 3.9% |

### T3. Verificação em português: mesmo desenho, documentos pt-BR

| Modelo | Docs | F1 texto, en | F1 texto, pt | F1 imagem limpa, en | F1 imagem limpa, pt | F1 scan ruim, en | F1 scan ruim, pt | Totalmente redigidos (limpa, caixas do OCR), en | Totalmente redigidos (limpa, caixas do OCR), pt |
|---|---|---|---|---|---|---|---|---|---|
| Gemini 4 Hydrogen | 50 | 0.996 | 1.000 | 0.994 | 1.000 | 0.983 | 0.988 | 0.920 | 0.960 |
| Claude Sonnet 5.5 | 50 | 0.989 | 0.993 | 0.990 | 0.993 | 0.978 | 0.987 | 0.755 | 0.960 |
| GPT-6.1 Sol | 50 | 0.988 | 0.991 | 0.992 | 0.991 | 0.685 | 0.618 | 0.920 | 1.000 |
| Gemini 3.8 Flash | 100 | 0.994 | 0.991 | 0.985 | 0.991 | 0.970 | 0.963 | 0.790 | 0.900 |
| Claude Haiku 5.5 | 100 | 0.986 | 0.990 | 0.988 | 0.983 | 0.943 | 0.950 | 0.680 | 0.630 |
| GPT-5.6 Terra | 100 | 0.988 | 0.998 | 0.981 | 0.986 | 0.586 | 0.531 | 0.710 | 0.780 |
| GPT-5.6 Luna | 100 | 0.985 | 0.997 | 0.979 | 0.991 | 0.522 | 0.471 | 0.580 | 0.740 |
| Qwen 3.8 27B (aberto) | 100 | 0.988 | 1.000 | 0.982 | 0.987 | 0.867 | 0.857 | 0.640 | 0.760 |
| Gemma 4 31B (aberto) | 100 | 0.990 | 0.998 | 0.985 | 0.971 | 0.944 | 0.915 | 0.550 | 0.510 |
| Gemma 4 26B-A4B (aberto) | 100 | 0.989 | – | 0.962 | – | 0.902 | – | 0.540 | – |
| Mistral Small 2603 (aberto) | 100 | 0.981 | 0.966 | 0.975 | 0.964 | 0.813 | 0.791 | 0.490 | 0.400 |
| Qwen3-VL 8B (aberto) | 100 | 0.959 | 0.965 | 0.959 | 0.966 | 0.867 | 0.853 | 0.460 | 0.450 |
| Qwen3-VL 8B, local (4 bits) | 100 | 0.944 | 0.952 | 0.956 | 0.957 | 0.866 | 0.841 | 0.500 | 0.560 |

### T4. Recall por rótulo, imagem limpa

| Modelo | Docs | PERSON | EMAIL | PHONE | ADDRESS | BIRTH_DATE | GOV_ID | FINANCIAL | CREDENTIAL | OTHER_ID |
|---|---|---|---|---|---|---|---|---|---|---|
| Gemini 4 Hydrogen | 50 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| Claude Sonnet 5.5 | 49 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.47 |
| GPT-6.1 Sol | 50 | 1.00 | 1.00 | 1.00 | 0.99 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| Gemini 3.8 Flash | 100 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.55 |
| Claude Haiku 5.5 | 100 | 0.99 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.35 |
| GPT-5.6 Terra | 100 | 1.00 | 1.00 | 1.00 | 0.99 | 1.00 | 1.00 | 1.00 | 1.00 | 0.35 |
| GPT-5.6 Luna | 100 | 1.00 | 1.00 | 1.00 | 0.97 | 1.00 | 1.00 | 1.00 | 1.00 | 0.35 |
| Qwen 3.8 27B (aberto) | 100 | 1.00 | 1.00 | 1.00 | 0.99 | 1.00 | 1.00 | 1.00 | 1.00 | 0.35 |
| Gemma 4 31B (aberto) | 100 | 1.00 | 1.00 | 1.00 | 0.99 | 1.00 | 1.00 | 1.00 | 1.00 | 0.35 |
| Gemma 4 26B-A4B (aberto) | 100 | 1.00 | 1.00 | 1.00 | 0.96 | 1.00 | 0.97 | 0.84 | 1.00 | 0.35 |
| Mistral Small 2603 (aberto) | 100 | 1.00 | 1.00 | 1.00 | 0.98 | 1.00 | 1.00 | 0.84 | 0.97 | 0.29 |
| Qwen3-VL 8B (aberto) | 100 | 0.94 | 0.99 | 0.99 | 0.97 | 0.98 | 0.99 | 0.74 | 0.95 | 0.35 |

### T5. Recall por rótulo, scan ruim

| Modelo | Docs | PERSON | EMAIL | PHONE | ADDRESS | BIRTH_DATE | GOV_ID | FINANCIAL | CREDENTIAL | OTHER_ID |
|---|---|---|---|---|---|---|---|---|---|---|
| Gemini 4 Hydrogen | 50 | 0.99 | 1.00 | 1.00 | 0.98 | 1.00 | 1.00 | 1.00 | 1.00 | 0.93 |
| Claude Sonnet 5.5 | 50 | 1.00 | 1.00 | 1.00 | 0.94 | 1.00 | 1.00 | 1.00 | 1.00 | 0.73 |
| GPT-6.1 Sol | 50 | 0.89 | 0.82 | 0.50 | 0.49 | 0.87 | 0.58 | 0.94 | 0.75 | 0.47 |
| Gemini 3.8 Flash | 100 | 1.00 | 1.00 | 1.00 | 0.96 | 0.98 | 0.97 | 0.94 | 1.00 | 0.61 |
| Claude Haiku 5.5 | 100 | 0.97 | 1.00 | 0.95 | 0.88 | 0.98 | 0.97 | 1.00 | 1.00 | 0.39 |
| GPT-5.6 Terra | 100 | 0.77 | 0.72 | 0.48 | 0.32 | 0.82 | 0.49 | 0.52 | 0.68 | 0.23 |
| GPT-5.6 Luna | 100 | 0.72 | 0.69 | 0.42 | 0.25 | 0.73 | 0.41 | 0.35 | 0.60 | 0.16 |
| Qwen 3.8 27B (aberto) | 100 | 0.96 | 0.99 | 0.86 | 0.72 | 0.95 | 0.90 | 0.90 | 0.80 | 0.32 |
| Gemma 4 31B (aberto) | 100 | 0.98 | 1.00 | 0.99 | 0.88 | 0.98 | 0.98 | 0.97 | 1.00 | 0.35 |
| Gemma 4 26B-A4B (aberto) | 100 | 0.97 | 0.99 | 0.92 | 0.82 | 0.98 | 0.90 | 0.77 | 1.00 | 0.23 |
| Mistral Small 2603 (aberto) | 100 | 0.90 | 0.97 | 0.88 | 0.62 | 0.98 | 0.79 | 0.68 | 0.90 | 0.26 |
| Qwen3-VL 8B (aberto) | 100 | 0.82 | 0.99 | 0.91 | 0.79 | 0.98 | 0.89 | 0.84 | 0.93 | 0.32 |

### T6. Custo e latência por documento (imagem limpa, `vlm`)

| Modelo | USD por 1.000 documentos | Latência média (s) |
|---|---|---|
| Gemini 4 Hydrogen | 7.69 | 5.8 |
| Claude Sonnet 5.5 | 8.77 | 2.5 |
| GPT-6.1 Sol | 6.97 (preço de tabela; rodou na cota gratuita) | 3.8 |
| Gemini 3.8 Flash | 2.10 | 5.4 |
| Claude Haiku 5.5 | 0.44 | 1.9 |
| GPT-5.6 Terra | 7.64 (preço de tabela; rodou na cota gratuita) | 2.5 |
| GPT-5.6 Luna | 0.97 (preço de tabela; rodou na cota gratuita) | 4.0 |
| Qwen 3.8 27B | 1.63 | 3.9 |
| Gemma 4 31B | 0.15 | 3.2 |
| Gemma 4 26B-A4B | 0.10 | 2.1 |
| Mistral Small 2603 | 0.48 | 2.0 |
| Qwen3-VL 8B | 0.71 | 13.2 |
| Qwen3-VL 8B, local (4 bits) | local | 7.0 |

### T8. Baselines sem LLM no conjunto sintético

| Sistema | Entrada | F1 | Precisão | Recall | Área de PII vazada | Palavras não sensíveis cobertas | Documentos totalmente redigidos |
|---|---|---|---|---|---|---|---|
| Regex | Texto | 0.635 | 1.000 | 0.465 | 58.8% | 0.0% | 0% |
| Regex | Imagem limpa | 0.627 | 1.000 | 0.457 | 63.2% | 0.5% | 0% |
| Regex | Scan leve | 0.616 | 0.991 | 0.447 | 62.8% | 0.8% | 0% |
| Regex | Foto | 0.632 | 1.000 | 0.462 | 60.2% | 1.0% | 0% |
| Regex | Scan ruim | 0.392 | 0.890 | 0.252 | 67.3% | 3.5% | 0% |
| GLiNER-PII + regex | Texto | 0.941 | 0.906 | 0.980 | 3.8% | 3.7% | 62% |
| GLiNER-PII + regex | Imagem limpa | 0.936 | 0.908 | 0.966 | 5.6% | 2.6% | 59% |
| GLiNER-PII + regex | Scan leve | 0.937 | 0.906 | 0.970 | 5.3% | 3.9% | 56% |
| GLiNER-PII + regex | Foto | 0.941 | 0.906 | 0.979 | 4.4% | 3.7% | 62% |
| GLiNER-PII + regex | Scan ruim | 0.752 | 0.804 | 0.706 | 14.7% | 10.0% | 24% |
| Presidio (Tesseract + spaCy) | Imagem limpa | 0.574 | 0.481 | 0.713 | 29.5% | 10.5% | 0% |
| Presidio (Tesseract + spaCy) | Scan leve | 0.579 | 0.486 | 0.715 | 29.8% | 10.5% | 0% |
| Presidio (Tesseract + spaCy) | Foto | 0.557 | 0.471 | 0.683 | 35.0% | 10.5% | 0% |
| Presidio (Tesseract + spaCy) | Scan ruim | 0.111 | 0.278 | 0.069 | 87.9% | 1.9% | 0% |

### T9. Modelos locais (RTX 4060 Ti 16 GB, Ollama) × API: F1 de detecção

| Modelo | Docs | Texto | Imagem limpa | Scan leve | Foto | Scan ruim | OCR→LLM, scan ruim |
|---|---|---|---|---|---|---|---|
| Qwen3-VL 8B, local (4 bits) | 100 | 0.944 | 0.956 | 0.947 | 0.952 | 0.866 | 0.775 |
| Qwen3-VL 8B (aberto) | 100 | 0.959 | 0.959 | 0.960 | 0.959 | 0.867 | 0.775 |

### T9b. Modelos locais × API: documentos totalmente redigidos e latência

| Modelo | Docs | Limpa: caixas do VLM | Limpa: VLM + caixas do OCR | Scan leve: OCR→LLM | Scan ruim: VLM + caixas do OCR | Scan ruim: OCR→LLM | Latência, imagem (s) | Latência, texto (s) |
|---|---|---|---|---|---|---|---|---|
| Qwen3-VL 8B, local (4 bits) | 100 | 0.00 | 0.50 | 0.55 | 0.19 | 0.35 | 7.01 | 5.52 |
| Qwen3-VL 8B (aberto) | 100 | 0.14 | 0.46 | 0.55 | 0.20 | 0.34 | 13.16 | 9.53 |

### T10. BID: documentos de identidade brasileiros (RG, CPF, CNH), 120 imagens

| Modelo | Docs | Recall (VLM lê a imagem) | Precisão | Recall (OCR→LLM) | Totalmente redigidos: caixas do VLM | Totalmente redigidos: VLM + caixas do OCR | Totalmente redigidos: OCR→LLM | Área vazada: caixas do VLM | Área vazada: VLM + caixas do OCR |
|---|---|---|---|---|---|---|---|---|---|
| Gemini 4 Hydrogen | 50 | 0.91 | 0.85 | 0.90 | 0.70 | 0.60 | 0.64 | 0.12 | 0.14 |
| Claude Sonnet 5.5 | 25 | 0.92 | 0.85 | 0.83 | 0.20 | 0.56 | 0.48 | 0.35 | 0.11 |
| Gemini 3.8 Flash | 120 | 0.98 | 0.78 | 0.92 | 0.47 | 0.72 | 0.68 | 0.38 | 0.06 |
| Claude Haiku 5.5 | 120 | 0.92 | 0.77 | 0.91 | 0.30 | 0.62 | 0.69 | 0.31 | 0.10 |
| Qwen 3.8 27B (aberto) | 120 | 0.77 | 0.76 | 0.82 | 0.20 | 0.42 | 0.60 | 0.32 | 0.23 |
| Gemma 4 31B (aberto) | 120 | 0.77 | 0.76 | 0.76 | 0.02 | 0.34 | 0.43 | 0.62 | 0.23 |
| Gemma 4 26B-A4B (aberto) | 120 | 0.73 | 0.73 | 0.66 | 0.03 | 0.28 | 0.32 | 0.82 | 0.24 |
| Mistral Small 2603 (aberto) | 120 | 0.60 | 0.56 | 0.82 | 0.00 | 0.13 | 0.52 | 0.90 | 0.39 |
| Qwen3-VL 8B (aberto) | 120 | 0.78 | 0.62 | 0.76 | 0.07 | 0.31 | 0.40 | 0.46 | 0.20 |
| Regex | 120 | – | 0.85 | 0.21 | – | – | 0.00 | – | 0.78 |
| GLiNER-PII + regex | 120 | – | 0.51 | 0.52 | – | – | 0.21 | – | 0.33 |
| Presidio (Tesseract + spaCy) | 120 | 0.06 | 0.07 | – | 0.00 | – | – | 0.81 | – |

### T10. hyperbots: documentos empresariais sintéticos em inglês, 100 páginas

| Modelo | Docs | Recall (VLM lê a imagem) | Precisão | Recall (OCR→LLM) | Totalmente redigidos: caixas do VLM | Totalmente redigidos: VLM + caixas do OCR | Totalmente redigidos: OCR→LLM | Área vazada: caixas do VLM | Área vazada: VLM + caixas do OCR |
|---|---|---|---|---|---|---|---|---|---|
| Gemini 4 Hydrogen | 50 | 0.96 | 0.92 | 0.96 | 0.84 | 0.82 | 0.80 | 0.06 | 0.07 |
| Claude Sonnet 5.5 | 25 | 0.97 | 0.92 | 0.96 | 0.68 | 0.88 | 0.84 | 0.03 | 0.03 |
| GPT-6.1 Sol | 20 | 0.95 | 0.90 | 0.95 | 0.90 | 0.80 | 0.80 | 0.10 | 0.11 |
| Gemini 3.8 Flash | 100 | 0.95 | 0.92 | 0.95 | 0.73 | 0.76 | 0.75 | 0.11 | 0.07 |
| Claude Haiku 5.5 | 100 | 0.98 | 0.91 | 0.96 | 0.47 | 0.83 | 0.80 | 0.31 | 0.04 |
| GPT-5.6 Terra | 100 | 0.96 | 0.92 | 0.96 | 0.44 | 0.80 | 0.81 | 0.10 | 0.07 |
| GPT-5.6 Luna | 100 | 0.96 | 0.92 | 0.95 | 0.14 | 0.74 | 0.71 | 0.13 | 0.07 |
| Qwen 3.8 27B (aberto) | 100 | 0.95 | 0.94 | 0.96 | 0.32 | 0.72 | 0.76 | 0.31 | 0.07 |
| Gemma 4 31B (aberto) | 100 | 0.94 | 0.93 | 0.94 | 0.00 | 0.74 | 0.75 | 0.53 | 0.07 |
| Gemma 4 26B-A4B (aberto) | 100 | 0.78 | 0.88 | 0.86 | 0.03 | 0.41 | 0.47 | 0.68 | 0.24 |
| Mistral Small 2603 (aberto) | 100 | 0.84 | 0.95 | 0.86 | 0.00 | 0.45 | 0.49 | 0.83 | 0.16 |
| Qwen3-VL 8B (aberto) | 100 | 0.99 | 0.70 | 0.98 | 0.34 | 0.77 | 0.76 | 0.16 | 0.03 |
| Regex | 100 | – | 0.30 | 0.21 | – | – | 0.00 | – | 0.81 |
| GLiNER-PII + regex | 100 | – | 0.53 | 0.92 | – | – | 0.54 | – | 0.10 |
| Presidio (Tesseract + spaCy) | 100 | 0.68 | 0.16 | – | 0.14 | – | – | 0.35 | – |

### T10. WebPII: capturas de tela de páginas de compra, 100 imagens

| Modelo | Docs | Recall (VLM lê a imagem) | Precisão | Recall (OCR→LLM) | Totalmente redigidos: caixas do VLM | Totalmente redigidos: VLM + caixas do OCR | Totalmente redigidos: OCR→LLM | Área vazada: caixas do VLM | Área vazada: VLM + caixas do OCR |
|---|---|---|---|---|---|---|---|---|---|
| Gemini 4 Hydrogen | 50 | 0.99 | 0.85 | 0.97 | 0.72 | 0.60 | 0.90 | 0.06 | 0.14 |
| Claude Sonnet 5.5 | 25 | 0.97 | 0.86 | 0.95 | 0.65 | 0.45 | 0.75 | 0.04 | 0.18 |
| GPT-6.1 Sol | 20 | 1.00 | 0.81 | 0.97 | 1.00 | 0.53 | 0.94 | 0.00 | 0.17 |
| Gemini 3.8 Flash | 100 | 0.99 | 0.81 | 0.96 | 0.53 | 0.54 | 0.82 | 0.13 | 0.17 |
| Claude Haiku 5.5 | 100 | 0.97 | 0.83 | 0.96 | 0.28 | 0.46 | 0.65 | 0.35 | 0.18 |
| GPT-5.6 Terra | 100 | 0.96 | 0.77 | 0.96 | 0.29 | 0.42 | 0.66 | 0.14 | 0.20 |
| GPT-5.6 Luna | 100 | 0.94 | 0.79 | 0.97 | 0.08 | 0.36 | 0.53 | 0.51 | 0.22 |
| Qwen 3.8 27B (aberto) | 100 | 0.96 | 0.86 | 0.97 | 0.34 | 0.46 | 0.49 | 0.24 | 0.20 |
| Gemma 4 31B (aberto) | 100 | 0.86 | 0.83 | 0.91 | 0.07 | 0.21 | 0.32 | 0.33 | 0.30 |
| Gemma 4 26B-A4B (aberto) | 100 | 0.78 | 0.84 | 0.88 | 0.11 | 0.21 | 0.44 | 0.41 | 0.31 |
| Mistral Small 2603 (aberto) | 100 | 0.86 | 0.72 | 0.88 | 0.00 | 0.24 | 0.42 | 0.79 | 0.26 |
| Qwen3-VL 8B (aberto) | 100 | 0.95 | 0.77 | 0.86 | 0.31 | 0.42 | 0.44 | 0.09 | 0.20 |
| Regex | 100 | – | 1.00 | 0.10 | – | – | 0.00 | – | 0.95 |
| GLiNER-PII + regex | 100 | – | 0.63 | 0.73 | – | – | 0.22 | – | 0.23 |
| Presidio (Tesseract + spaCy) | 100 | 0.58 | 0.24 | – | 0.00 | – | – | 0.41 | – |

### T10b. hyperbots: caixas do VLM, 'cada valor uma vez' × 'cada ocorrência' (documentos totalmente redigidos)

| Modelo | Docs | Prompt original | Uma caixa por ocorrência | VLM + caixas do OCR |
|---|---|---|---|---|
| Gemini 4 Hydrogen | 50 | 0.30 | 0.84 | 0.82 |
| Claude Sonnet 5.5 | 25 | 0.76 | 0.68 | 0.88 |
| GPT-6.1 Sol | 20 | 0.25 | 0.90 | 0.80 |
| Gemini 3.8 Flash | 100 | 0.72 | 0.73 | 0.76 |
| Claude Haiku 5.5 | 100 | 0.35 | 0.47 | 0.83 |
| GPT-5.6 Terra | 100 | 0.19 | 0.44 | 0.80 |
| GPT-5.6 Luna | 100 | 0.13 | 0.14 | 0.74 |
| Qwen 3.8 27B (aberto) | 100 | 0.30 | 0.32 | 0.72 |
| Gemma 4 31B (aberto) | 100 | 0.02 | 0.00 | 0.74 |
| Gemma 4 26B-A4B (aberto) | 100 | 0.02 | 0.03 | 0.41 |
| Mistral Small 2603 (aberto) | 100 | 0.00 | 0.00 | 0.45 |
| Qwen3-VL 8B (aberto) | 100 | 0.33 | 0.34 | 0.77 |

### T10b. webpii: caixas do VLM, 'cada valor uma vez' × 'cada ocorrência' (documentos totalmente redigidos)

| Modelo | Docs | Prompt original | Uma caixa por ocorrência | VLM + caixas do OCR |
|---|---|---|---|---|
| Gemini 4 Hydrogen | 50 | 0.62 | 0.72 | 0.60 |
| Claude Sonnet 5.5 | 25 | 0.60 | 0.65 | 0.45 |
| GPT-6.1 Sol | 20 | 0.53 | 1.00 | 0.53 |
| Gemini 3.8 Flash | 100 | 0.53 | 0.53 | 0.54 |
| Claude Haiku 5.5 | 100 | 0.05 | 0.28 | 0.46 |
| GPT-5.6 Terra | 100 | 0.18 | 0.29 | 0.42 |
| GPT-5.6 Luna | 100 | 0.01 | 0.08 | 0.36 |
| Qwen 3.8 27B (aberto) | 100 | 0.25 | 0.34 | 0.46 |
| Gemma 4 31B (aberto) | 100 | 0.01 | 0.07 | 0.21 |
| Gemma 4 26B-A4B (aberto) | 100 | 0.07 | 0.11 | 0.21 |
| Mistral Small 2603 (aberto) | 100 | 0.00 | 0.00 | 0.24 |
| Qwen3-VL 8B (aberto) | 100 | 0.32 | 0.31 | 0.42 |

### T11. Intervalos de 95% (bootstrap sobre documentos), conjunto em inglês

| Modelo | F1 imagem limpa | F1 scan ruim | Totalmente redigidos, limpa: caixas do VLM | Totalmente redigidos, limpa: VLM + OCR | Totalmente redigidos, scan ruim: OCR→LLM |
|---|---|---|---|---|---|
| Gemini 4 Hydrogen | 0.989–0.999 | 0.974–0.991 | 46%–72% | 84%–98% | 50%–76% |
| Claude Sonnet 5.5 | 0.984–0.996 | 0.963–0.990 | 38%–66% | 63%–88% | 34%–62% |
| GPT-6.1 Sol | 0.987–0.997 | 0.608–0.748 | 76%–94% | 84%–98% | 48%–74% |
| Gemini 3.8 Flash | 0.980–0.990 | 0.957–0.982 | 51%–71% | 71%–86% | 49%–69% |
| Claude Haiku 5.5 | 0.982–0.992 | 0.921–0.961 | 15%–31% | 58%–77% | 45%–65% |
| GPT-5.6 Terra | 0.975–0.987 | 0.527–0.640 | 3%–12% | 62%–80% | 41%–60% |
| GPT-5.6 Luna | 0.972–0.984 | 0.463–0.573 | 2%–11% | 48%–68% | 38%–58% |
| Qwen 3.8 27B | 0.975–0.987 | 0.834–0.894 | 5%–16% | 54%–74% | 31%–50% |
| Gemma 4 31B | 0.979–0.990 | 0.924–0.960 | 0%–0% | 46%–65% | 31%–49% |
| Gemma 4 26B-A4B | 0.953–0.970 | 0.880–0.923 | 0%–0% | 44%–64% | 29%–48% |
| Mistral Small 2603 | 0.968–0.983 | 0.781–0.844 | 0%–0% | 40%–59% | 23%–41% |
| Qwen3-VL 8B | 0.944–0.971 | 0.838–0.891 | 8%–21% | 37%–56% | 25%–44% |
| Qwen3-VL 8B, local (4 bits) | 0.944–0.967 | 0.841–0.890 | 0%–0% | 40%–59% | 27%–44% |
