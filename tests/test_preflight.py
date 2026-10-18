from src.preflight import audit_manifest
import pytest
from src.index import _build


def book(id,**changes):
    return dict(book_id=id,title="Same textbook",author="Author",edition="1",path=id+".pdf",permission_basis="Fixture only",approved=True,work_id="ONE_WORK") | changes


def test_chapter_files_are_not_fifteen_approved_books():
    report=audit_manifest([book(str(i)) for i in range(15)])
    assert report["pdf_entries"] == 15
    assert report["distinct_approved_books"] == 1


def test_empty_template_entries_do_not_count_as_books():
    report=audit_manifest([book(str(i),title="") for i in range(15)])
    assert report["distinct_books"] == 0


def test_unapproved_distinct_books_do_not_satisfy_gate():
    report=audit_manifest([book(str(i),work_id=str(i),approved=False) for i in range(15)])
    assert report["distinct_books"] == 15
    assert report["distinct_approved_books"] == 0


def test_submission_cannot_bypass_ocr_review_with_partial_flag():
    with pytest.raises(ValueError,match="development only"):
        _build({"minimum_books":15,"group_id":"G001","mode":"submission"},allow_partial=True)
