"""#3172 #3271: the gfx906 (HIP wave64 compat) build stays buildable. The real check is a compile for gfx906 (done on a box with ROCm: the
`quasar` target links); these cover what a text check can: the pieces of CMakeLists.txt / cmake/*.cmake a 0.1.44+ gfx906 build was missing."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# CMakeLists.txt is cut into cmake/*.cmake macros (cleanup 5.4): the text checks read all of them
HIP_TEXT = (ROOT.parent / "engine" / "cmake" / "backends" / "hip.cmake").read_text(encoding="utf-8").replace("\r\n", "\n")
TEXT = "\n".join(p.read_text(encoding="utf-8").replace("\r\n", "\n")
                 for p in [ROOT.parent / "engine" / "CMakeLists.txt", *sorted((ROOT.parent / "engine" / "cmake").glob("*.cmake")), *sorted((ROOT.parent / "engine" / "cmake" / "backends").glob("*.cmake"))])


class Gfx906CMake(unittest.TestCase):
    def test_qwen35_is_not_built_for_gfx906(self):
        # q36_engine.cu calls cublasSgemm / cublasGemmStridedBatchedEx, which the wave64 compat layer does not map; main() guards every use
        # with QUASAR_HAVE_QWEN35, so leaving the library out gives a gfx906 build that links
        block = re.search(r"if\(NOT QUASAR_HIP_GFX906\)\n  add_library\(quasar_qwen35.*?target_compile_definitions\(quasar PRIVATE QUASAR_HAVE_QWEN35=1\)\n  endif\(\)", TEXT, re.S)
        self.assertIsNotNone(block)
        self.assertIn("add_executable(quasar-q36 ", block.group(0))
        self.assertIn("target_link_libraries(quasar PRIVATE quasar_qwen35)", block.group(0))

    def test_every_use_of_qwen35_in_the_engine_is_guarded(self):
        text = (ROOT.parent / "engine" / "src" / "program" / "generate.cpp").read_text(encoding="utf-8").replace("\r\n", "\n")
        for match in re.finditer(r"qwen35::|quasar/qwen35/engine\.hpp", text):
            before = text[:match.start()]
            self.assertGreater(before.rfind("#if defined(QUASAR_HAVE_QWEN35)"), before.rfind("#endif"), match.group(0))

    def test_the_f16_stub_is_in_the_gfx906_build(self):
        # 0.2.16: llama.cpp's MMQ (and with it the trellis overlay and the W4A4 unit) is out of the tree; quasar_pf_own, Quasar's own prompt
        # kernels, takes moe_f16_kq.cu and moe_p1a.cu on gfx906 (moe_fused_iq.cu calls them), and every .cu of src/ is compiled as HIP
        own = re.search(r"macro\(quasar_cuda_pf_own\).*?endmacro\(\)", TEXT, re.S)
        self.assertIsNotNone(own)
        block = own.group(0)[own.group(0).index("if(QUASAR_HIP_GFX906)"):]
        self.assertIn("target_sources(quasar_pf_own PRIVATE src/prefill/moe_f16_kq.cu)", block)
        self.assertIn("target_sources(quasar_pf_own PRIVATE src/prefill/moe_p1a.cu)", block)
        tail = HIP_TEXT[HIP_TEXT.index("# HIP gfx906: every CUDA source"):]
        self.assertIn("set_source_files_properties(${_quasar_cu} PROPERTIES LANGUAGE HIP)", tail)
        self.assertNotIn("quasar_mmq", TEXT.replace("quasar_mmq_ids", ""))

if __name__ == "__main__":
    unittest.main()
