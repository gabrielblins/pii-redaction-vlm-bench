"""Dependency-free tests: python3 tests/test_core.py  (or pytest)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from piibench import metrics as M  # noqa: E402
from piibench.baselines import regex_entities  # noqa: E402
from piibench.grounding import boxes_for, find_words, spans_for, text_to_words  # noqa: E402
from piibench.llm import parse_json  # noqa: E402
from piibench.pipelines import box_to_pixels, clean_entities  # noqa: E402
from piibench.taxonomy import canon_label, norm_value  # noqa: E402

TEXT = "Nome: João da Silva  CPF: 123.456.789-09\nEmpresa ACME CNPJ 12.345.678/0001-90 tel (85) 99876-5432"


def test_taxonomy():
    assert canon_label("cpf") == "GOV_ID"
    assert canon_label("B-NAME_STUDENT") == "PERSON"
    assert canon_label("Date of Birth") == "BIRTH_DATE"
    assert canon_label("credit card number") == "FINANCIAL"
    assert canon_label("???") == "OTHER_ID"
    assert norm_value("João  da-Silva") == "joaodasilva"


def test_grounding_text():
    assert spans_for("João da Silva", TEXT) == [[6, 19]]
    assert TEXT[slice(*spans_for("123.456.789-09", TEXT)[0])] == "123.456.789-09"
    # accent dropped + OCR-like typo still resolves through the fuzzy word matcher
    (s, e), = spans_for("Joao da Si1va", TEXT)
    assert TEXT[s:e] == "João da Silva"
    assert spans_for("Maria Oliveira", TEXT) == []


def test_grounding_boxes():
    words = [{"text": t, "box": [i * 10, 0, i * 10 + 9, 10]} for i, t in enumerate(TEXT.split())]
    assert find_words("da Silva", words) == [[2, 3]]
    assert boxes_for("João da Silva", words) == [[10, 0, 39, 10]]


def test_value_matching():
    gold = [{"type": "PERSON", "text": "João da Silva"}, {"type": "GOV_ID", "text": "123.456.789-09"},
            {"type": "PHONE", "text": "(85) 99876-5432"}]
    pred = [{"type": "PERSON", "text": "Joao da Silva"}, {"type": "PHONE", "text": "12345678909"},
            {"type": "GOV_ID", "text": "12.345.678/0001-90"}]
    m = M.match_values(gold, pred)
    assert (m["gold_found"], m["gold_found_typed"], m["pred_ok"], m["pred_ok_typed"]) == (2, 1, 2, 1)
    assert (m["n_gold"], m["n_pred"]) == (3, 3) and m["by_label"]["PHONE"] == (0, 1)


def test_value_matching_merged_address():
    gold = [{"type": "ADDRESS", "text": "Rodovia Leão, 35"}, {"type": "ADDRESS", "text": "Cruzeiro, Leão de Aparecida - RO"},
            {"type": "ADDRESS", "text": "88539-336"}, {"type": "PERSON", "text": "Ana Nunes"}]
    merged = [{"type": "ADDRESS", "text": "Rodovia Leão, 35, Cruzeiro, Leão de Aparecida - RO, CEP 88539-336"}]
    m = M.match_values(gold, merged)
    assert (m["gold_found"], m["pred_ok"], m["n_pred"]) == (3, 1, 1)
    # swallowing a whole paragraph that happens to contain a name is not a correct prediction
    lazy = [{"type": "PERSON", "text": "Prezada Ana Nunes, informamos que identificamos uma divergência no cadastro"}]
    m = M.match_values(gold, lazy)
    assert (m["gold_found"], m["pred_ok"]) == (1, 0)


def test_text_redaction():
    gold = [[6, 19], [26, 40]]
    perfect = M.text_redaction(TEXT, gold, gold)
    assert perfect["leaked_units"] == 0 and perfect["over_units"] == 0 and perfect["mentions_redacted"] == 2
    half = M.text_redaction(TEXT, gold, [[6, 19], [0, 4]])
    assert half["mentions_redacted"] == 1 and half["leaked_units"] == 14 and half["over_units"] == 4


def test_boxes():
    assert M.union_area([[0, 0, 10, 10], [5, 0, 15, 10]]) == 150
    assert M.union_area([[0, 0, 10, 10], [2, 2, 4, 4]]) == 100
    assert abs(M.coverage([0, 0, 10, 10], [[0, 0, 5, 10], [5, 0, 10, 5]]) - 0.75) < 1e-9
    gold = [{"boxes": [[0, 0, 10, 10]]}, {"boxes": [[20, 0, 30, 10]]}]
    words = [{"box": [0, 0, 10, 10], "pii": True}, {"box": [40, 0, 50, 10], "pii": False},
             {"box": [60, 0, 70, 10], "pii": False}]
    r = M.image_redaction(gold, [[0, 0, 10, 10], [40, 0, 50, 10]], words)
    assert r["mentions_redacted"] == 1 and r["leaked_units"] == 100 and (r["over_units"], r["safe_units"]) == (1, 2)
    agg = M.aggregate([{"det": M.match_values([{"type": "PERSON", "text": "a b"}], [{"type": "PERSON", "text": "a b"}]), "red": r}])
    assert agg["det_f1"] == 1.0 and agg["leak_rate"] == 0.5 and agg["doc_fully_redacted"] == 0.0
    assert (r["box_tp"], r["n_gold_boxes"], r["n_pred_boxes"]) == (1, 2, 2) and agg["box_f1"] == 0.5
    assert abs(M.iou([0, 0, 10, 10], [5, 0, 15, 10]) - 1 / 3) < 1e-9


def test_regex_baseline():
    got = {(e["type"], e["text"]) for e in regex_entities(TEXT)}
    assert ("GOV_ID", "123.456.789-09") in got and ("PHONE", "(85) 99876-5432") in got
    assert not any("0001" in t for _, t in got)  # CNPJ is not personal data


def test_model_output_parsing():
    reply = 'Sure!\n```json\n{"entities": [{"type": "name", "text": " Ana ", "box": [10, 20, 110, 40]}, {"type": "x", "text": ""}]}\n```'
    ents = clean_entities(parse_json(reply))
    assert ents == [{"type": "PERSON", "text": "Ana", "box": [10.0, 20.0, 110.0, 40.0]}]
    assert parse_json("<think>hmm {</think>[]") == []
    assert box_to_pixels([100, 200, 300, 400], 2000, 1000) == [200.0, 200.0, 600.0, 400.0]
    assert box_to_pixels([200, 100, 400, 300], 2000, 1000, "yxyx_1000") == [200.0, 200.0, 600.0, 400.0]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
