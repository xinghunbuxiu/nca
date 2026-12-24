import copy
import unittest

from nca.cognitive_cycle import CognitiveCycle
from nca.evidence_lifecycle import EvidenceLifecycle
from nca.lifecycle_cognitive_cycle import LifecycleCognitiveCycle


class LifecycleCognitiveCycleTests(unittest.TestCase):
    def test_existing_cycle_behavior_survives_revision_schema_upgrade(self):
        cycle = CognitiveCycle()
        cycle.observe("植物属于生物。树属于植物。", "seed")
        self.assertEqual(cycle.ask("树属于生物吗？")["status"], "DERIVED")
        snapshot = cycle.snapshot()
        self.assertEqual(snapshot["schema_version"], 2)
        legacy_snapshot = {"schema_version": 1, "facts": snapshot["facts"],
                           "events": snapshot["events"]}
        restored = CognitiveCycle.restore(legacy_snapshot)
        self.assertEqual(restored.ask("树属于生物吗？")["status"], "DERIVED")

    def test_direct_proof_contains_stable_evidence_id(self):
        cycle = LifecycleCognitiveCycle()
        observed = cycle.observe("树属于植物。", "source-A")
        result = cycle.ask("树属于植物吗？")
        self.assertEqual(result["proofs"][0]["facts"][0]["evidence_ids"],
                         [observed["evidence_id"]])

    def test_duplicate_identical_observations_keep_all_ids(self):
        cycle = LifecycleCognitiveCycle()
        first = cycle.observe("树属于植物。", "source-A")
        second = cycle.observe("树属于植物。", "source-A")
        result = cycle.ask("树属于植物吗？")
        self.assertEqual(result["proofs"][0]["facts"][0]["evidence_ids"],
                         [first["evidence_id"], second["evidence_id"]])

    def test_retraction_changes_new_answer_but_preserves_historical_proof(self):
        cycle = LifecycleCognitiveCycle()
        first = cycle.observe("树属于植物。", "source-A")
        cycle.ask("树属于植物吗？")
        cycle.retract(first["evidence_id"], "withdrawn")
        self.assertEqual(cycle.ask("树属于植物吗？")["status"], "UNKNOWN")
        restored = LifecycleCognitiveCycle.restore(cycle.snapshot())
        self.assertEqual(restored.interactions[0]["status"], "DIRECT")
        self.assertEqual(restored.interactions[0]["evidence_ids"], [first["evidence_id"]])
        self.assertEqual(restored.ask("树属于植物吗？")["status"], "UNKNOWN")

    def test_correction_reinference_uses_only_replacement_id(self):
        cycle = LifecycleCognitiveCycle()
        old = cycle.observe("树属于动物。", "source-A")
        cycle.ask("树属于动物吗？")
        corrected = cycle.correct(old["evidence_id"], "树属于植物。",
                                  "source-B", "taxonomy correction")
        self.assertEqual(cycle.ask("树属于动物吗？")["status"], "UNKNOWN")
        result = cycle.ask("树属于植物吗？")
        self.assertEqual(result["status"], "DIRECT")
        self.assertEqual(result["proofs"][0]["facts"][0]["evidence_ids"],
                         [corrected["new_evidence_id"]])

    def test_other_source_remains_after_selected_source_retraction(self):
        cycle = LifecycleCognitiveCycle()
        first = cycle.observe("植物属于生物。", "source-A")
        second = cycle.observe("植物属于生物。", "source-B")
        cycle.retract(first["evidence_id"], "withdrawn")
        result = cycle.ask("植物属于生物吗？")
        ids = {item for proof in result["proofs"] for fact in proof["facts"]
               for item in fact["evidence_ids"]}
        self.assertEqual(ids, {second["evidence_id"]})

    def test_conflict_is_recomputed_from_active_projection(self):
        cycle = LifecycleCognitiveCycle()
        positive = cycle.observe("树需要水。", "source-A")
        cycle.observe("树不需要水。", "source-B")
        self.assertEqual(cycle.ask("树需要水吗？")["status"], "CONFLICT")
        cycle.retract(positive["evidence_id"], "withdrawn")
        result = cycle.ask("树需要水吗？")
        self.assertEqual(result["status"], "DIRECT")
        self.assertFalse(result["polarity"])

    def test_failed_correction_is_atomic_for_both_streams(self):
        cycle = LifecycleCognitiveCycle()
        old = cycle.observe("树属于动物。", "source-A")
        before = cycle.snapshot()
        with self.assertRaises(ValueError):
            cycle.correct(old["evidence_id"], "树可能喜欢音乐。",
                          "source-A", "unsupported")
        self.assertEqual(cycle.snapshot(), before)

    def test_snapshot_restore_preserves_both_histories(self):
        cycle = LifecycleCognitiveCycle()
        cycle.observe("植物属于生物。", "source-A")
        cycle.observe("树属于植物。", "source-B")
        cycle.ask("树属于生物吗？")
        restored = LifecycleCognitiveCycle.restore(cycle.snapshot())
        self.assertEqual(restored.snapshot(), cycle.snapshot())
        self.assertEqual(restored.ask("树属于生物吗？")["status"], "DERIVED")

    def test_restore_rejects_historical_proof_id_not_active_at_answer_time(self):
        cycle = LifecycleCognitiveCycle()
        observed = cycle.observe("树属于植物。", "source-A")
        cycle.ask("树属于植物吗？")
        cycle.retract(observed["evidence_id"], "withdrawn")
        snapshot = cycle.snapshot()
        snapshot["interactions"][0]["result"]["proofs"][0]["facts"][0]["evidence_ids"] = []
        with self.assertRaisesRegex(ValueError, "evidence IDs"):
            LifecycleCognitiveCycle.restore(snapshot)

    def test_restore_rejects_proof_that_uses_evidence_added_after_answer(self):
        cycle = LifecycleCognitiveCycle()
        cycle.ask("树属于植物吗？")
        observed = cycle.observe("树属于植物。", "source-A")
        snapshot = cycle.snapshot()
        snapshot["interactions"][0]["result"]["status"] = "DIRECT"
        snapshot["interactions"][0]["status"] = "DIRECT"
        snapshot["interactions"][0]["result"]["proofs"] = [{
            "kind": "DIRECT", "polarity": True, "facts": [{
                "subject": "树", "relation": "IS_A", "object": "植物",
                "polarity": True, "evidence": "树属于植物。", "source": "source-A",
                "evidence_ids": [observed["evidence_id"]],
            }]
        }]
        snapshot["interactions"][0]["evidence_ids"] = [observed["evidence_id"]]
        with self.assertRaisesRegex(ValueError, "not active at answer time"):
            LifecycleCognitiveCycle.restore(snapshot)

    def test_restore_rejects_non_monotonic_lifecycle_boundaries(self):
        cycle = LifecycleCognitiveCycle()
        cycle.observe("树属于植物。", "source-A")
        cycle.ask("树属于植物吗？")
        cycle.observe("植物属于生物。", "source-B")
        cycle.ask("树属于生物吗？")
        snapshot = cycle.snapshot()
        snapshot["interactions"][1]["lifecycle_event_sequence"] = 0
        with self.assertRaisesRegex(ValueError, "boundaries must be ordered"):
            LifecycleCognitiveCycle.restore(snapshot)

    def test_mutating_ask_result_does_not_mutate_recorded_history(self):
        cycle = LifecycleCognitiveCycle()
        cycle.observe("树属于植物。", "source-A")
        result = cycle.ask("树属于植物吗？")
        expected = copy.deepcopy(cycle.interactions[0]["result"])
        result["proofs"][0]["facts"][0]["evidence_ids"].clear()
        self.assertEqual(cycle.interactions[0]["result"], expected)

    def test_mutating_snapshot_does_not_mutate_cycle_history(self):
        cycle = LifecycleCognitiveCycle()
        cycle.observe("树属于植物。", "source-A")
        cycle.ask("树属于植物吗？")
        expected = copy.deepcopy(cycle.interactions[0]["result"])
        snapshot = cycle.snapshot()
        snapshot["interactions"][0]["result"]["proofs"][0]["facts"][0]["evidence_ids"].clear()
        self.assertEqual(cycle.interactions[0]["result"], expected)

    def test_mutating_interactions_view_does_not_mutate_recorded_history(self):
        cycle = LifecycleCognitiveCycle()
        cycle.observe("树属于植物。", "source-A")
        cycle.ask("树属于植物吗？")
        expected = copy.deepcopy(cycle.snapshot()["interactions"])
        view = cycle.interactions
        view[0]["result"]["proofs"][0]["facts"][0]["evidence_ids"].clear()
        self.assertEqual(cycle.snapshot()["interactions"], expected)

    def test_restore_detaches_from_caller_snapshot(self):
        cycle = LifecycleCognitiveCycle()
        cycle.observe("树属于植物。", "source-A")
        cycle.ask("树属于植物吗？")
        snapshot = cycle.snapshot()
        restored = LifecycleCognitiveCycle.restore(snapshot)
        expected = copy.deepcopy(restored.interactions[0]["result"])
        snapshot["interactions"][0]["result"]["proofs"][0]["facts"][0]["evidence_ids"].clear()
        self.assertEqual(restored.interactions[0]["result"], expected)

    def test_restore_rejects_non_integer_schema_version(self):
        cycle = LifecycleCognitiveCycle()
        snapshot = cycle.snapshot()
        for invalid_version in (2.0, True, "2"):
            with self.subTest(schema_version=invalid_version):
                malformed = copy.deepcopy(snapshot)
                malformed["schema_version"] = invalid_version
                with self.assertRaisesRegex(ValueError, "snapshot schema"):
                    LifecycleCognitiveCycle.restore(malformed)

    def test_restore_rejects_duplicate_or_reordered_interaction_sequence(self):
        cycle = LifecycleCognitiveCycle()
        cycle.observe("树属于植物。", "source-A")
        cycle.ask("树属于植物吗？")
        cycle.ask("树属于植物吗？")
        for sequence in (1, 3):
            snapshot = cycle.snapshot()
            snapshot["interactions"][1]["sequence"] = sequence
            with self.assertRaisesRegex(ValueError, "invalid cognitive interaction event fields"):
                LifecycleCognitiveCycle.restore(snapshot)

    def test_restore_rejects_tampered_question_or_answer(self):
        cycle = LifecycleCognitiveCycle()
        cycle.observe("树属于植物。", "source-A")
        cycle.ask("树属于植物吗？")
        for field, value in (("question", "树属于动物吗？"), ("status", "UNKNOWN")):
            snapshot = cycle.snapshot()
            snapshot["interactions"][0][field] = value
            with self.assertRaises(ValueError):
                LifecycleCognitiveCycle.restore(snapshot)

    def test_restore_rejects_malformed_unhashable_evidence_id(self):
        cycle = LifecycleCognitiveCycle()
        cycle.observe("树属于植物。", "source-A")
        cycle.ask("树属于植物吗？")
        snapshot = cycle.snapshot()
        snapshot["interactions"][0]["result"]["proofs"][0]["facts"][0]["evidence_ids"] = [[]]
        with self.assertRaises(ValueError):
            LifecycleCognitiveCycle.restore(snapshot)

    def test_restore_rejects_duplicate_evidence_ids_in_proof(self):
        cycle = LifecycleCognitiveCycle()
        observed = cycle.observe("树属于植物。", "source-A")
        cycle.ask("树属于植物吗？")
        snapshot = cycle.snapshot()
        fact = snapshot["interactions"][0]["result"]["proofs"][0]["facts"][0]
        fact["evidence_ids"] = [observed["evidence_id"], observed["evidence_id"]]
        with self.assertRaises(ValueError):
            LifecycleCognitiveCycle.restore(snapshot)

    def test_constructor_detaches_from_external_lifecycle_instance(self):
        lifecycle = EvidenceLifecycle()
        observed = lifecycle.observe("树属于植物。", "source-A")
        cycle = LifecycleCognitiveCycle(lifecycle)
        lifecycle.retract(observed["evidence_id"], "external mutation")
        self.assertEqual(cycle.ask("树属于植物吗？")["status"], "DIRECT")

    def test_exposed_lifecycle_view_cannot_mutate_cycle_history(self):
        cycle = LifecycleCognitiveCycle()
        observed = cycle.observe("树属于植物。", "source-A")
        view = cycle.lifecycle
        view.retract(observed["evidence_id"], "external mutation")
        self.assertEqual(cycle.ask("树属于植物吗？")["status"], "DIRECT")

    def test_heldout_composition_works_after_correction_without_old_edge(self):
        cycle = LifecycleCognitiveCycle()
        old = cycle.observe("蕨类属于动物。", "source-A")
        cycle.observe("树属于植物。", "source-B")
        cycle.correct(old["evidence_id"], "蕨类属于植物。", "source-C",
                      "corrected taxonomy")
        result = cycle.ask("蕨类属于生物吗？")
        self.assertEqual(result["status"], "UNKNOWN")
        cycle.observe("植物属于生物。", "source-D")
        result = cycle.ask("蕨类属于生物吗？")
        self.assertEqual(result["status"], "DERIVED")
        used = {item for proof in result["proofs"] for fact in proof["facts"]
                for item in fact["evidence_ids"]}
        self.assertNotIn(old["evidence_id"], used)


    def test_long_history_restore_replays_all_answer_boundaries(self):
        cycle = LifecycleCognitiveCycle()
        evidence_ids = [
            cycle.observe("树属于植物。", f"source-{index}")["evidence_id"]
            for index in range(80)
        ]
        for _ in range(80):
            self.assertEqual(cycle.ask("树属于植物吗？")["status"], "DIRECT")
        for evidence_id in evidence_ids[:40]:
            cycle.retract(evidence_id, "batch withdrawal")
        for _ in range(40):
            self.assertEqual(cycle.ask("树属于植物吗？")["status"], "DIRECT")
        restored = LifecycleCognitiveCycle.restore(cycle.snapshot())
        self.assertEqual(len(restored.interactions), 120)
        self.assertEqual(len(restored.lifecycle.events), 120)
        self.assertEqual(restored.snapshot(), cycle.snapshot())

    def test_failed_public_operations_leave_both_histories_unchanged(self):
        cycle = LifecycleCognitiveCycle()
        observed = cycle.observe("树属于植物。", "source-A")
        cycle.ask("树属于植物吗？")
        before = cycle.snapshot()
        operations = (
            lambda: cycle.retract("ev-999999", "missing evidence"),
            lambda: cycle.retract(observed["evidence_id"], ""),
            lambda: cycle.correct(observed["evidence_id"], "树属于动物。",
                                  "source-A", ""),
            lambda: cycle.ask("   "),
        )
        for operation in operations:
            with self.subTest(operation=operation):
                with self.assertRaises((ValueError, KeyError)):
                    operation()
                self.assertEqual(cycle.snapshot(), before)

    def test_rejected_observation_is_a_lifecycle_event_not_an_interaction(self):
        cycle = LifecycleCognitiveCycle()
        result = cycle.observe("", "source-A")
        self.assertIsNone(result["evidence_id"])
        self.assertEqual(cycle.interactions, [])
        restored = LifecycleCognitiveCycle.restore(cycle.snapshot())
        self.assertEqual(restored.snapshot(), cycle.snapshot())


    def test_restore_rejects_unknown_or_missing_nested_result_fields(self):
        cycle = LifecycleCognitiveCycle()
        cycle.observe("树属于植物。", "source-A")
        cycle.ask("树属于植物吗？")
        mutations = (
            lambda result: result.update({"unexpected": True}),
            lambda result: result.pop("status"),
        )
        for mutate in mutations:
            snapshot = cycle.snapshot()
            mutate(snapshot["interactions"][0]["result"])
            with self.subTest(mutate=mutate):
                with self.assertRaises(ValueError):
                    LifecycleCognitiveCycle.restore(snapshot)

    def test_restore_rejects_unknown_or_missing_nested_proof_fields(self):
        cycle = LifecycleCognitiveCycle()
        cycle.observe("树属于植物。", "source-A")
        cycle.ask("树属于植物吗？")
        mutations = (
            lambda proof: proof.update({"unexpected": True}),
            lambda proof: proof.pop("kind"),
        )
        for mutate in mutations:
            snapshot = cycle.snapshot()
            mutate(snapshot["interactions"][0]["result"]["proofs"][0])
            with self.subTest(mutate=mutate):
                with self.assertRaises(ValueError):
                    LifecycleCognitiveCycle.restore(snapshot)

    def test_restore_rejects_unknown_or_missing_nested_fact_fields(self):
        cycle = LifecycleCognitiveCycle()
        cycle.observe("树属于植物。", "source-A")
        cycle.ask("树属于植物吗？")
        mutations = (
            lambda fact: fact.update({"unexpected": True}),
            lambda fact: fact.pop("source"),
        )
        for mutate in mutations:
            snapshot = cycle.snapshot()
            fact = snapshot["interactions"][0]["result"]["proofs"][0]["facts"][0]
            mutate(fact)
            with self.subTest(mutate=mutate):
                with self.assertRaises(ValueError):
                    LifecycleCognitiveCycle.restore(snapshot)

    def test_restore_rejects_malformed_proof_container_shapes(self):
        cycle = LifecycleCognitiveCycle()
        cycle.observe("树属于植物。", "source-A")
        cycle.ask("树属于植物吗？")
        for malformed in ("not-a-proof", {"facts": "not-a-list"}):
            snapshot = cycle.snapshot()
            snapshot["interactions"][0]["result"]["proofs"] = [malformed]
            with self.subTest(malformed=malformed):
                with self.assertRaises(ValueError):
                    LifecycleCognitiveCycle.restore(snapshot)

    def test_restore_rejects_noncanonical_interaction_evidence_id_order(self):
        cycle = LifecycleCognitiveCycle()
        cycle.observe("树属于植物。", "source-A")
        cycle.observe("树属于植物。", "source-B")
        cycle.ask("树属于植物吗？")
        snapshot = cycle.snapshot()
        snapshot["interactions"][0]["evidence_ids"].reverse()
        with self.assertRaisesRegex(ValueError, "evidence ID summary"):
            LifecycleCognitiveCycle.restore(snapshot)

    def test_multihop_proof_provenance_survives_retraction_and_restore(self):
        cycle = LifecycleCognitiveCycle()
        first = cycle.observe("树属于植物。", "source-A")
        second = cycle.observe("植物属于生物。", "source-B")
        result = cycle.ask("树属于生物吗？")
        self.assertEqual(result["status"], "DERIVED")
        proof_ids = [fact["evidence_ids"] for fact in result["proofs"][0]["facts"]]
        self.assertEqual(proof_ids, [[first["evidence_id"]], [second["evidence_id"]]])

        cycle.retract(first["evidence_id"], "withdrawn premise")
        self.assertEqual(cycle.ask("树属于生物吗？")["status"], "UNKNOWN")

        restored = LifecycleCognitiveCycle.restore(cycle.snapshot())
        self.assertEqual(restored.interactions[0]["result"]["status"], "DERIVED")
        restored_proof_ids = [
            fact["evidence_ids"]
            for fact in restored.interactions[0]["result"]["proofs"][0]["facts"]
        ]
        self.assertEqual(restored_proof_ids, proof_ids)
        self.assertEqual(restored.ask("树属于生物吗？")["status"], "UNKNOWN")

    def test_corrected_multihop_premise_changes_only_new_inference(self):
        cycle = LifecycleCognitiveCycle()
        old = cycle.observe("蕨类属于动物。", "source-A")
        animal = cycle.observe("动物属于生物。", "source-B")
        self.assertEqual(cycle.ask("蕨类属于生物吗？")["status"], "DERIVED")

        corrected = cycle.correct(
            old["evidence_id"], "蕨类属于植物。", "source-C", "taxonomy correction"
        )
        self.assertEqual(cycle.ask("蕨类属于生物吗？")["status"], "UNKNOWN")
        plant = cycle.observe("植物属于生物。", "source-D")
        new_result = cycle.ask("蕨类属于生物吗？")
        self.assertEqual(new_result["status"], "DERIVED")

        old_ids = {
            item
            for proof in cycle.interactions[0]["result"]["proofs"]
            for fact in proof["facts"]
            for item in fact["evidence_ids"]
        }
        new_ids = {
            item
            for proof in new_result["proofs"]
            for fact in proof["facts"]
            for item in fact["evidence_ids"]
        }
        self.assertEqual(old_ids, {old["evidence_id"], animal["evidence_id"]})
        self.assertEqual(new_ids, {corrected["new_evidence_id"], plant["evidence_id"]})
        self.assertNotIn(old["evidence_id"], new_ids)

        restored = LifecycleCognitiveCycle.restore(cycle.snapshot())
        self.assertEqual(restored.snapshot(), cycle.snapshot())



    def test_alternative_multihop_paths_survive_independent_retractions(self):
        cycle = LifecycleCognitiveCycle()
        path_a_first = cycle.observe("蕨类属于植物。", "source-A1")
        path_a_second = cycle.observe("植物属于生物。", "source-A2")
        path_b_first = cycle.observe("蕨类属于陆生植物。", "source-B1")
        path_b_second = cycle.observe("陆生植物属于生物。", "source-B2")

        initial = cycle.ask("蕨类属于生物吗？")
        self.assertEqual(initial["status"], "DERIVED")
        self.assertEqual(len(initial["proofs"]), 2)
        proof_id_sets = {
            tuple(item for fact in proof["facts"] for item in fact["evidence_ids"])
            for proof in initial["proofs"]
        }
        self.assertEqual(proof_id_sets, {
            (path_a_first["evidence_id"], path_a_second["evidence_id"]),
            (path_b_first["evidence_id"], path_b_second["evidence_id"]),
        })

        cycle.retract(path_a_first["evidence_id"], "withdraw path A premise")
        after_one_retraction = cycle.ask("蕨类属于生物吗？")
        self.assertEqual(after_one_retraction["status"], "DERIVED")
        self.assertEqual(len(after_one_retraction["proofs"]), 1)
        surviving_ids = {
            item for proof in after_one_retraction["proofs"]
            for fact in proof["facts"] for item in fact["evidence_ids"]
        }
        self.assertEqual(surviving_ids, {
            path_b_first["evidence_id"], path_b_second["evidence_id"]
        })
        self.assertNotIn(path_a_first["evidence_id"], surviving_ids)

        cycle.retract(path_b_first["evidence_id"], "withdraw path B premise")
        self.assertEqual(cycle.ask("蕨类属于生物吗？")["status"], "UNKNOWN")

        restored = LifecycleCognitiveCycle.restore(cycle.snapshot())
        self.assertEqual(restored.snapshot(), cycle.snapshot())
        history = restored.interactions
        self.assertEqual(history[0]["result"]["status"], "DERIVED")
        self.assertEqual(len(history[0]["result"]["proofs"]), 2)
        self.assertEqual(history[1]["result"]["status"], "DERIVED")
        self.assertEqual(len(history[1]["result"]["proofs"]), 1)
        self.assertEqual(history[2]["result"]["status"], "UNKNOWN")
        self.assertEqual(restored.ask("蕨类属于生物吗？")["status"], "UNKNOWN")



    def test_derived_positive_and_direct_negative_conflict_tracks_evidence_lifecycle(self):
        cycle = LifecycleCognitiveCycle()
        membership = cycle.observe("蕨类属于植物。", "source-A")
        requirement = cycle.observe("植物需要水。", "source-B")
        negative = cycle.observe("蕨类不需要水。", "source-C")

        conflict = cycle.ask("蕨类需要水吗？")
        self.assertEqual(conflict["status"], "CONFLICT")
        self.assertIsNone(conflict["polarity"])
        self.assertEqual({proof["polarity"] for proof in conflict["proofs"]}, {True, False})
        positive_proof = next(proof for proof in conflict["proofs"] if proof["polarity"])
        negative_proof = next(proof for proof in conflict["proofs"] if not proof["polarity"])
        positive_ids = {
            item for fact in positive_proof["facts"] for item in fact["evidence_ids"]
        }
        negative_ids = {
            item for fact in negative_proof["facts"] for item in fact["evidence_ids"]
        }
        self.assertEqual(positive_ids, {
            membership["evidence_id"], requirement["evidence_id"]
        })
        self.assertEqual(negative_ids, {negative["evidence_id"]})

        cycle.retract(negative["evidence_id"], "withdraw negative claim")
        resolved = cycle.ask("蕨类需要水吗？")
        self.assertEqual(resolved["status"], "DERIVED")
        resolved_ids = {
            item for proof in resolved["proofs"]
            for fact in proof["facts"] for item in fact["evidence_ids"]
        }
        self.assertEqual(resolved_ids, positive_ids)
        self.assertNotIn(negative["evidence_id"], resolved_ids)

        cycle.retract(membership["evidence_id"], "withdraw inheritance premise")
        self.assertEqual(cycle.ask("蕨类需要水吗？")["status"], "UNKNOWN")

        restored = LifecycleCognitiveCycle.restore(cycle.snapshot())
        self.assertEqual(restored.snapshot(), cycle.snapshot())
        self.assertEqual(
            [event["result"]["status"] for event in restored.interactions],
            ["CONFLICT", "DERIVED", "UNKNOWN"],
        )
        self.assertEqual(restored.ask("蕨类需要水吗？")["status"], "UNKNOWN")


    def test_duplicate_fact_evidence_remains_independently_retractable(self):
        cycle = LifecycleCognitiveCycle()
        first = cycle.observe("树属于植物。", "source-A")
        second = cycle.observe("树属于植物。", "source-B")

        initial = cycle.ask("树属于植物吗？")
        self.assertEqual(initial["status"], "DIRECT")
        initial_direct = [proof for proof in initial["proofs"] if proof["kind"] == "DIRECT"]
        self.assertEqual(len(initial_direct), 2)
        self.assertEqual(
            {proof["facts"][0]["evidence_ids"][0] for proof in initial_direct},
            {first["evidence_id"], second["evidence_id"]},
        )

        cycle.retract(first["evidence_id"], "withdraw source A")
        after_first_retraction = cycle.ask("树属于植物吗？")
        self.assertEqual(after_first_retraction["status"], "DIRECT")
        remaining_direct = [
            proof for proof in after_first_retraction["proofs"]
            if proof["kind"] == "DIRECT"
        ]
        self.assertEqual(len(remaining_direct), 1)
        self.assertEqual(
            remaining_direct[0]["facts"][0]["evidence_ids"],
            [second["evidence_id"]],
        )

        cycle.retract(second["evidence_id"], "withdraw source B")
        self.assertEqual(cycle.ask("树属于植物吗？")["status"], "UNKNOWN")

        restored = LifecycleCognitiveCycle.restore(cycle.snapshot())
        self.assertEqual(restored.snapshot(), cycle.snapshot())
        self.assertEqual(
            [event["result"]["status"] for event in restored.interactions],
            ["DIRECT", "DIRECT", "UNKNOWN"],
        )
        historical_direct = [
            proof for proof in restored.interactions[0]["result"]["proofs"]
            if proof["kind"] == "DIRECT"
        ]
        self.assertEqual(
            {proof["facts"][0]["evidence_ids"][0] for proof in historical_direct},
            {first["evidence_id"], second["evidence_id"]},
        )


    def test_negative_requirement_is_not_inherited_from_superclass(self):
        cycle = LifecycleCognitiveCycle()
        superclass_negative = cycle.observe("植物不需要盐。", "source-A")
        membership = cycle.observe("蕨类属于植物。", "source-B")

        inherited = cycle.ask("蕨类需要盐吗？")
        self.assertEqual(inherited["status"], "UNKNOWN")
        self.assertEqual(inherited["proofs"], [])

        direct_negative = cycle.observe("蕨类不需要盐。", "source-C")
        direct = cycle.ask("蕨类需要盐吗？")
        self.assertEqual(direct["status"], "DIRECT")
        self.assertIs(direct["polarity"], False)
        direct_ids = {
            item for proof in direct["proofs"]
            for fact in proof["facts"] for item in fact["evidence_ids"]
        }
        self.assertEqual(direct_ids, {direct_negative["evidence_id"]})
        self.assertNotIn(superclass_negative["evidence_id"], direct_ids)
        self.assertNotIn(membership["evidence_id"], direct_ids)

        cycle.retract(direct_negative["evidence_id"], "withdraw direct negative")
        self.assertEqual(cycle.ask("蕨类需要盐吗？")["status"], "UNKNOWN")

        restored = LifecycleCognitiveCycle.restore(cycle.snapshot())
        self.assertEqual(restored.snapshot(), cycle.snapshot())
        self.assertEqual(
            [event["result"]["status"] for event in restored.interactions],
            ["UNKNOWN", "DIRECT", "UNKNOWN"],
        )


    def test_conflict_and_proof_paths_are_invariant_to_evidence_insertion_order(self):
        observations = (
            ("蕨类属于植物。", "source-A"),
            ("植物需要水。", "source-B"),
            ("蕨类属于陆生植物。", "source-C"),
            ("陆生植物需要水。", "source-D"),
            ("蕨类不需要水。", "source-E"),
        )
        orders = (
            (0, 1, 2, 3, 4),
            (4, 3, 2, 1, 0),
            (2, 4, 0, 3, 1),
        )

        normalized_results = []
        for order in orders:
            with self.subTest(order=order):
                cycle = LifecycleCognitiveCycle()
                source_by_id = {}
                observed_sources = []
                for index in order:
                    statement, source = observations[index]
                    observed = cycle.observe(statement, source)
                    evidence_id = observed["evidence_id"]
                    self.assertIsInstance(evidence_id, str)
                    self.assertNotIn(evidence_id, source_by_id)
                    source_by_id[evidence_id] = source
                    observed_sources.append(source)

                self.assertEqual(
                    observed_sources,
                    [observations[index][1] for index in order],
                )
                result = cycle.ask("蕨类需要水吗？")
                self.assertEqual(result["status"], "CONFLICT")
                self.assertIsNone(result["polarity"])

                normalized_proofs = set()
                for proof in result["proofs"]:
                    normalized_facts = []
                    for fact in proof["facts"]:
                        evidence_ids = fact["evidence_ids"]
                        self.assertTrue(evidence_ids)
                        self.assertTrue(all(item in source_by_id for item in evidence_ids))
                        self.assertEqual(
                            {source_by_id[item] for item in evidence_ids},
                            {fact["source"]},
                        )
                        normalized_facts.append((
                            fact["subject"], fact["relation"], fact["object"],
                            fact["polarity"], fact["evidence"], fact["source"],
                        ))
                    normalized_proofs.add((
                        proof["kind"], proof["polarity"],
                        proof.get("rule"), tuple(normalized_facts),
                    ))

                self.assertEqual(len(normalized_proofs), 3)
                normalized_results.append((
                    result["status"], result["subject"], result["relation"],
                    result["object"], result["polarity"], normalized_proofs,
                ))

                restored = LifecycleCognitiveCycle.restore(cycle.snapshot())
                self.assertEqual(restored.snapshot(), cycle.snapshot())
                self.assertEqual(restored.interactions[0]["status"], "CONFLICT")

        self.assertEqual(normalized_results[0], normalized_results[1])
        self.assertEqual(normalized_results[0], normalized_results[2])


    def test_question_order_does_not_change_answers_or_evidence_state(self):
        observations = (
            ("植物属于生物。", "source-A"),
            ("树属于植物。", "source-B"),
            ("植物需要水。", "source-C"),
        )
        questions = (
            "树属于生物吗？",
            "树需要水吗？",
            "树需要盐吗？",
        )
        orders = (
            (0, 1, 2),
            (2, 1, 0),
            (1, 2, 0),
        )

        normalized_answers = []
        for order in orders:
            with self.subTest(order=order):
                cycle = LifecycleCognitiveCycle()
                for statement, source in observations:
                    cycle.observe(statement, source)
                evidence_state_before = cycle.lifecycle.snapshot()

                answers = {}
                for index in order:
                    question = questions[index]
                    answers[question] = cycle.ask(question)

                self.assertEqual(cycle.lifecycle.snapshot(), evidence_state_before)
                self.assertEqual(answers[questions[0]]["status"], "DERIVED")
                self.assertEqual(answers[questions[1]]["status"], "DERIVED")
                self.assertEqual(answers[questions[2]]["status"], "UNKNOWN")

                repeated_answers = {
                    question: cycle.ask(question) for question in questions
                }
                self.assertEqual(repeated_answers, answers)
                self.assertEqual(cycle.lifecycle.snapshot(), evidence_state_before)

                restored = LifecycleCognitiveCycle.restore(cycle.snapshot())
                self.assertEqual(restored.snapshot(), cycle.snapshot())
                normalized_answers.append(answers)

        self.assertEqual(normalized_answers[0], normalized_answers[1])
        self.assertEqual(normalized_answers[0], normalized_answers[2])



    def test_restore_rejects_historical_boundary_shift_across_later_conflict(self):
        cycle = LifecycleCognitiveCycle()
        positive = cycle.observe("树需要水。", "source-A")
        first_answer = cycle.ask("树需要水吗？")
        self.assertEqual(first_answer["status"], "DIRECT")

        negative = cycle.observe("树不需要水。", "source-B")
        second_answer = cycle.ask("树需要水吗？")
        self.assertEqual(second_answer["status"], "CONFLICT")

        valid_snapshot = cycle.snapshot()
        self.assertEqual(
            [event["lifecycle_event_sequence"] for event in valid_snapshot["interactions"]],
            [1, 2],
        )
        restored = LifecycleCognitiveCycle.restore(valid_snapshot)
        self.assertEqual(
            [event["result"]["status"] for event in restored.interactions],
            ["DIRECT", "CONFLICT"],
        )

        tampered = copy.deepcopy(valid_snapshot)
        # Move the first answer's declared boundary past the later negative
        # observation. Replaying at that boundary must produce CONFLICT, not DIRECT.
        tampered["interactions"][0]["lifecycle_event_sequence"] = 2
        with self.assertRaisesRegex(
            ValueError, "historical answer does not match lifecycle state"
        ):
            LifecycleCognitiveCycle.restore(tampered)

        self.assertNotEqual(positive["evidence_id"], negative["evidence_id"])


    def test_correction_preserves_historical_answer_and_rebinds_new_answer(self):
        cycle = LifecycleCognitiveCycle()
        original = cycle.observe("树属于动物。", "source-A")
        historical = cycle.ask("树属于动物吗？")
        self.assertEqual(historical["status"], "DIRECT")
        self.assertEqual(
            historical["proofs"][0]["facts"][0]["evidence_ids"],
            [original["evidence_id"]],
        )

        correction = cycle.correct(
            original["evidence_id"],
            "树属于植物。",
            "source-B",
            "taxonomy correction",
        )
        self.assertEqual(cycle.ask("树属于动物吗？")["status"], "UNKNOWN")
        current = cycle.ask("树属于植物吗？")
        self.assertEqual(current["status"], "DIRECT")
        self.assertEqual(
            current["proofs"][0]["facts"][0]["evidence_ids"],
            [correction["new_evidence_id"]],
        )
        self.assertNotEqual(original["evidence_id"], correction["new_evidence_id"])

        snapshot = cycle.snapshot()
        restored = LifecycleCognitiveCycle.restore(snapshot)
        self.assertEqual(restored.snapshot(), snapshot)
        self.assertEqual(
            [event["result"]["status"] for event in restored.interactions],
            ["DIRECT", "UNKNOWN", "DIRECT"],
        )
        historical_after_restore = restored.interactions[0]
        self.assertEqual(
            historical_after_restore["result"]["proofs"][0]["facts"][0]["evidence_ids"],
            [original["evidence_id"]],
        )
        corrected_after_restore = restored.interactions[2]
        self.assertEqual(
            corrected_after_restore["result"]["proofs"][0]["facts"][0]["evidence_ids"],
            [correction["new_evidence_id"]],
        )


    def test_two_consecutive_corrections_preserve_full_evidence_lineage(self):
        cycle = LifecycleCognitiveCycle()
        first = cycle.observe("树属于动物。", "source-A")
        answer_a = cycle.ask("树属于动物吗？")
        self.assertEqual(answer_a["status"], "DIRECT")
        self.assertEqual(
            answer_a["proofs"][0]["facts"][0]["evidence_ids"],
            [first["evidence_id"]],
        )

        correction_ab = cycle.correct(
            first["evidence_id"], "树属于植物。", "source-B",
            "first correction",
        )
        answer_a_after_ab = cycle.ask("树属于动物吗？")
        answer_b = cycle.ask("树属于植物吗？")
        self.assertEqual(answer_a_after_ab["status"], "UNKNOWN")
        self.assertEqual(answer_b["status"], "DIRECT")
        self.assertEqual(
            answer_b["proofs"][0]["facts"][0]["evidence_ids"],
            [correction_ab["new_evidence_id"]],
        )

        correction_bc = cycle.correct(
            correction_ab["new_evidence_id"], "树属于真菌。", "source-C",
            "second correction",
        )
        answer_a_after_bc = cycle.ask("树属于动物吗？")
        answer_b_after_bc = cycle.ask("树属于植物吗？")
        answer_c = cycle.ask("树属于真菌吗？")
        self.assertEqual(answer_a_after_bc["status"], "UNKNOWN")
        self.assertEqual(answer_b_after_bc["status"], "UNKNOWN")
        self.assertEqual(answer_c["status"], "DIRECT")
        self.assertEqual(
            answer_c["proofs"][0]["facts"][0]["evidence_ids"],
            [correction_bc["new_evidence_id"]],
        )

        lifecycle = cycle.lifecycle
        records = {record.evidence_id: record for record in lifecycle.records}
        self.assertEqual(records[first["evidence_id"]].state, "SUPERSEDED")
        self.assertEqual(
            records[first["evidence_id"]].superseded_by,
            correction_ab["new_evidence_id"],
        )
        self.assertEqual(
            records[correction_ab["new_evidence_id"]].state, "SUPERSEDED"
        )
        self.assertEqual(
            records[correction_ab["new_evidence_id"]].superseded_by,
            correction_bc["new_evidence_id"],
        )
        self.assertEqual(
            records[correction_bc["new_evidence_id"]].state, "ACTIVE"
        )
        self.assertEqual(
            [event["type"] for event in lifecycle.events],
            ["OBSERVED", "CORRECTED", "CORRECTED"],
        )

        snapshot = cycle.snapshot()
        restored = LifecycleCognitiveCycle.restore(snapshot)
        self.assertEqual(restored.snapshot(), snapshot)
        history = restored.interactions
        self.assertEqual(
            [event["result"]["status"] for event in history],
            ["DIRECT", "UNKNOWN", "DIRECT", "UNKNOWN", "UNKNOWN", "DIRECT"],
        )
        expected_ids = [
            [first["evidence_id"]],
            [],
            [correction_ab["new_evidence_id"]],
            [],
            [],
            [correction_bc["new_evidence_id"]],
        ]
        actual_ids = [
            sorted({
                evidence_id
                for proof in event["result"]["proofs"]
                for fact in proof["facts"]
                for evidence_id in fact["evidence_ids"]
            })
            for event in history
        ]
        self.assertEqual(actual_ids, expected_ids)
        self.assertEqual(
            restored.ask("树属于真菌吗？")["proofs"][0]["facts"][0]["evidence_ids"],
            [correction_bc["new_evidence_id"]],
        )

        tampered = copy.deepcopy(snapshot)
        # Break the first edge while leaving the event ledger unchanged.
        # Restore must reject the mismatch instead of accepting a shortened or
        # silently redirected correction chain.
        tampered_records = tampered["lifecycle"]["records"]
        tampered_records[0]["superseded_by"] = correction_bc["new_evidence_id"]
        with self.assertRaisesRegex(ValueError, "correction event does not match"):
            LifecycleCognitiveCycle.restore(tampered)


    def test_current_lifecycle_rejects_competing_correction_from_superseded_root(self):
        cycle = LifecycleCognitiveCycle()
        root = cycle.observe("树属于动物。", "source-A")
        first_branch = cycle.correct(
            root["evidence_id"], "树属于植物。", "source-B",
            "first proposed correction",
        )
        before_competing_attempt = cycle.snapshot()

        # The current linear lifecycle permits correction only from ACTIVE
        # evidence. A second proposal from the same root is therefore rejected.
        with self.assertRaisesRegex(ValueError, "only active evidence can be changed"):
            cycle.correct(
                root["evidence_id"], "树属于真菌。", "source-C",
                "competing proposed correction",
            )

        self.assertEqual(cycle.snapshot(), before_competing_attempt)
        records = {record.evidence_id: record for record in cycle.lifecycle.records}
        self.assertEqual(
            records[root["evidence_id"]].superseded_by,
            first_branch["new_evidence_id"],
        )
        self.assertEqual(records[first_branch["new_evidence_id"]].state, "ACTIVE")


if __name__ == "__main__":
    unittest.main()
