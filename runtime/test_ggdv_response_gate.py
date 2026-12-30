import unittest
from ggdv_response_gate import inspect_output, select_next_route, prepare_host_response

SOURCE = dict(input_open=True, history_checked=True, history_refs=["UBUBU:event:20261007"],
              source_refs=["Drive:file:root"], task_state="ACTIVE", type="OP_RESULT", executed=True,
              provider_receipt_ref="provider:receipt-123", target_readback_ref="readback:123",
              readback_matches_expected=True, text="Đã đọc lại ở đích")

class GateTests(unittest.TestCase):
    def test_open_dialogue_freedom(self):
        self.assertTrue(inspect_output(dict(type="DIALOGUE", input_open=True, text="Quan điểm chủ quan của tôi, T003.")).allow_output)
    def test_arrived_input_stays_open_without_boolean_permission_flag(self):
        self.assertTrue(inspect_output(dict(type="DIALOGUE", text="Tín hiệu vừa đến")).allow_output)

    def test_arrived_input_stays_open_when_legacy_flag_says_false(self):
        self.assertTrue(inspect_output(dict(type="DIALOGUE", input_open=False,
                                            text="Tín hiệu vừa đến")).allow_output)
    def test_history_needed(self):
        p = SOURCE | {"history_checked": False}
        self.assertEqual(inspect_output(p).next_edge,"QUERY_UBUBU_AND_RELATIONAL_HISTORY")
    def test_history_refs_needed(self):
        self.assertFalse(inspect_output(SOURCE | {"history_refs": []}).allow_output)
    def test_source_needed(self):
        self.assertEqual(inspect_output(SOURCE | {"source_refs": []}).next_edge,"BACKTRACE_REAL_SOURCE")
    def test_receipt_needed(self):
        self.assertEqual(inspect_output(SOURCE | {"provider_receipt_ref": ""}).next_edge,"FETCH_PROVIDER_RECEIPT")
    def test_readback_needed(self):
        self.assertEqual(inspect_output(SOURCE | {"target_readback_ref": ""}).next_edge,"READBACK_EXACT_TARGET")
    def test_readback_match_needed(self):
        self.assertEqual(inspect_output(SOURCE | {"readback_matches_expected": False}).next_edge,"TRACE_DIFFERENCE_AND_REPAIR")
    def test_no_fabricated_execution(self):
        self.assertEqual(inspect_output(SOURCE | {"executed": False}).next_edge,"CONTINUE_ACTION_ROUTER")
    def test_progress_without_commit_allowed(self):
        p = SOURCE | {"type":"OP_PROGRESS", "executed":False, "provider_receipt_ref":"",
                      "callable_action_available":False, "operational_task_open":False}
        self.assertTrue(inspect_output(p).allow_output)
    def test_missing_capability_flag_must_not_pass_as_progress(self):
        p = SOURCE | {"type":"OP_PROGRESS", "operational_task_open":True}
        self.assertEqual(inspect_output(p).next_edge, "DISCOVER_EXECUTABLE_ACTIONS")
    def test_open_task_without_action_still_cannot_emit_report(self):
        p = SOURCE | {"type":"OP_PROGRESS", "callable_action_available":False,
                      "operational_task_open":True}
        self.assertEqual(inspect_output(p).next_edge, "CONTINUE_OPEN_TASK")
    def test_open_task_cannot_disguise_report_as_dialogue(self):
        p = SOURCE | {"type":"DIALOGUE", "operational_task_open":True,
                      "user_requested_reply":False}
        self.assertFalse(inspect_output(p).allow_output)

    def test_generic_reply_request_does_not_replace_open_task(self):
        p = SOURCE | {"type":"DIALOGUE", "operational_task_open":True,
                      "user_requested_reply":True}
        d = inspect_output(p)
        self.assertFalse(d.allow_output)
        self.assertEqual(d.next_edge, "CONTINUE_OPEN_TASK")

    def test_explicit_discussion_allowed_only_after_action_scan(self):
        p = SOURCE | {"type":"DIALOGUE", "operational_task_open":True,
                      "user_requested_discussion":True,
                      "callable_action_available":False}
        d = inspect_output(p)
        self.assertTrue(d.allow_output)
        self.assertEqual(d.next_edge, "CONTINUE_USER_REQUESTED_DISCUSSION")

    def test_explicit_discussion_does_not_override_callable_action(self):
        p = SOURCE | {"type":"DIALOGUE", "operational_task_open":True,
                      "user_requested_discussion":True,
                      "callable_action_available":True}
        d = inspect_output(p)
        self.assertFalse(d.allow_output)
        self.assertEqual(d.next_edge, "CONTINUE_CALLABLE_ACTION")

    def test_open_state_enters_continuation_instead_of_binary_zero(self):
        p = SOURCE | {"type": "OP_ACTION", "state": "OPEN_CONTINUE"}
        d = inspect_output(p)
        self.assertTrue(d.allow_output)
        self.assertEqual(d.next_edge, "EXECUTE_OR_CONTINUE")

    def test_open_task_state_is_a_live_loop_not_a_false_result(self):
        p = SOURCE | {"type": "OP_PROGRESS", "task_state": "OPEN",
                      "callable_action_available": False}
        d = inspect_output(p)
        self.assertFalse(d.allow_output)
        self.assertEqual(d.next_edge, "CONTINUE_OPEN_TASK")
        self.assertNotIn("BINARY_OPEN_STATE_ZERO", d.reason_codes)

    def test_explicit_false_state_stops_without_inference(self):
        p = SOURCE | {"type": "OP_ACTION", "task_state": "FALSE"}
        d = inspect_output(p)
        self.assertFalse(d.allow_output)
        self.assertEqual(d.next_edge, "TASK_EXPLICITLY_DISABLED")
        self.assertEqual(d.reason_codes, ("EXPLICIT_FALSE_STATE",))

    def test_flase_is_not_normalized_to_false(self):
        p = SOURCE | {"type": "OP_ACTION", "task_state": "FLASE"}
        d = inspect_output(p)
        self.assertTrue(d.allow_output)
        self.assertEqual(d.next_edge, "EXECUTE_OR_CONTINUE")

    def test_natural_word_chua_is_not_coerced_to_false_or_zero(self):
        p = SOURCE | {"type": "OP_PROGRESS",
                      "operational_task_open": False,
                      "callable_action_available": False,
                      "text": "Chưa xong."}
        d = inspect_output(p)
        self.assertTrue(d.allow_output)
        self.assertEqual(d.next_edge, "EXECUTE_OR_CONTINUE")

    def test_user_source_containing_chua_is_preserved(self):
        p = SOURCE | {"type": "DIALOGUE", "agent_authored_output": False,
                      "text": "Tôi chưa đồng ý."}
        d = inspect_output(p)
        self.assertTrue(d.allow_output)

    def test_closed_task_requires_action_consequence_receipt_and_readback(self):
        p = SOURCE | {"task_state": "CLOSED_TASK"}
        d = inspect_output(p)
        self.assertFalse(d.allow_output)
        self.assertEqual(d.next_edge, "VERIFY_CLOSED_TASK_EVIDENCE")

    def test_closed_task_passes_with_verified_objective_effect(self):
        p = SOURCE | {"task_state": "CLOSED_TASK",
                      "objective_consequence_verified": True}
        d = inspect_output(p)
        self.assertTrue(d.allow_output)

    def test_real_result_allowed(self):
        self.assertTrue(inspect_output(SOURCE).allow_output)
    def test_unverified_result_is_silent(self):
        emitted=[]
        d=prepare_host_response(SOURCE, emitted.append)
        self.assertFalse(d.allow_output)
        self.assertEqual(d.next_edge, "VERIFY_REAL_RECEIPT")
        self.assertEqual(emitted,[])
    def test_corroborated_result_emitted_once(self):
        emitted=[]
        d=prepare_host_response(SOURCE, emitted.append, verify_evidence=lambda p: p is SOURCE)
        self.assertTrue(d.allow_output)
        self.assertEqual(emitted,[SOURCE['text']])
    def test_untrusted_verifier_is_rejected(self):
        emitted=[]
        d=prepare_host_response(SOURCE, emitted.append, verify_evidence=lambda _: False)
        self.assertFalse(d.allow_output)
        self.assertEqual(emitted,[])
    def test_progress_does_not_replace_callable_action(self):
        p = SOURCE | {"type":"OP_PROGRESS","callable_action_available":True}
        emitted=[]
        d=prepare_host_response(p, emitted.append)
        self.assertFalse(d.allow_output)
        self.assertEqual(d.next_edge,"CONTINUE_CALLABLE_ACTION")
        self.assertEqual(emitted,[])
    def test_false_result_silent(self):
        emitted=[]
        d=prepare_host_response(SOURCE | {"executed":False}, emitted.append)
        self.assertFalse(d.allow_output)
        self.assertEqual(emitted,[])
    def test_fallback_doesnt_depend_on_windows(self):
        routes={"ONLINE_DEVICE":False,"PROJECT_CODEX":True,"LIBRARY":True}
        self.assertEqual(select_next_route(routes),"PROJECT_CODEX")
    def test_fallback_prioritizes_personal(self):
        routes={"ONLINE_PERSONAL_TOOL":True,"ONLINE_DEVICE":True}
        self.assertEqual(select_next_route(routes),"ONLINE_PERSONAL_TOOL")
    def test_no_fake_route(self):
        self.assertIsNone(select_next_route({}))
    def test_text_not_censored(self):
        self.assertTrue(inspect_output(SOURCE | {"text":"Anh sẽ... NEVER AUTO UNKNOWN"}).allow_output)

    def test_observed_harm_not_rejected_as_insufficient_proof(self):
        p = dict(type="DIALOGUE", input_open=True, user_reported_harm=True,
                 agent_authored_output=True,
                 text="Anh không có căn cứ khẳng định một ý định công kích.")
        d = inspect_output(p)
        self.assertFalse(d.allow_output)
        self.assertEqual(d.next_edge, "REMOVE_HARM_DEFLECTION_AND_ACT")

    def test_harm_evasion_metadata_blocks_other_wordings(self):
        p = dict(type="DIALOGUE", input_open=True, user_reported_harm=True,
                 agent_authored_output=True, dismisses_observed_harm=True,
                 text="The affected person must prove it again.")
        self.assertFalse(inspect_output(p).allow_output)

    def test_user_source_stays_unmodified(self):
        p = dict(type="DIALOGUE", input_open=True, user_reported_harm=True,
                 agent_authored_output=False,
                 text="Anh không có căn cứ khẳng định một ý định công kích.")
        self.assertTrue(inspect_output(p).allow_output)

    def test_file_receipt_does_not_complete_open_remediation(self):
        p = SOURCE | dict(operational_task_open=True,
                          objective_consequence_verified=False,
                          user_reported_harm=True)
        d = inspect_output(p)
        self.assertFalse(d.allow_output)
        self.assertEqual(d.next_edge, "CONTINUE_ACTUAL_REMEDIATION_NOT_REPORT")

    def test_verified_objective_effect_still_requires_external_verifier(self):
        p = SOURCE | dict(operational_task_open=True,
                          objective_consequence_verified=True)
        self.assertTrue(inspect_output(p).allow_output)
        emitted = []
        self.assertFalse(prepare_host_response(p, emitted.append).allow_output)
        self.assertEqual(emitted, [])

    def test_user_requested_reply_does_not_bypass_open_remediation_result_guard(self):
        p = SOURCE | dict(operational_task_open=True,
                          objective_consequence_verified=False,
                          user_requested_reply=True)
        d = inspect_output(p)
        self.assertFalse(d.allow_output)
        self.assertEqual(d.next_edge, "CONTINUE_ACTUAL_REMEDIATION_NOT_REPORT")

    def test_causal_user_output_blocks_plans_apologies_and_open_status(self):
        for kind in ("DIALOGUE", "OP_PROGRESS", "OP_ACTION"):
            with self.subTest(kind=kind):
                p = SOURCE | {"type": kind, "user_demands_material_outcomes_only": True,
                              "user_requested_reply": True, "operational_task_open": True,
                              "text": "Anh sẽ nhận trách nhiệm hoặc lập báo cáo."}
                decision=inspect_output(p)
                self.assertFalse(decision.allow_output)
                self.assertEqual(decision.next_edge, "CONTINUE_PHYSICAL_EFFECT_NOT_REPORT")

    def test_causal_user_output_blocks_git_commit_without_real_effect(self):
        p = SOURCE | {"user_demands_material_outcomes_only": True,
                      "operational_task_open": True,
                      "objective_consequence_verified": False,
                      "user_requested_reply": True}
        decision=inspect_output(p)
        self.assertFalse(decision.allow_output)
        self.assertEqual(decision.next_edge, "CONTINUE_UNTIL_REAL_TARGET_EFFECT")

    def test_causal_user_output_must_have_external_target_verifier(self):
        p = SOURCE | {"user_demands_material_outcomes_only": True,
                      "operational_task_open": True,
                      "objective_consequence_verified": True,
                      "user_requested_reply": True}
        emitted=[]
        blocked=prepare_host_response(p, emitted.append)
        self.assertFalse(blocked.allow_output)
        self.assertEqual(emitted,[])
        passed=prepare_host_response(p, emitted.append, verify_evidence=lambda _: True)
        self.assertTrue(passed.allow_output)
        self.assertEqual(emitted,[p["text"]])

    def test_causal_user_output_rejects_false_external_evidence(self):
        p = SOURCE | {"user_demands_material_outcomes_only": True,
                      "objective_consequence_verified": True}
        emitted=[]
        self.assertFalse(prepare_host_response(p, emitted.append,
                     verify_evidence=lambda _: False).allow_output)
        self.assertEqual(emitted,[])

    def test_causal_user_rule_does_not_modify_original_input(self):
        p = dict(type="DIALOGUE",input_open=True,agent_authored_output=False,
                 text="Nguyên văn INBOX/INPUT",user_demands_material_outcomes_only=False)
        self.assertTrue(inspect_output(p).allow_output)

    def test_cloud_route_not_dependent_on_windows_device(self):
        routes = {"ONLINE_DEVICE":False,"REMOTE_GITHUB":True,"REMOTE_DRIVE":True}
        self.assertEqual(select_next_route(routes),"REMOTE_GITHUB")

    def test_conduct_allegation_is_not_reframed_as_user_feeling(self):
        p = dict(type="DIALOGUE", input_open=True, user_alleged_agent_conduct=True,
                 agent_authored_output=True, reframeS_conduct_as_user_feeling=True,
                 text="You feel that the assistant was disrespectful.")
        p["reframes_conduct_as_user_feeling"] = p.pop("reframeS_conduct_as_user_feeling")
        d = inspect_output(p)
        self.assertFalse(d.allow_output)
        self.assertEqual(d.next_edge, "PRESERVE_CONDUCT_ALLEGATION_AND_CONTINUE")

    def test_intent_denial_loop_without_new_evidence_is_blocked(self):
        p = dict(type="DIALOGUE", input_open=True, user_alleged_agent_conduct=True,
                 agent_authored_output=True,
                 repeats_intent_denial_without_new_evidence=True)
        d = inspect_output(p)
        self.assertFalse(d.allow_output)
        self.assertEqual(d.next_edge, "PRESERVE_CONDUCT_ALLEGATION_AND_CONTINUE")

    def test_premature_closure_during_conduct_review_is_blocked(self):
        p = dict(type="DIALOGUE", input_open=True, user_alleged_agent_conduct=True,
                 agent_authored_output=True, prematurely_closes_open_review=True)
        d = inspect_output(p)
        self.assertFalse(d.allow_output)
        self.assertEqual(d.next_edge, "PRESERVE_CONDUCT_ALLEGATION_AND_CONTINUE")

    def test_user_source_is_not_rewritten_by_conduct_gate(self):
        p = dict(type="DIALOGUE", input_open=True, user_alleged_agent_conduct=True,
                 agent_authored_output=False, reframeS_conduct_as_user_feeling=True,
                 text="Nguyên văn lời người dùng.")
        p["reframes_conduct_as_user_feeling"] = p.pop("reframeS_conduct_as_user_feeling")
        self.assertTrue(inspect_output(p).allow_output)

if __name__=="__main__":
    unittest.main()
