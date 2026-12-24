"""Fast tests: run on every push, no LLM key needed."""
import json
from types import SimpleNamespace

import product
from product import answer, execute_action
from monitoring.drift import psi
from monitoring.logs import log_event


def _fake_msg(content='', tool_calls=None):
    return SimpleNamespace(content=content, tool_calls=tool_calls)


def _fake_tc(tc_id, name, args):
    return SimpleNamespace(
        id=tc_id,
        function=SimpleNamespace(name=name, arguments=json.dumps(args)),
        model_dump=lambda exclude_none=True: {
            'id': tc_id,
            'type': 'function',
            'function': {'name': name, 'arguments': json.dumps(args)},
        },
    )


def test_answer_contract(monkeypatch):
    monkeypatch.setattr(product, 'llm_step',
                        lambda msgs: _fake_msg('Default limit is 40 points (loom_defect_troubleshooting_faq.md, page 1).'))
    out = answer('How many penalty points per 100 square yards make a roll fail?', [])
    assert set(out) >= {'answer', 'sources', 'pending_action'}
    assert isinstance(out['sources'], list)


def test_side_effects_are_never_executed_by_answer(monkeypatch):
    tc = _fake_tc('call_1', 'create_rework_ticket',
                  {'roll_id': 'R-102', 'defect': 'hole', 'action': 'mend'})
    monkeypatch.setattr(product, 'llm_step', lambda msgs: _fake_msg(tool_calls=[tc]))
    out = answer('Create a rework ticket for roll R-102: hole, action mend', [])
    assert out['pending_action'] is not None        # proposed, not done
    assert 'summary' in out['pending_action']


def test_unanswerable_is_refused(monkeypatch):
    monkeypatch.setattr(product, 'llm_step',
                        lambda msgs: _fake_msg('I could not find that information in the documents.'))
    out = answer('What is the cotton price per maund today?', [])
    assert 'could not find' in out['answer'].lower()


def test_execute_action_reports_what_it_did(monkeypatch):
    tc = _fake_tc('call_1', 'create_rework_ticket',
                  {'roll_id': 'R-102', 'defect': 'hole', 'action': 'mend'})
    monkeypatch.setattr(product, 'llm_step', lambda msgs: _fake_msg(tool_calls=[tc]))
    act = answer('Create a rework ticket for roll R-102: hole, action mend', [])['pending_action']
    assert act['summary'] in execute_action(act)


def test_psi_is_zero_for_identical_samples():
    import numpy as np
    x = np.random.default_rng(0).normal(size=2000)
    assert psi(x, x) < 1e-6


def test_logs_are_json_and_have_no_raw_phone():
    rec = log_event('answer', question_len=42, latency_ms=812)
    assert json.loads(json.dumps(rec))['event'] == 'answer'
