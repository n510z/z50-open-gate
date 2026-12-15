"""S226 regression tests: S214 +28 counter divergence forensics, Unicorn models, and 0x24070D08 width check."""

import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

import s226_alt_profiles as alt
import s226_s214_gap as gap


class S214ForensicsAndD08Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.result, cls.out_path = gap.run_all(out_dir=Path(tmp.name))

    def test_physical_s214_invariants(self):
        f = self.result["s214_physical_forensics"]
        self.assertEqual(f["samples_total"], 26)
        self.assertTrue(f["frozen_workers_all_26"])
        self.assertTrue(f["frozen_request_all_26"])
        self.assertTrue(f["zero_pending_decrements_consistent"])
        self.assertEqual(f["pending_minus_sequence_values"], [3, 4])
        self.assertIsNone(f["decrement_count_observed"])
        self.assertEqual(len(f["queue_drops_with_unchanged_sampled_pending"]), 1)
        ev = f["queue_drops_with_unchanged_sampled_pending"][0]
        self.assertEqual(ev["iip"], [61, 60])
        self.assertEqual(ev["pending"], [79, 79])
        # Poll-order inversions where lists was read before pending
        self.assertEqual(len(f["sequential_usb_poll_inversions"]), 2)
        # Rate signature: ~4.87 Hz alloc, ~3.88 Hz IIP growth, ~0.993 Hz (~1.00 s) gap growth
        rates = f["ols_rates_hz"]
        self.assertAlmostEqual(rates["pending"], rates["sequence"], delta=0.05)
        self.assertAlmostEqual(rates["pending_minus_iip"], 0.9935, delta=0.02)
        self.assertAlmostEqual(f["inverse_gap_slope_s_per_count"], 1.0066, delta=0.02)
        # Exact 25p audio cadence (48000 / 25 = 1920 stereo pairs/frame)
        self.assertEqual(f["mov_audio_stereo_pairs_per_frame"], [1920.0])

    def test_unicorn_models_separate_hypotheses(self):
        m = self.result["unicorn_models"]
        # Model A (slow IIP alone) cannot produce gap +28
        self.assertFalse(m["model_A_slow_iip_only"]["matches_s214_gap_28"])
        self.assertEqual(m["model_A_slow_iip_only"]["final"]["gap"], 0)
        # Model B (stalled bit 1 + 1 Hz IIP dequeue) matches all three S214 milestones exactly
        self.assertTrue(m["model_B_stalled_bit1_plus_1hz_iip_dequeue"]["fitted_milestones"])
        ms = m["model_B_stalled_bit1_plus_1hz_iip_dequeue"]["milestones"]
        self.assertEqual(ms["seq_25"]["gap"], 8)
        self.assertEqual(ms["seq_74"]["gap"], 18)
        self.assertEqual(ms["seq_123"]["gap"], 28)
        # Model C (bounded bit-1 delay) caps gap at bounded lag
        self.assertFalse(m["model_C_bounded_bit1_delay"]["matches_s214_gap_28"])
        self.assertLessEqual(m["model_C_bounded_bit1_delay"]["final"]["max_gap"], 6)

    def test_d08_8bit_macroblock_width_boundary(self):
        rows = self.result["avc_d08_8bit_width_check"]
        # Widths <= 4096 fit in 8-bit (w_mb - 1 <= 0xFF)
        for row in rows:
            w,h = row["size"]
            self.assertEqual(row["overflows_8bit_w_mb"], w>4096)
            self.assertEqual(row["size_match"], w<=4096)
            self.assertEqual(row["d08_reg_8bit"],alt.d08_pack(w,h)["reg_hex"])
        # Width 4176 (w_mb=261, w_mb-1=0x104) overflows 8-bit field to w_mb=5 (80 px)
        r4176 = next(r for r in rows if r["size"]==[4176,2784])
        self.assertEqual(r4176["fun_104d5842_computed_bytes"],334080)
        self.assertTrue(r4176["overflows_8bit_w_mb"])
        self.assertEqual(r4176["decoded_w_mb"], 5)
        self.assertFalse(r4176["size_match"])

    def test_artifact_written(self):
        self.assertTrue(Path(self.out_path).is_file())


class AltProfilesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.res = alt.run(out_path=Path(tmp.name)/"profiles.json")

    def test_open_gate_offset_zero_layout_only(self):
        by_label = {r["label"]: r for r in self.res["open_gate_ladder"]}
        # 3984x2656 with offset_x=0 keeps stock 4K pitch (3984), <16 MiB, exact 8-bit d08
        og2 = by_label["OG-2 3984x2656 off=0 (stock pitch)"]
        self.assertEqual(og2["pitch"], 3984)
        self.assertEqual(og2["offset_x"], 0)
        self.assertTrue(og2["estimated_layout_fits_34_slots"])
        self.assertEqual(og2["row_slack"],0)
        self.assertEqual(og2["max_ring_slots_in_2d"],39)
        self.assertEqual(og2["guard_40_slot_slack"],-14352384)
        self.assertFalse(og2["input_geometry_executed"])
        self.assertLess(og2["est_h264_ms_4k30_worst"], 40.0)
        # 4096x2704 with offset_x=0 stays <=4096 pitch, <16 MiB, exact 8-bit d08=0xFF
        og5a = by_label["OG-5a 4096x2704 off=0 (<16 MiB w/+16, pitch=4096, d08=0xFF)"]
        self.assertEqual(og5a["pitch"], 4096)
        self.assertTrue(og5a["estimated_layout_fits_34_slots"])
        self.assertFalse(og5a["exact_3_2"])
        self.assertEqual(og5a["d08_reg_hex"].lower(),"0xa8ff")
        self.assertEqual(og5a["d08_w_mb_eff"], 256)
        # 4176x2176 clean probe still overflows 8-bit d08 to w_mb=5
        og4 = by_label["OG-4 4176x2176 off=128 (clean >4096 probe on 4000x2688)"]
        self.assertFalse(og4["d08_exact_8bit"])
        self.assertEqual(og4["d08_w_mb_eff"], 5)

    def test_high_fps_and_scope_bounds(self):
        by_label = {r["label"]: r for r in self.res["high_fps_and_scope"]}
        f32 = by_label["FPS-1 3840x2160 32.00p (candidate)"]
        self.assertTrue(f32["pcm_exact_integer_frame"])
        self.assertEqual(f32["pcm_bytes_per_gop"], 96000)
        self.assertEqual(f32["timer_50mhz_reload"], 1562500)
        self.assertTrue(f32["avc_regs"]["twice_c84_ge_mb"])
        # 35p has non-integer PCM pairs/frame
        f35 = by_label["FPS-2 3840x2160 35.00p (non-integer PCM!)"]
        self.assertFalse(f35["pcm_exact_integer_frame"])
        # Projection based on the slowest sampled 4K30 interval.
        s40 = by_label["FPS-5 3840x1600 40.00p (2.40:1 Scope, L5.1!)"]
        self.assertEqual(s40["level"], 51)
        self.assertTrue(s40["within_level_mbps"])
        self.assertTrue(s40["tg_fits_3174"])
        self.assertAlmostEqual(s40["h264_margin_ms_worst"], 6.21, delta=0.01)
        self.assertTrue(s40["note_height_lt_2160_level_hook"])
        # 48p does NOT fit stock 3174 rows, DOES fit 2400-row Scope readout
        self.assertFalse(by_label["FPS-6a 3840x1600 48.00p (stock 3174 rows -> TG -114!)"]["tg_fits_3174"])
        crop=by_label["FPS-6b 3840x1600 48.00p (cropped 2400-row readout -> TG +660!)"]
        self.assertFalse(crop["tg_fits_3174"])
        self.assertTrue(crop["window_fits_before_blanking"])

    def test_minimal_32p_stock_bytes_all_verified(self):
        rows = self.res["minimal_32p_patch_verification"]
        self.assertEqual(len(rows), 17)
        self.assertTrue(all(r["verified_in_wi"] for r in rows))
        self.assertFalse(self.res["literal_17_rows_complete"])
        self.assertEqual(len(self.res["offline_shadow_table_pairs"]),7)
        self.assertEqual(self.res["offline_shadow_table_pairs"][2],(32000,1000))


if __name__ == "__main__":
    unittest.main()
