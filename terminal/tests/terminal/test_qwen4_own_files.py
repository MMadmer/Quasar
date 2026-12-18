"""A Qwen4-35B-A3B GGUF of the person's own: the model, its PLE table and its picture reader are recognised by their headers, under any name,
and a second own model never takes the prepared files of the first one."""

from __future__ import annotations

import argparse
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import setup                                                    # noqa: E402
from quasar_cli.launch import modelstate, runner, settings      # noqa: E402
from quasar_control import drafter_source, model_scan, models, prepared_files, qwen4_family, qwen4_own_files, vram_fit   # noqa: E402
from quasar_control.profiles import ProfileError                # noqa: E402

TABLE = "per_layer_token_embd.weight"
BLOCK = {"expert": (42, 64, 18), "table": (8, 320, 340)}        # ggml type, elements, bytes


def gguf(*, model=True, table=False, blocks=40, experts=256) -> bytes:
    """A small GGUF: a model of the given shape, a PLE table, or both in one file."""
    def string(value):
        raw = value.encode()
        return struct.pack("<Q", len(raw)) + raw
    number = lambda value: struct.pack("<I", value)                                          # noqa: E731
    pairs = [("general.architecture", 8, string("qwen4exp")), ("qwen4exp.block_count", 4, number(blocks)),
             ("qwen4exp.expert_count", 4, number(experts)), ("tokenizer.ggml.model", 8, string("gpt2")),
             ("tokenizer.ggml.tokens", 9, struct.pack("<IQ", 8, 1) + string("a")),
             ("tokenizer.ggml.merges", 9, struct.pack("<IQ", 8, 1) + string("a b"))] if model else []
    tensors = [("blk.0.ffn_gate_exps.weight", "expert")] * model + [(TABLE, "table")] * table
    head = b"GGUF" + struct.pack("<IQQ", 3, len(tensors), len(pairs)) + b"".join(string(k) + number(t) + v for k, t, v in pairs)
    data = b""
    for name, kind in tensors:
        ggml, elements, size = BLOCK[kind]
        head += string(name) + struct.pack("<IQIQ", 1, elements, ggml, len(data))
        data += bytes(size + -size % 32)
    return head + bytes(-len(head) % 32) + data


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def files(self, folder: str, **contents: bytes) -> Path:
        out = self.root / folder
        out.mkdir(parents=True)
        for name, data in contents.items():
            (out / f"{name}.gguf").write_bytes(data)
        return out


class Headers(Base):
    def test_the_header_gives_the_shape_and_the_size_of_the_table(self):
        f = self.files("a", one=gguf(table=True), two=gguf(), three=gguf(model=False, table=True))
        one, two, three = (model_scan.identity(f / f"{n}.gguf") for n in ("one", "two", "three"))
        self.assertEqual((one["blocks"], one["experts"]), (40, 256))
        self.assertGreaterEqual(one["ple_bytes"], 340)
        self.assertEqual(two["ple_bytes"], 0)
        self.assertGreaterEqual(three["ple_bytes"], 340)

    def test_the_larger_relative_with_the_same_architecture_is_another_model(self):
        f = self.files("a", flash=gguf(blocks=48, experts=512))
        self.assertEqual(qwen4_own_files.roles(f / "flash.gguf"), {})


class Roles(Base):
    def test_a_table_beside_the_model_is_found_under_any_name(self):
        f = self.files("a", mine=gguf(), words=gguf(model=False, table=True))
        self.assertEqual(qwen4_own_files.roles(f / "mine.gguf"), {"shard1": f / "mine.gguf", "shard2": f / "words.gguf"})

    def test_a_table_inside_the_model_wins_over_one_beside_it(self):
        f = self.files("a", mine=gguf(table=True), words=gguf(model=False, table=True))
        self.assertEqual(qwen4_own_files.roles(f / "mine.gguf")["shard2"], f / "mine.gguf")

    def test_a_missing_table_is_left_to_setup(self):
        f = self.files("a", mine=gguf())
        self.assertNotIn("shard2", qwen4_own_files.roles(f / "mine.gguf"))

    def test_the_settings_come_from_the_smallest_published_build_that_is_not_smaller(self):
        sizes = {b: qwen4_family.gguf_files(b)["shard1"][1] for b in qwen4_family.GGUF_BUILDS if b not in qwen4_family.GSQ_BUILDS}
        file = mock.Mock()
        for build, size in sizes.items():
            file.stat.return_value.st_size = size + 1000
            self.assertEqual(sizes[qwen4_own_files.base_build(file, {"ple_bytes": 1000})], size, build)
        file.stat.return_value.st_size = max(sizes.values()) + 1
        self.assertEqual(sizes[qwen4_own_files.base_build(file, {})], max(sizes.values()))


class Plan(Base):
    def test_a_folder_of_model_and_table_is_one_custom_model(self):
        f = self.files("a", mine=gguf(), words=gguf(model=False, table=True))
        for chosen in (f, f / "mine.gguf"):
            plan = models.plan_import(str(chosen))
            candidate = plan["candidate_selection"]
            self.assertEqual(plan["issues"], [])
            self.assertEqual((candidate["base_family"], candidate["basis"], candidate["custom"]), (qwen4_family.FAMILY, "same_layout_other_build", True))
            self.assertEqual(Path(models.import_target(str(chosen), plan)), f / "mine.gguf")
            self.assertTrue(any("words.gguf" in line for line in plan["messages"]))

    def test_a_model_with_the_table_inside_is_recognised(self):
        f = self.files("a", mine=gguf(table=True))
        self.assertTrue(models.plan_import(str(f))["candidate_selection"]["custom"])

    def test_the_table_alone_is_refused_in_words(self):
        f = self.files("a", mine=gguf(), words=gguf(model=False, table=True))
        with self.assertRaisesRegex(ProfileError, "PLE"):
            models.plan_import(str(f / "words.gguf"))

    def test_two_models_in_one_folder_are_still_a_question(self):
        f = self.files("a", mine=gguf(), other=gguf(), words=gguf(model=False, table=True))
        plan = models.plan_import(str(f))
        self.assertTrue(plan["issues"] or plan["candidate_selection"] is None)


class Prepared(Base):
    BUILD = "UD-Q4_K_M"

    def setUp(self):
        super().setUp()
        self.mine = self.files("mine", first=gguf(), second=gguf(table=True))
        self.shared = self.root / "data" / "models" / qwen4_family.FAMILY / "prepared" / qwen4_family._quant(self.BUILD)

    def folder(self, model: str, tag: str) -> Path:
        a = argparse.Namespace(prepared_beside_files=False, custom_label=model, gguf_dir=str(self.mine), gguf_file=[f"shard1={self.mine / model}.gguf"])
        with mock.patch.dict(setup._CUSTOM, {"tag": tag}, clear=True):
            return setup.qwen4_prepared_folder(a, self.mine, True, self.root / "data", self.BUILD)

    def test_every_custom_build_has_a_folder_of_its_own(self):
        one, two = self.folder("first", "custom-first"), self.folder("second", "custom-second")
        self.assertEqual(len({one, two, self.shared}), 3)

    def test_an_earlier_custom_install_keeps_its_folder_and_no_other_model_gets_it(self):
        view = self.shared / qwen4_family.gguf_trunk_view(self.BUILD)
        view.parent.mkdir(parents=True)
        view.write_bytes(b"view")
        source = prepared_files.source_identity(self.mine / "first.gguf", qwen4_family.gguf_split_args(self.BUILD))
        prepared_files.stamp_path(view).write_text(json.dumps({"source": source}), encoding="utf-8")
        self.assertEqual(self.folder("first", "custom-first"), self.shared)
        self.assertNotEqual(self.folder("second", "custom-second"), self.shared)


class DraftLayer(Base):
    BUILD = "UD-Q4_K_M"

    def parts(self, f: Path) -> list[str]:
        catalog = mock.Mock()
        catalog.data_dir.return_value = None
        catalog.rows.return_value = []
        state = modelstate.assess(catalog, qwen4_family.FAMILY, self.BUILD, model_path=str(f / "mine.gguf"), data_dir=self.root / "data", rows=[])
        return [p.kind for p in state.parts]

    def test_the_layer_prepared_for_another_model_is_used_and_not_downloaded(self):
        f = self.files("a", mine=gguf(), words=gguf(model=False, table=True))
        self.assertEqual(self.parts(f), ["mtp"])
        home = self.root / "data" / "models" / qwen4_family.FAMILY / "prepared" / "another"
        home.mkdir(parents=True)
        with mock.patch.object(drafter_source, "state", lambda rt, build: "current" if Path(rt).parent == home else "missing"):
            self.assertEqual(qwen4_own_files.draft_layer(self.root / "data", self.BUILD), home)
            self.assertEqual(self.parts(f), [])

    def test_a_missing_table_is_counted(self):
        self.assertIn("ple", self.parts(self.files("a", mine=gguf())))


class LaunchName(unittest.TestCase):
    def test_two_own_builds_with_the_same_settings_have_launches_of_their_own(self):
        common = {"family": qwen4_family.FAMILY, "model": "UD-Q4_K_M", "context": 262144}
        one = settings.LaunchSettings(**common, custom_id="custom-one", custom_label="One")
        two = settings.LaunchSettings(**common, custom_id="custom-two", custom_label="Two")
        self.assertEqual([settings.unnamed_launch(s) for s in (one, two, settings.LaunchSettings(**common))], ["One 256K", "Two 256K", "UD-Q4_K_M 256K"])


class EngineBeside(Base):
    def engine(self, **chosen):
        run = runner.Runner.__new__(runner.Runner)
        run.s = settings.LaunchSettings(**{"family": qwen4_family.FAMILY, "model": "UD-Q4_K_M", **chosen})
        with mock.patch.object(runner.Runner, "catalog", mock.Mock(src=self.root / "terminal")):
            return run.local_engine()

    def test_the_engine_beside_the_terminal_is_used_for_gguf_builds_only(self):
        self.assertIsNone(self.engine())
        program = self.root / "engine" / ("quasar.exe" if sys.platform == "win32" else "quasar")
        program.parent.mkdir()
        program.write_bytes(b"engine")
        self.assertEqual(self.engine(), program)
        self.assertIsNone(self.engine(model=qwen4_family.BUILDS[0]))
        self.assertIsNone(self.engine(family="qwen", model="IQ3_S"))

    def test_a_named_engine_comes_first(self):
        self.assertEqual(self.engine(engine_path=sys.executable), Path(sys.executable))


class ParallelDrafts(unittest.TestCase):
    ARGS = ["--max-context", "262144", "--batch-mtp"]

    def fit(self, env=None):
        cfg = {"model_name": "Qwen4-35B-A3B", "arch": "qwen4exp_q4_lite", "parallel": 3, "env": env or {}}
        with mock.patch.dict("os.environ", {}, clear=True):
            return vram_fit.fit_start(cfg, list(self.ARGS), 8192.0, "cuda")[0]

    def test_chat_memory_that_grows_on_demand_keeps_the_drafts(self):
        self.assertIn("--batch-mtp", self.fit({"QUASAR_SLOT_KV_ELASTIC": "1"}))

    def test_reserved_chat_memory_that_does_not_fit_drops_them(self):
        self.assertNotIn("--batch-mtp", self.fit())
        self.assertNotIn("--batch-mtp", self.fit({"QUASAR_SLOT_KV_ELASTIC": "0"}))


class LocalEngine(unittest.TestCase):
    def test_a_path_that_is_no_file_stops_setup(self):
        with self.assertRaises(SystemExit):
            setup.qwen4_engine_result(argparse.Namespace(engine_path="no-such-engine.exe"), None, None, None, None)

    def test_the_program_is_used_as_it_is(self):
        with mock.patch.dict(setup.SHAPE_ENGINE, {}, clear=True):
            result = setup.qwen4_engine_result(argparse.Namespace(engine_path=sys.executable), None, None, None, None)
            self.assertEqual(result[1], Path(sys.executable).parent)
            self.assertEqual(Path(setup.engine_exe(result[1])), Path(sys.executable))


if __name__ == "__main__":
    unittest.main()
