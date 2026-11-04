#!/usr/bin/env python3
"""فحصُ ناتج الإصدار قبل Play (docs/PLAY_COMPLIANCE.md §١ و§٢): حتميٌّ، بلا SDK ولا شبكة ولا مكتبات.

يأخذ مسارَ AAB أو APK ويُسقط (رمز الخروج 1) إن وُجد:
  ١. مكتبةٌ أصلية (.so) مقطعُ LOAD فيها محاذاتُه (p_align) ليست مضاعفاً لـ16384 — شرطُ Play لصفحات
     16 ك.ب في التطبيقات المستهدِفة Android 15+ (منذ 2025-11-01).
  ٢. مكتبةٌ مخزَّنةٌ بلا ضغط في APK لا تبدأ بياناتُها على حدّ 16384 داخل الـzip (ما يفحصه
     `zipalign -c -P 16`). أمّا داخل AAB فالمحاذاةُ يصنعها bundletool عند توليد الـAPKات فلا تُفحص.
  ٣. إذنٌ (`uses-permission` أو `uses-permission-sdk-23`) خارج `ALLOWED_PERMISSIONS` في البيان المدموج.
     يُقرأ البيانُ من صيغة AAB (protobuf: `base/manifest/AndroidManifest.xml`) أو من XML الثنائي في APK.
  ٤. AAB بلا تعطيل صريح لفصل اللغة في BundleConfig.pb — مبدّل M6.9 يعمل بلا شبكة (INV-07).

الاستعمال: python3 scripts/check_release_artifact.py app/build/outputs/bundle/release/app-release.aab
"""
from __future__ import annotations

import struct
import sys
import zipfile
from pathlib import Path

PAGE_16K = 16384

# القائمةُ المسموحة — من القياس الفعليّ على ناتج `bundleRelease` في 2026-10-01 (aapt2 dump permissions):
ALLOWED_PERMISSIONS = {
    "android.permission.INTERNET",              # بياننا: تحديثُ الحزم (M6.1)
    "android.permission.ACCESS_NETWORK_STATE",  # datatransport من سلسلة billing 8 (قرار 2026-09-30)
    "com.android.vending.BILLING",              # مكتبة Play Billing
    # androidx.core يُعلنه ويطلبه لمستقبلات البثّ الديناميكية غير المصدَّرة (داخليّ، باسم الحزمة)
    "com.ali.fiqhlab.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION",
}
PERMISSION_TAGS = {"uses-permission", "uses-permission-sdk-23"}

PT_LOAD = 1


# ───────────────────────────── ELF ─────────────────────────────
def elf_load_aligns(data: bytes) -> list[int]:
    """قيمُ p_align لكلّ مقطع PT_LOAD. ترفع ValueError إن لم يكن ELF صالحاً."""
    if len(data) < 52 or data[:4] != b"\x7fELF":
        raise ValueError("ليس ملفّ ELF")
    cls, enc = data[4], data[5]
    if cls not in (1, 2) or enc not in (1, 2):
        raise ValueError(f"ترويسة ELF غير معروفة (class={cls}, data={enc})")
    end = "<" if enc == 1 else ">"
    if cls == 2:  # ELF64
        e_phoff, = struct.unpack_from(end + "Q", data, 0x20)
        e_phentsize, e_phnum = struct.unpack_from(end + "HH", data, 0x36)
        fmt, type_at, align_at = end + "Q", 0, 0x30
    else:  # ELF32
        e_phoff, = struct.unpack_from(end + "I", data, 0x1C)
        e_phentsize, e_phnum = struct.unpack_from(end + "HH", data, 0x2A)
        fmt, type_at, align_at = end + "I", 0, 0x1C
    aligns = []
    for i in range(e_phnum):
        off = e_phoff + i * e_phentsize
        if off + e_phentsize > len(data):
            raise ValueError("جدولُ ترويسات البرنامج مقطوع")
        p_type, = struct.unpack_from(end + "I", data, off + type_at)
        if p_type == PT_LOAD:
            aligns.append(struct.unpack_from(fmt, data, off + align_at)[0])
    if not aligns:
        raise ValueError("لا مقطعَ LOAD")
    return aligns


def zip_data_offset(zf: zipfile.ZipFile, info: zipfile.ZipInfo) -> int:
    """موضعُ بداية بيانات العنصر في الـzip (بعد الترويسة المحلية بطولي الاسم والحقل الإضافيّ المحليَّين)."""
    fp = zf.fp
    fp.seek(info.header_offset)
    hdr = fp.read(30)
    if hdr[:4] != b"PK\x03\x04":
        raise ValueError(f"ترويسة محلية تالفة: {info.filename}")
    name_len, extra_len = struct.unpack_from("<HH", hdr, 26)
    return info.header_offset + 30 + name_len + extra_len


# ─────────────────────── البيان: protobuf (AAB) ───────────────────────
def _varint(buf: bytes, i: int) -> tuple[int, int]:
    val = 0
    for shift in range(0, 70, 7):
        if i >= len(buf):
            raise ValueError("عدد protobuf مقطوع")
        b = buf[i]
        i += 1
        if shift == 63 and b > 1:
            raise ValueError("عدد protobuf يتجاوز 64 بتّاً")
        val |= (b & 0x7F) << shift
        if not b & 0x80:
            return val, i
    raise ValueError("عدد protobuf أطول من عشرة بايتات")


def _fields(buf: bytes):
    """(رقم الحقل، النوع، القيمة) لرسالة protobuf؛ القيمةُ bytes للنوع 2."""
    i = 0
    while i < len(buf):
        key, i = _varint(buf, i)
        num, wt = key >> 3, key & 7
        if not 1 <= num < (1 << 29):
            raise ValueError("رقم حقل protobuf غير صالح")
        if wt == 0:
            v, i = _varint(buf, i)
        elif wt in (1, 2, 5):
            if wt == 2:
                n, i = _varint(buf, i)
            else:
                n = 8 if wt == 1 else 4
            if n > len(buf) - i:
                raise ValueError("حمولة حقل protobuf مقطوعة")
            v, i = buf[i:i + n], i + n
        else:
            raise ValueError(f"نوع protobuf غير مدعوم: {wt}")
        yield num, wt, v


def check_bundle_language(buf: bytes) -> None:
    """يشترط LANGUAGE/negate=true؛ الغياب والافتراضي ليسا ضماناً للعمل بلا شبكة.

    مخطط bundletool 1.18.3 الرسمي: src/main/proto/config.proto
    BundleConfig.optimizations=2 → splits_config=1 → split_dimension=1
    → SplitDimension(value=1: LANGUAGE=3, negate=2: true يمنع الفصل).
    نرفض تكرار الحقول المفردة بدلاً من تخمين نتيجة دمج protobuf.
    """
    def field(fields, number, wire, label, required=True):
        matches = [(wt, value) for num, wt, value in fields if num == number]
        if not matches and not required:
            return None
        if len(matches) != 1 or matches[0][0] != wire:
            raise ValueError(f"{label}: حقل غائب أو مكرر أو بنوع غير صحيح")
        return matches[0][1]

    optimizations = field(list(_fields(buf)), 2, 2, "optimizations")
    splits = field(list(_fields(optimizations)), 1, 2, "splits_config")
    languages = []
    for num, wt, value in _fields(splits):
        if num != 1:
            continue
        if wt != 2:
            raise ValueError("split_dimension: نوع غير صحيح")
        dimension = list(_fields(value))
        kind = field(dimension, 1, 0, "SplitDimension.value")
        negate = field(dimension, 2, 0, "SplitDimension.negate", required=False)
        if negate not in (None, 0, 1):
            raise ValueError("SplitDimension.negate: قيمة منطقية غير صحيحة")
        if kind == 3:
            languages.append(negate)
    if languages != [1]:
        raise ValueError("يلزم LANGUAGE واحد مع negate=true؛ فصل اللغة مفعّل أو افتراضي أو غائب أو مكرر")


def proto_permissions(buf: bytes) -> list[str]:
    """XmlNode{element=1} ← XmlElement{name=3, attribute=4, child=5} ← XmlAttribute{name=2, value=3}
    (aapt2 Resources.proto)."""
    perms: list[str] = []

    def walk_node(node: bytes, root: bool = False):
        elements = []
        has_text = False
        for num, wt, v in _fields(node):
            if num == 1 and wt == 2:
                elements.append(walk_element(v))
            elif num == 2 and wt == 2:
                has_text = True
        # غياب العنصر لا يعني أنّ بياناً صالحاً لا يطلب أذونات.
        # العنصر والنص بديلان في oneof؛ لا تُقبل عقدة جذر تجمعهما ولو ظهر العنصر أولاً.
        if root and (has_text or elements != ["manifest"]):
            raise ValueError("جذر بيان protobuf ليس عنصراً واحداً باسم manifest")

    def walk_element(el: bytes):
        name, attrs, children = "", [], []
        for num, wt, v in _fields(el):
            if num == 3 and wt == 2:
                name = v.decode("utf-8")
            elif num == 4 and wt == 2:
                attrs.append(v)
            elif num == 5 and wt == 2:
                children.append(v)
        if name in PERMISSION_TAGS:
            found_name = False
            for a in attrs:
                f = {n: val for n, w, val in _fields(a) if w == 2}
                if f.get(2, b"") == b"name":
                    permission = f.get(3, b"").decode("utf-8")
                    if not permission:
                        raise ValueError("إذنٌ في بيان protobuf بلا اسم مقروء")
                    found_name = True
                    perms.append(permission)
            if not found_name:
                raise ValueError("إذنٌ في بيان protobuf بلا اسم")
        for c in children:
            walk_node(c)
        return name

    walk_node(buf, root=True)
    return perms


# ─────────────────────── البيان: XML الثنائي (APK) ───────────────────────
RES_STRING_POOL, RES_XML, RES_XML_START = 0x0001, 0x0003, 0x0102
TYPE_STRING = 0x03


def _string_pool(buf: bytes, at: int) -> list[str]:
    _, header_size, _ = struct.unpack_from("<HHI", buf, at)
    count, _styles, flags, strings_start, _ = struct.unpack_from("<IIIII", buf, at + 8)
    utf8 = bool(flags & 0x100)
    offs = struct.unpack_from(f"<{count}I", buf, at + header_size)
    base = at + strings_start
    out = []
    for o in offs:
        p = base + o
        if utf8:
            n = buf[p]  # طولُ المحارف (قد يكون بايتين)
            p += 2 if n & 0x80 else 1
            n = buf[p]
            if n & 0x80:
                n = ((n & 0x7F) << 8) | buf[p + 1]
                p += 2
            else:
                p += 1
            out.append(buf[p:p + n].decode("utf-8"))
        else:
            n, = struct.unpack_from("<H", buf, p)
            p += 2
            if n & 0x8000:
                n = ((n & 0x7FFF) << 16) | struct.unpack_from("<H", buf, p)[0]
                p += 2
            out.append(buf[p:p + 2 * n].decode("utf-16-le"))
    return out


def axml_permissions(buf: bytes) -> list[str]:
    ctype, header_size, size = struct.unpack_from("<HHI", buf, 0)
    if ctype != RES_XML:
        raise ValueError("ليس XML ثنائياً")
    strings: list[str] = []
    perms: list[str] = []
    at = header_size
    while at < min(size, len(buf)):
        ctype, hsize, csize = struct.unpack_from("<HHI", buf, at)
        if ctype == RES_STRING_POOL:
            strings = _string_pool(buf, at)
        elif ctype == RES_XML_START:
            ext = at + hsize
            _ns, name, attr_start, attr_size, attr_count = struct.unpack_from("<iiHHH", buf, ext)
            if 0 <= name < len(strings) and strings[name] in PERMISSION_TAGS:
                for k in range(attr_count):
                    a = ext + attr_start + k * attr_size
                    _ans, aname, raw, _sz, _r0, dtype, data = struct.unpack_from("<iiiHBBI", buf, a)
                    if 0 <= aname < len(strings) and strings[aname] == "name":
                        idx = raw if raw >= 0 else (data if dtype == TYPE_STRING else -1)
                        perms.append(strings[idx] if 0 <= idx < len(strings) else f"<غير مقروء {data:#x}>")
        if csize <= 0:
            break
        at += csize
    return perms


# ───────────────────────────── الفحص ─────────────────────────────
def check(path: Path) -> tuple[list[str], list[str]]:
    """(أخطاء، سطور تقرير)."""
    errors: list[str] = []
    report: list[str] = []
    is_aab = path.suffix.lower() == ".aab"
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        manifest = "base/manifest/AndroidManifest.xml" if is_aab else "AndroidManifest.xml"
        if manifest not in names:
            errors.append(f"لا بيان في الحزمة ({manifest})")
            perms = None
        else:
            raw = zf.read(manifest)
            try:
                perms = proto_permissions(raw) if is_aab else axml_permissions(raw)
            except (ValueError, IndexError, struct.error, RecursionError) as e:
                errors.append(f"تعذّر فحص البيان ({manifest}): {e}")
                perms = None
        if perms is None:
            report.append("الأذونات: تعذّرت القراءة؛ لا تُعدّ قائمةً فارغةً سليمة")
        else:
            report.append(f"الأذونات ({len(perms)}): " + (", ".join(sorted(set(perms))) or "—"))
        for p in sorted(set(perms or []) - ALLOWED_PERMISSIONS):
            errors.append(f"إذنٌ خارج القائمة المسموحة: {p} — يُقرَّر ويُسجَّل في PLAY_COMPLIANCE §١ وإفصاح أمان البيانات")

        if is_aab:
            try:
                if names.count("BundleConfig.pb") != 1:
                    raise ValueError("ملف الإعداد غائب أو مكرر")
                check_bundle_language(zf.read("BundleConfig.pb"))
            except ValueError as e:
                errors.append(f"BundleConfig.pb: {e}")
                report.append("اللغات: لم يثبت تعطيل الفصل؛ لا يُضمن التبديل بلا شبكة")
            else:
                report.append("اللغات: فصل اللغة معطّل صراحةً (M6.9 / INV-07)")

        libs = [i for i in zf.infolist() if i.filename.endswith(".so")]
        report.append(f"المكتبات الأصلية: {len(libs)}")
        for info in libs:
            try:
                aligns = elf_load_aligns(zf.read(info))
            except (ValueError, struct.error) as e:
                errors.append(f"{info.filename}: {e}")
                continue
            bad = [a for a in aligns if a < PAGE_16K or a % PAGE_16K]
            zip_note = ""
            if not is_aab and info.compress_type == zipfile.ZIP_STORED:
                off = zip_data_offset(zf, info)
                zip_note = f" · موضع zip {off} ({'OK' if off % PAGE_16K == 0 else 'غير محاذٍ'})"
                if off % PAGE_16K:
                    errors.append(f"{info.filename}: مخزَّنةٌ بلا ضغط على موضع {off} ليس مضاعفاً لـ{PAGE_16K}")
            elif not is_aab:
                zip_note = " · مضغوطة (تُستخرج عند التثبيت)"
            report.append(f"  {info.filename}: LOAD p_align = {', '.join(hex(a) for a in aligns)}{zip_note}")
            if bad:
                errors.append(f"{info.filename}: مقطع LOAD بمحاذاة {', '.join(hex(a) for a in bad)} < 16 ك.ب")
    return errors, report


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("الاستعمال: check_release_artifact.py <app.aab|app.apk>", file=sys.stderr)
        return 2
    path = Path(argv[0])
    errors, report = check(path)
    print(f"فحصُ ناتج الإصدار: {path.name}")
    print("\n".join(report))
    if errors:
        print("⛔ سقط الفحص:")
        print("\n".join(f"  - {e}" for e in errors))
        return 1
    print("✓ فحوصُ ناتج الإصدار سليمة")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
