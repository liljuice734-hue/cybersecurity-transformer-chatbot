from src.evaluate import evaluate,summarize_human


def test_report_preserves_gold_and_separates_human_groundedness(monkeypatch):
    passage=dict(book_id='B',page=2,chunk_id='B_P2_C1',title='Fixture',text='Original fixture evidence')
    cfg={'retrieval':{'top_k':5,'min_score':0},'embedding':{},'generation':{}}
    class Retriever:
        def __init__(self,cfg):
            self.passages=[passage]
            self.metadata={'books':[{'book_id':'B'}]}
    class Assistant:
        def __init__(self,retriever): self.stored={'B_P2_C1':passage}
        def ask(self,question):
            return {'answer':'Original fixture evidence [1]','sources':[{'book_id':'B','page':2,'chunk_id':'B_P2_C1'}],'insufficient_evidence':False},[passage]
    monkeypatch.setattr('src.evaluate.Retriever',Retriever)
    monkeypatch.setattr('src.evaluate.Assistant',Assistant)
    monkeypatch.setattr('src.evaluate.conditions',lambda cfg:{'models_cached':False})
    q=dict(id='Q',split='test',question='Explain the fixture evidence',reviewed=True,reviewer='Fixture reviewer',
           answerable=True,reference_answer='Fixture reference',relevant_sources=[{'book_id':'B','page':2}])
    report=evaluate(cfg,[q])
    row=report['results'][0]
    assert row['reference_answer']=='Fixture reference'
    assert row['annotation_reviewer']=='Fixture reviewer'
    assert row['human_correct'] is None and row['human_citation_support'] is None
    assert report['dataset']['split']=='test'
    assert report['metrics']['recall_at_5']==1
    assert report['peak_process_ram_bytes'] is None or report['peak_process_ram_bytes']>0
    row.update(human_correct=False,human_citation_support=True,human_groundedness=False)
    reviewed=summarize_human(report)
    assert reviewed['metrics']['human_citation_support']==1
    assert reviewed['metrics']['human_groundedness']==0
    assert reviewed['metrics']['human_answer_correctness']==0
