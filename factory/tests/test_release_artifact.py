"""فحصُ ناتج الإصدار (`scripts/check_release_artifact.py`) على ملفّاتٍ مصطنعة بلا SDK ولا بناء.

ELF صغيرٌ بمحاذاة 4096 يُرفض و16384 يُقبل (32 و64 بتّاً)، ومكتبةٌ مخزَّنةٌ على موضع zip غير محاذٍ
في APK تُرفض، والأذوناتُ تُقرأ من بيان AAB (protobuf) ومن بيان APK (XML ثنائي) ويُرفض الغريبُ منها.
"""
import contextlib
import importlib.util
import io
import struct
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("check_release_artifact", ROOT / "scripts/check_release_artifact.py")
cra = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cra)


def make_elf(align: int, bits: int = 64, loads: int = 2) -> bytes:
    """ELF مشترك (ET_DYN) بترويسات برنامج LOAD وحدها، ومعها PT_DYNAMIC لا تُحسب."""
    if bits == 64:
        ehsize, phentsize = 64, 56
        phdrs = b"".join(struct.pack("<IIQQQQQQ", 1, 5, 0, 0, 0, 0x100, 0x100, align) for _ in range(loads))
        phdrs += struct.pack("<IIQQQQQQ", 2, 6, 0, 0, 0, 0, 0, 8)  # PT_DYNAMIC بمحاذاة 8 لا تُحسب
        ident = b"\x7fELF" + bytes([2, 1, 1]) + bytes(9)
        hdr = ident + struct.pack("<HHIQQQIHHHHHH", 3, 183, 1, 0, ehsize, 0, 0, ehsize, phentsize, loads + 1, 0, 0, 0)
    else:
        ehsize, phentsize = 52, 32
        phdrs = b"".join(struct.pack("<IIIIIIII", 1, 0, 0, 0, 0x100, 0x100, 5, align) for _ in range(loads))
        phdrs += struct.pack("<IIIIIIII", 2, 0, 0, 0, 0, 0, 6, 4)
        ident = b"\x7fELF" + bytes([1, 1, 1]) + bytes(9)
        hdr = ident + struct.pack("<HHIIIIIHHHHHH", 3, 40, 1, 0, ehsize, 0, 0, ehsize, phentsize, loads + 1, 0, 0, 0)
    assert len(hdr) == ehsize
    return hdr + phdrs + bytes(64)


# ── protobuf (Resources.proto) ──
def _vint(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        out.append(b | (0x80 if n else 0))
        if not n:
            return bytes(out)


def _ld(num: int, payload: bytes) -> bytes:
    return _vint(num << 3 | 2) + _vint(len(payload)) + payload


def bundle_config(dimensions: bytes = b"\x0a\x04\x08\x03\x10\x01") -> bytes:
    """Config.proto: optimizations → splits_config → repeated split_dimension."""
    return _ld(2, _ld(1, dimensions))


def proto_manifest(perms: list[str], tag: str = "uses-permission") -> bytes:
    android = b"http://schemas.android.com/apk/res/android"
    children = b""
    for p in perms:
        attr = _ld(1, android) + _ld(2, b"name") + _ld(3, p.encode())
        el = _ld(3, tag.encode()) + _ld(4, attr)
        children += _ld(5, _ld(1, el))
    app = _ld(5, _ld(1, _ld(3, b"application")))
    root = _ld(3, b"manifest") + _ld(4, _ld(2, b"package") + _ld(3, b"com.ali.fiqhlab")) + children + app
    return _ld(1, root)


# ── XML ثنائي (ResXMLTree) ──
def axml_manifest(perms: list[str]) -> bytes:
    strings = ["name", "manifest", "uses-permission", *perms]
    data = b"".join(struct.pack("<H", len(s)) + s.encode("utf-16-le") + b"\0\0" for s in strings)
    data += bytes(-len(data) % 4)
    offs, o = [], 0
    for s in strings:
        offs.append(o)
        o += 2 + 2 * len(s) + 2
    hdr_size = 28
    pool_body = struct.pack(f"<{len(offs)}I", *offs) + data
    pool = struct.pack("<HHIIIIII", 0x0001, hdr_size, hdr_size + len(pool_body), len(strings), 0, 0,
                       hdr_size + 4 * len(offs), 0) + pool_body

    def start(name_idx: int, attrs: list[tuple[int, int]]) -> bytes:
        ext = struct.pack("<iiHHHHHH", -1, name_idx, 20, 20, len(attrs), 0, 0, 0)
        body = ext + b"".join(struct.pack("<iiiHBBI", -1, n, v, 8, 0, 0x03, v) for n, v in attrs)
        return struct.pack("<HHIIi", 0x0102, 16, 16 + len(body), 1, -1) + body

    def end(name_idx: int) -> bytes:
        return struct.pack("<HHIIiii", 0x0103, 16, 24, 1, -1, -1, name_idx)

    nodes = start(1, [])
    for k in range(len(perms)):
        nodes += start(2, [(0, 3 + k)]) + end(2)
    nodes += end(1)
    body = pool + nodes
    return struct.pack("<HHI", 0x0003, 8, 8 + len(body)) + body


class Fixture:
    def __init__(self, tmp: Path):
        self.tmp = tmp

    def aab(self, libs: dict, perms: list[str], tag: str = "uses-permission",
            config: bytes | None = bundle_config()) -> Path:
        p = self.tmp / "app.aab"
        with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("base/manifest/AndroidManifest.xml", proto_manifest(perms, tag))
            if config is not None:
                z.writestr("BundleConfig.pb", config)
            for name, blob in libs.items():
                z.writestr(f"base/lib/{name}", blob)
        return p

    def apk(self, lib: bytes, perms: list[str], aligned: bool) -> Path:
        p = self.tmp / "app.apk"
        with zipfile.ZipFile(p, "w", zipfile.ZIP_STORED) as z:
            z.writestr("AndroidManifest.xml", axml_manifest(perms))
            info = zipfile.ZipInfo("lib/arm64-v8a/libx.so")
            info.compress_type = zipfile.ZIP_STORED
            # يُحسب الحقلُ الإضافيّ ليقع بدءُ البيانات على 16384 (كما يفعل zipalign -P 16) أو بعده بـ4096
            here = z.fp.tell() + 30 + len(info.filename)
            pad = -here % 16384 + (0 if aligned else 4096)
            info.extra = b"\xff\xff" + struct.pack("<H", pad - 4) + bytes(pad - 4) if pad >= 4 else bytes(pad)
            z.writestr(info, lib)
        return p


def quiet_main(p: Path) -> int:
    with contextlib.redirect_stdout(io.StringIO()):
        return cra.main([str(p)])


OK_PERMS = ["android.permission.INTERNET", "com.android.vending.BILLING"]


class ElfTest(unittest.TestCase):
    def test_4k_rejected_16k_accepted_64bit(self):
        self.assertEqual([4096, 4096], cra.elf_load_aligns(make_elf(4096)))
        self.assertEqual([16384, 16384], cra.elf_load_aligns(make_elf(16384)))

    def test_32bit_parsed(self):
        self.assertEqual([16384, 16384], cra.elf_load_aligns(make_elf(16384, bits=32)))
        self.assertEqual([4096, 4096], cra.elf_load_aligns(make_elf(4096, bits=32)))

    def test_not_elf_raises(self):
        with self.assertRaises(ValueError):
            cra.elf_load_aligns(b"not an elf at all" * 10)


class ProtoManifestTest(unittest.TestCase):
    def test_permission_free_manifest_is_valid(self):
        self.assertEqual([], cra.proto_permissions(proto_manifest([])))

    def test_unknown_complete_fields_remain_compatible(self):
        extra = (_vint(99 << 3) + _vint((1 << 64) - 1)
                 + _vint(100 << 3 | 1) + bytes(8)
                 + _ld(101, b"data") + _vint(102 << 3 | 5) + bytes(4))
        self.assertEqual(OK_PERMS, cra.proto_permissions(proto_manifest(OK_PERMS) + extra))

    def test_every_incomplete_manifest_prefix_is_rejected(self):
        raw = proto_manifest(OK_PERMS)
        for end in range(len(raw)):
            with self.subTest(end=end), self.assertRaises(ValueError):
                cra.proto_permissions(raw[:end])

    def test_invalid_root_is_not_an_empty_permission_list(self):
        for raw in (b"", _ld(1, b""), _ld(1, _ld(3, b"application")), _ld(2, b"text")):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                cra.proto_permissions(raw)

    def test_root_cannot_mix_text_and_element(self):
        manifest = proto_manifest([])
        text = _ld(2, b"not XML")
        for raw in (manifest + text, text + manifest):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                cra.proto_permissions(raw)

    def test_text_child_does_not_invalidate_manifest(self):
        child = _ld(5, _ld(2, b" "))
        raw = _ld(1, _ld(3, b"manifest") + child)
        self.assertEqual([], cra.proto_permissions(raw))

    def test_truncated_fields_are_rejected(self):
        valid = proto_manifest(OK_PERMS)
        malformed = (
            b"\x0a\x7f" + _ld(3, b"manifest"),  # طول العنصر يتجاوز آخر بايت
            valid + b"\x80",                    # مفتاح متغيّر الطول مقطوع
            valid + b"\x08\x80",              # قيمة متغيّرة الطول مقطوعة
            valid + b"\x0a\x80",              # طول حمولة مقطوع
            valid + b"\x09\x00",              # حقل ثابت 64 بتّاً مقطوع
            valid + b"\x0d\x00",              # حقل ثابت 32 بتّاً مقطوع
        )
        for raw in malformed:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                cra.proto_permissions(raw)

    def test_invalid_field_numbers_and_overflow_are_rejected(self):
        for tail in (b"\x00\x00", _vint(1 << 32) + b"\x00", b"\x80" * 10 + b"\x00",
                     b"\x08" + b"\xff" * 9 + b"\x02"):
            with self.subTest(tail=tail), self.assertRaises(ValueError):
                cra.proto_permissions(proto_manifest(OK_PERMS) + tail)

    def test_permission_without_name_is_rejected(self):
        child = _ld(1, _ld(3, b"uses-permission"))
        raw = _ld(1, _ld(3, b"manifest") + _ld(5, child))
        with self.assertRaises(ValueError):
            cra.proto_permissions(raw)


class BundleLanguageTest(unittest.TestCase):
    def test_explicit_language_disable_passes(self):
        self.assertIsNone(cra.check_bundle_language(bundle_config()))

    def test_other_dimensions_and_unknown_fields_remain_compatible(self):
        dims = (_ld(1, b"\x08\x01") + _ld(1, b"\x08\x02\x10\x00")
                + _ld(1, b"\x08\x03\x10\x01" + _ld(99, b"future")))
        self.assertIsNone(cra.check_bundle_language(bundle_config(dims) + _ld(99, b"future")))

    def test_absent_default_enabled_and_other_dimension_only_fail(self):
        for raw in (b"", _ld(2, b""), bundle_config(b""),
                    bundle_config(_ld(1, b"\x08\x03")),
                    bundle_config(_ld(1, b"\x08\x03\x10\x00")),
                    bundle_config(_ld(1, b"\x08\x01\x10\x01"))):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                cra.check_bundle_language(raw)

    def test_all_truncated_prefixes_fail(self):
        raw = bundle_config()
        for end in range(len(raw)):
            with self.subTest(end=end), self.assertRaises(ValueError):
                cra.check_bundle_language(raw[:end])

    def test_wrong_wire_types_and_invalid_boolean_fail(self):
        for raw in (b"\x10\x01", _ld(2, b"\x08\x01"), bundle_config(b"\x08\x01"),
                    bundle_config(_ld(1, _ld(1, b"\x03") + b"\x10\x01")),
                    bundle_config(_ld(1, b"\x08\x03" + _ld(2, b"\x01"))),
                    bundle_config(_ld(1, b"\x08\x03\x10\x02"))):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                cra.check_bundle_language(raw)

    def test_duplicate_and_conflicting_settings_fail(self):
        yes, no = _ld(1, b"\x08\x03\x10\x01"), _ld(1, b"\x08\x03\x10\x00")
        for raw in (bundle_config(yes + yes), bundle_config(yes + no), bundle_config(no + yes),
                    bundle_config() * 2, _ld(2, _ld(1, yes) * 2),
                    bundle_config(_ld(1, b"\x08\x03\x08\x03\x10\x01")),
                    bundle_config(_ld(1, b"\x08\x03\x10\x01\x10\x00"))):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                cra.check_bundle_language(raw)

    def test_corruption_after_valid_setting_is_not_ignored(self):
        for tail in (b"\x80", b"\x00\x00", b"\x0a\x7f", b"\x09\x00", b"\x0d\x00",
                     b"\x08" + b"\xff" * 9 + b"\x02"):
            for raw in (bundle_config() + tail,
                        _ld(2, _ld(1, _ld(1, b"\x08\x03\x10\x01")) + tail),
                        bundle_config(_ld(1, b"\x08\x03\x10\x01") + tail),
                        bundle_config(_ld(1, b"\x08\x03\x10\x01" + tail))):
                with self.subTest(raw=raw), self.assertRaises(ValueError):
                    cra.check_bundle_language(raw)


class ArtifactTest(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.fx = Fixture(Path(self._d.name))

    def tearDown(self):
        self._d.cleanup()

    def test_aab_16k_passes(self):
        p = self.fx.aab({"arm64-v8a/liba.so": make_elf(16384), "armeabi-v7a/liba.so": make_elf(16384, 32)}, OK_PERMS)
        errors, _ = cra.check(p)
        self.assertEqual([], errors)
        self.assertEqual(0, quiet_main(p))

    def test_aab_language_guard_fails_closed_and_cli_reports_failure(self):
        for config in (None, b"", bundle_config(b""),
                       bundle_config(_ld(1, b"\x08\x03")),
                       bundle_config(_ld(1, b"\x08\x03\x10\x00")),
                       bundle_config() + b"\x80"):
            with self.subTest(config=config):
                p = self.fx.aab({}, OK_PERMS, config=config)
                errors, report = cra.check(p)
                self.assertEqual(1, len(errors))
                self.assertIn("BundleConfig.pb", errors[0])
                self.assertFalse(any("فصل اللغة معطّل" in line for line in report))
                self.assertEqual(1, quiet_main(p))

    def test_aab_duplicate_bundle_config_is_rejected(self):
        p = self.fx.aab({}, OK_PERMS)
        with self.assertWarns(UserWarning), zipfile.ZipFile(p, "a") as z:
            z.writestr("BundleConfig.pb", bundle_config())
        self.assertIn("BundleConfig.pb", cra.check(p)[0][0])
        self.assertEqual(1, quiet_main(p))

    def test_apk_does_not_apply_bundle_language_policy(self):
        p = self.fx.apk(make_elf(16384), OK_PERMS, aligned=True)
        with zipfile.ZipFile(p, "a") as z:
            z.writestr("BundleConfig.pb", b"invalid")
        self.assertEqual([], cra.check(p)[0])
        self.assertEqual(0, quiet_main(p))

    def test_aab_4k_lib_fails(self):
        p = self.fx.aab({"arm64-v8a/liba.so": make_elf(16384), "x86_64/libb.so": make_elf(4096)}, OK_PERMS)
        errors, _ = cra.check(p)
        self.assertEqual(1, len(errors))
        self.assertIn("x86_64/libb.so", errors[0])
        self.assertEqual(1, quiet_main(p))

    def test_64k_alignment_is_a_multiple_and_passes(self):
        p = self.fx.aab({"arm64-v8a/liba.so": make_elf(65536)}, OK_PERMS)
        self.assertEqual([], cra.check(p)[0])

    def test_zero_alignment_is_not_16k_alignment(self):
        for bits in (32, 64):
            with self.subTest(bits=bits):
                p = self.fx.aab({"arm64-v8a/liba.so": make_elf(0, bits)}, OK_PERMS)
                self.assertTrue(cra.check(p)[0])
                self.assertEqual(1, quiet_main(p))

    def test_invalid_manifest_is_reported_and_cli_fails(self):
        for raw in (b"", b"\x0a\x7f" + _ld(3, b"manifest"), proto_manifest(OK_PERMS) + b"\x80"):
            with self.subTest(raw=raw):
                p = self.fx.tmp / "invalid.aab"
                with zipfile.ZipFile(p, "w") as z:
                    z.writestr("base/manifest/AndroidManifest.xml", raw)
                errors, report = cra.check(p)
                self.assertTrue(errors)
                self.assertIn("AndroidManifest.xml", errors[0])
                self.assertFalse(any("الأذونات (0)" in line for line in report))
                self.assertEqual(1, quiet_main(p))

    def test_corrupt_lib_fails(self):
        p = self.fx.aab({"arm64-v8a/liba.so": b"\x7fELF" + bytes(10)}, OK_PERMS)
        self.assertTrue(cra.check(p)[0])

    def test_aab_unknown_permission_fails(self):
        p = self.fx.aab({}, OK_PERMS + ["com.google.android.gms.permission.AD_ID"])
        errors, report = cra.check(p)
        self.assertEqual(1, len(errors))
        self.assertIn("AD_ID", errors[0])
        self.assertIn("android.permission.INTERNET", report[0])

    def test_aab_sdk23_permission_is_seen(self):
        p = self.fx.aab({}, ["android.permission.CAMERA"], tag="uses-permission-sdk-23")
        self.assertIn("CAMERA", cra.check(p)[0][0])

    def test_aab_without_manifest_fails(self):
        p = self.fx.tmp / "empty.aab"
        with zipfile.ZipFile(p, "w") as z:
            z.writestr("base/dex/classes.dex", b"")
        self.assertTrue(cra.check(p)[0])

    def test_apk_permissions_from_binary_xml(self):
        perms = OK_PERMS + ["android.permission.ACCESS_NETWORK_STATE",
                            "com.ali.fiqhlab.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION"]
        self.assertEqual(perms, cra.axml_permissions(axml_manifest(perms)))

    def test_apk_aligned_stored_lib_passes(self):
        p = self.fx.apk(make_elf(16384), OK_PERMS, aligned=True)
        self.assertEqual([], cra.check(p)[0])

    def test_apk_misaligned_stored_lib_fails(self):
        p = self.fx.apk(make_elf(16384), OK_PERMS, aligned=False)
        errors = cra.check(p)[0]
        self.assertEqual(1, len(errors))
        self.assertIn("موضع", errors[0])

    def test_apk_unknown_permission_fails(self):
        p = self.fx.apk(make_elf(16384), ["android.permission.READ_CONTACTS"], aligned=True)
        self.assertIn("READ_CONTACTS", cra.check(p)[0][0])

    def test_allowlist_matches_measured_merged_manifest(self):
        # ما قيس على bundleRelease في 2026-10-01؛ وتوسيعُها قرارٌ يُسجَّل في PLAY_COMPLIANCE §١
        self.assertEqual({
            "android.permission.INTERNET", "android.permission.ACCESS_NETWORK_STATE",
            "com.android.vending.BILLING", "com.ali.fiqhlab.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION",
        }, cra.ALLOWED_PERMISSIONS)


if __name__ == "__main__":
    unittest.main()
