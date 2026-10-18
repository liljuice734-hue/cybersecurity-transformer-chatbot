import copy
import pytest
from src.benchmark import select_questions, dataset_fingerprint
from src.resources import peak_process_ram_bytes


def record(id="Q1", split="test", **changes):
    return dict(id=id, split=split, question="What does least privilege mean?", reviewed=True,
                reviewer="Independent fixture reviewer", answerable=True, reference_answer="Minimum necessary access.",
                relevant_sources=[{"book_id":"B1", "page":3}]) | changes


def test_only_selected_reviewed_split_runs():
    validation=record("Q2", "validation", question="Why are password salts needed?")
    test=record()
    assert select_questions([validation,test]) == [test]
    assert select_questions([validation,test],"validation") == [validation]


def test_near_duplicate_cross_split_is_rejected():
    with pytest.raises(ValueError,match="leakage"):
        select_questions([record(),record("Q2","validation",question="What does least privilege mean!")])


@pytest.mark.parametrize("change", [{"split":None},{"reviewer":None},{"reference_answer":None},
    {"relevant_sources":[{"book_id":"B1","page":0}]},{"answerable":False}])
def test_invalid_gold_annotations_fail_before_loading_models(change):
    with pytest.raises(ValueError): select_questions([record(**change)])


def test_unreviewed_drafts_are_not_results():
    with pytest.raises(ValueError,match="No reviewed"):
        select_questions([record(reviewed=False)])


def test_fingerprint_records_dataset_changes():
    a=[record()]
    b=copy.deepcopy(a)
    b[0]["reference_answer"]="A different reviewed answer"
    assert dataset_fingerprint(a) != dataset_fingerprint(b)


def test_peak_ram_measurement_is_positive_when_available():
    value=peak_process_ram_bytes()
    assert value is None or value>0
