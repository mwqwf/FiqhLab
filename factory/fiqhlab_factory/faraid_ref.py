"""التنفيذ الثاني المستقلّ لحساب المواريث (MW.4 · P-015 A5 · D-144).

مكتوبٌ **من قواعد الفرائض نفسها** كما تُدرَّس (الفروض المقدّرة ← الحجب ← التعصيب ← العول أو الردّ أو
بيت المال)، لا بنقل شيفرة الحلّال `plugins/faraid/.../Faraid.kt` سطراً بسطر: الغايةُ أن يكون مرجعاً ثانياً
يُقارَن به تفاضلياً، فخطأٌ في أحدهما يظهر بالفرق (`faraid_diff`).

والفرقُ في البنية مقصود: الحلّال يحجب أولاً ثم يفرض؛ وهذا يسأل عن كلّ وارثٍ «ما فرضه هنا؟» بشروط الكتب،
ثم يعطي الباقي **أقربَ عاصبٍ بترتيب الجهات** (البنوّة ← الأبوّة ← الأخوّة ← بنو الإخوة ← العمومة ← بنوهم)،
فالحجبُ بالعصبة الأقرب ينتج من الترتيب لا من قائمة حجب.

الحساب كلّه بـ`fractions.Fraction` بلا فاصلة عائمة ولا اعتماد خارجيّ.

**النطاق المعلَن** (ما خرج عنه يُعاد `out_of_scope` برمزٍ ويُستثنى من المقارنة، لا يُقرَّب):
- الورثةُ بالنسب والسبب في رموز الحلّال (الزوجان · الفروع حتى ابن ابن الابن · الأبوان والجدّ أبو الأب
  والجدّتان · الإخوة بأصنافهم · بنو الإخوة · الأعمام وبنوهم).
- المذاهب الأربعة (`HANAFI` · `MALIKI` · `SHAFII` · `HANBALI`)، و`None` = بلا مذهب: كلُّ موضع خلافٍ يُعلن
  برمز `Unsupported` نفسه الذي يستعمله الحلّال، ولا يُرجَّح.
- ذوو الأرحام: يُعطَون صفراً متى كان في التركة وارثٌ بالنسب غيرُ الزوجين (الردُّ وبيتُ المال مقدَّمان
  عليهم بالإجماع على الترتيب)؛ وأمّا توريثُهم (لا وارثَ غيرُ الزوجين) فخارج النطاق: `out_of_scope="arham"`،
  **إلا** فروعَ البنت والأخت والأخ الشقيقين إذا سُمّي عددُ المُدلى بهم (`wasait`): يُحسبون هنا بالتنزيل عند
  الحنابلة من القاعدة نفسها («يُنزَّل كلُّ واحدٍ منزلةَ من يُدلي به»)، وبيتُ المال عند مالكٍ والشافعيّ، ويُعلَن
  بلا مذهب؛ وقرابةُ الحنفية خارج النطاق بعدُ.
- الحملُ والمفقودُ والخنثى برموزها المجرّدة تُعلَن كما في الحلّال؛ والتقديرُ بجهةٍ مسمّاة (`Taqdir`) خارج
  النطاق.
- **المناسخةُ الواحدة** (`munasakha`، 2026-10-27): الجامعةُ بطريقة الكتب — صحِّح الأولى واعرف سهامَ الميّت منها،
  وصحِّح مسألتَه، ثمّ انقسامٌ أو توافقٌ أو تباين — مكتوبةً من القاعدة بفروعها الثلاثة لا بنقل `Munasakha.kt`؛
  وقسمةُ المال بسهام الجامعة (`munasakha_mal`). والمتعدّدةُ خارج النطاق كما في الحلّال.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction as F
from math import gcd, lcm

MADHAHIB = ("HANAFI", "MALIKI", "SHAFII", "HANBALI")

# الورثة بالنسب والسبب (رموز الحلّال نفسها لتمكن المقارنة)
SPOUSES = ("HUSBAND", "WIFE")
NASAB = (
    "HUSBAND", "WIFE", "SON", "DAUGHTER", "SON_SON", "SON_DAUGHTER", "SON_SON_LOWER",
    "FATHER", "MOTHER", "GRANDFATHER", "GRANDMOTHER_MAT", "GRANDMOTHER_PAT",
    "FULL_BROTHER", "FULL_SISTER", "PAT_BROTHER", "PAT_SISTER", "MAT_SIBLING",
    "FULL_NEPHEW", "PAT_NEPHEW", "FULL_UNCLE", "PAT_UNCLE", "FULL_COUSIN", "PAT_COUSIN",
)
ARHAM = (
    "DAUGHTER_SON", "DAUGHTER_DAUGHTER", "SISTER_SON", "SISTER_DAUGHTER", "BROTHER_DAUGHTER",
    "MAT_UNCLE", "MAT_AUNT", "PAT_AUNT", "MAT_GRANDFATHER",
)
SPECIAL = ("HAML", "MAFQUD", "KHUNTHA")
ALL_HEIRS = NASAB + ARHAM + SPECIAL + ("DHU_RAHM",)
# مَن لا يتعدّد
SINGLE = ("HUSBAND", "FATHER", "MOTHER", "GRANDFATHER", "GRANDMOTHER_MAT", "GRANDMOTHER_PAT", "MAT_GRANDFATHER")
MALES = {
    "HUSBAND", "SON", "SON_SON", "SON_SON_LOWER", "FATHER", "GRANDFATHER", "FULL_BROTHER", "PAT_BROTHER",
    "FULL_NEPHEW", "PAT_NEPHEW", "FULL_UNCLE", "PAT_UNCLE", "FULL_COUSIN", "PAT_COUSIN",
}

# رموز مواضع الخلاف (هي رموز الحلّال نفسها؛ معناها في `Heirs.kt` و`claims/faraid`)
K_JADD_HAJB = "khilaf:jadd_yahjub_al_ikhwa"
K_JADD_MUQASAMA = "khilaf:jadd_muqasama"
K_MUADDA = "khilaf:muadda"
K_AKDARIYYA = "khilaf:akdariyya"
K_MALIKIYYA = "khilaf:malikiyya"
K_TASHRIK = "khilaf:tashrik"
K_NO_TASHRIK = "khilaf:la_tashrik"
K_JADDA_TARITH = "khilaf:jadda_tarith_maa_ibniha"
K_JADDA_MAHJUBA = "khilaf:jadda_mahjuba_bi_ibniha"
K_RADD = "khilaf:radd_ala_ahl_al_furud"
K_BAYT_AL_MAL = "khilaf:al_fadil_li_bayt_al_mal"
K_ARHAM_TANZIL = "khilaf:tawrith_al_arham_bil_tanzil"
K_ARHAM_LA_YARITHUN = "khilaf:al_arham_la_yarithun"

# ذوو الأرحام بالواسطة التي قد تتعدّد: الواسطة ← فروعُها في رموز الحلّال
WASAIT_LINES = {
    "DAUGHTER": ("DAUGHTER_SON", "DAUGHTER_DAUGHTER"),
    "FULL_SISTER": ("SISTER_SON", "SISTER_DAUGHTER"),
    "FULL_BROTHER": ("BROTHER_DAUGHTER",),
}


@dataclass
class Result:
    """الناتج: نصيبُ **الرأس الواحد** من كل صنفٍ كسراً من التركة، ونصيبُ بيت المال، والمصحّ."""
    per_head: dict = field(default_factory=dict)       # الوارث ← Fraction (صفرٌ لمن لم يأخذ)
    bayt_al_mal: F = F(0)
    corrected: int = 0                                  # التصحيح: أصلُ المسألة (أو عولها) × جزء السهم
    khilaf: frozenset = frozenset()
    unsupported: str | None = None                      # رمز الحلّال لما يُعلن ولا يُقرَّب
    out_of_scope: str | None = None                     # خارج نطاق هذا التنفيذ: يُستثنى من المقارنة

    @property
    def solved(self):
        return self.unsupported is None and self.out_of_scope is None


def validate(estate):
    """التركة المحالة (لا المختلَف فيها) تُرفض بخطأ كما في الحلّال."""
    c = {h: n for h, n in estate.items() if n > 0}
    for h in c:
        if h not in ALL_HEIRS:
            raise ValueError(f"وارثٌ غير معروف: {h}")
    if "HUSBAND" in c and "WIFE" in c:
        raise ValueError("زوج وزوجة في تركة واحدة")
    for h in SINGLE:
        if c.get(h, 0) > 1:
            raise ValueError(f"تعدّد مَن لا يتعدّد: {h}")
    if c.get("WIFE", 0) > 4:
        raise ValueError("أكثر من أربع زوجات")
    return c


class _Group:
    """فريقٌ يأخذ نصيباً واحداً ويقتسمه: `weights` سهمُ الرأس من كل صنف (الذكر سهمان مع الأنثى)."""

    def __init__(self, kind, members, share, equal=False):
        self.kind = kind                    # "fard" أو "asaba" أو "jadd" (ما اختاره الجدّ)
        self.members = {h: k for h, k in members.items() if k > 0}   # الصنف ← العدد
        self.share = share
        self.fard_den = share.denominator   # مقامُ الفرض **كما فُرض** (قبل ضمّ الباقي إليه) لأصل المسألة
        has_female = any(h not in MALES for h in self.members)
        self.weights = {h: (2 if (h in MALES and has_female and not equal) else 1) for h in self.members}

    @property
    def heads(self):
        return sum(self.weights[h] * k for h, k in self.members.items())


def solve(estate, madhhab=None, wasait=None):
    """حلّ التركة على مذهبٍ مسمّى أو بلا مذهب (`None`).

    `wasait` (اختياريّ): الواسطةُ ← عددُ المُدلى بهم من فروع ذوي الأرحام فيها (كم أخاً تُدلي به بناتُ الأخ).
    لا يُنظر فيه إلا حين لا وارثَ غيرُ الزوجين.
    """
    if madhhab is not None and madhhab not in MADHAHIB:
        raise ValueError(f"مذهبٌ غير معروف: {madhhab}")
    e = validate(estate)
    if not e:
        return Result(unsupported="NO_HEIRS")
    for h in SPECIAL:
        if h in e:
            return Result(unsupported=h)
    if "DHU_RAHM" in e:
        return Result(unsupported="DHAWU_AL_ARHAM")
    arham = [h for h in e if h in ARHAM]
    if arham:
        nasab = {h: k for h, k in e.items() if h not in ARHAM}
        if all(h in SPOUSES for h in nasab):
            if wasait:
                return _arham_bil_wasait(e, madhhab, wasait)
            return Result(out_of_scope="arham")
        # لا يرث ذو رحمٍ مع ذي فرضٍ (غير الزوجين) ولا عصبة: الردُّ أو بيتُ المال مقدَّمٌ عليه
        r = solve(nasab, madhhab)
        if r.solved:
            r.per_head.update({h: F(0) for h in arham})
        return r
    return _solve_nasab(e, madhhab)


def _arham_bil_wasait(e, m, wasait):
    """فروعُ البنت والأخت والأخ بعدد المُدلى بهم المسمّى — مكتوبٌ من القاعدة لا من `DhawuAlArham.kt`.

    التنزيل: تُفرض الوسائطُ ورثةً بعددهم فتُحلّ مسألتُهم، فما أصاب كلَّ جهةٍ قُسم بين فروعها بالسويّة؛ وهذا
    لا يصحّ إلا إذا عُرف ما لكلّ فرعٍ من واسطته: واسطةٌ واحدةٌ للكلّ، أو لكلّ فرعٍ واسطة. ومع أحد الزوجين:
    فرضُه كاملاً، والباقي بينهم كما لو انفردوا.
    """
    arham = {h: k for h, k in e.items() if h in ARHAM}
    line_of = {c: via for via, cs in WASAIT_LINES.items() for c in cs}
    count = {via: sum(arham.get(c, 0) for c in cs) for via, cs in WASAIT_LINES.items()}
    for via, w in wasait.items():
        if via not in WASAIT_LINES or not 1 <= w <= count[via]:
            raise ValueError(f"عددُ المُدلى بهم محال: {via}={w}")
    if any(h not in line_of for h in arham):
        return Result(out_of_scope="arham")
    lines = {via: k for via, k in count.items() if k > 0}
    # الفرعُ الواحد واسطتُه واحدةٌ ضرورةً؛ وغيرُه بلا عددٍ مسمّى خارج النطاق هنا
    w = {via: wasait.get(via, 1 if k == 1 else None) for via, k in lines.items()}
    if None in w.values():
        return Result(out_of_scope="arham")
    if m is None:
        return Result(unsupported="DHAWU_AL_ARHAM")
    if m == "HANAFI":
        return Result(out_of_scope="arham")           # القرابة: أبو يوسف بالأبدان ومحمدٌ بالأصول
    per_head = {h: F(0) for h in e}
    spouse = F(0)
    if e.get("HUSBAND"):
        spouse = F(1, 2)
        per_head["HUSBAND"] = spouse
    elif e.get("WIFE"):
        spouse = F(1, 4)
        per_head["WIFE"] = spouse / e["WIFE"]
    rest = 1 - spouse
    bayt = F(0)
    if m in ("MALIKI", "SHAFII"):
        bayt, khilaf = rest, {K_ARHAM_LA_YARITHUN}     # لا يرثون، والفاضلُ لبيت المال
    else:
        if any(w[via] not in (1, k) for via, k in lines.items()):
            return Result(unsupported="DHAWU_AL_ARHAM")   # لا يُعرف كم فرعاً لكلّ واسطة
        hyp = _solve_nasab(dict(w), "HANBALI")
        if not hyp.solved:
            return Result(out_of_scope="arham")
        for via, k in lines.items():
            jiha = hyp.per_head.get(via, F(0)) * w[via]
            if jiha == 0:
                return Result(out_of_scope="arham")
            for c in WASAIT_LINES[via]:
                if arham.get(c):
                    per_head[c] = rest * jiha / k         # بالسويّة بين الذكر والأنثى عند أحمد
        khilaf = {K_ARHAM_TANZIL}
    corrected = 1
    for v in list(per_head.values()) + [bayt]:
        corrected = lcm(corrected, v.denominator)
    return Result(per_head=per_head, bayt_al_mal=bayt, corrected=corrected, khilaf=frozenset(khilaf))


def _solve_nasab(e, m):
    n = lambda h: e.get(h, 0)  # noqa: E731
    sons, daughters = n("SON"), n("DAUGHTER")
    ss, sd, ssl = n("SON_SON"), n("SON_DAUGHTER"), n("SON_SON_LOWER")
    fb, fs, pb, ps, ms = n("FULL_BROTHER"), n("FULL_SISTER"), n("PAT_BROTHER"), n("PAT_SISTER"), n("MAT_SIBLING")
    father, mother = n("FATHER") > 0, n("MOTHER") > 0
    jadd = n("GRANDFATHER") > 0 and not father            # الجدُّ أبو الأب يُحجب بالأب وحده
    male_far = sons + ss + ssl > 0                         # فرعٌ وارثٌ ذكر
    female_far = daughters + sd > 0
    far = male_far or female_far
    ikhwa_count = fb + fs + pb + ps + ms                   # جمعُ الإخوة يحجب الأمَّ نقصاناً ولو حُجبوا
    khilaf = set()

    # ── مواضع الخلاف التي لا تُحسم بلا مذهب ─────────────────────────────────────────
    # الجدّ مع الإخوة (غير لأم) حين لا أبَ ولا فرعَ ذكر: أبو بكر وأبو حنيفة يحجبهم به كالأب،
    # وزيدٌ ومالك والشافعي وأحمد يقاسمهم.
    jadd_ikhwa = jadd and (fb + fs + pb + ps) > 0 and not male_far
    if jadd_ikhwa:
        if m is None:
            return Result(unsupported="JADD_MA_AL_IKHWA")
        khilaf.add(K_JADD_HAJB if m == "HANAFI" else K_JADD_MUQASAMA)
    zayd = jadd_ikhwa and m != "HANAFI"
    # أمّ الأب مع ابنها: يحجبها الأب عند الجمهور، وترث معه عند أحمد (حديث ابن مسعود)
    gp_with_father = n("GRANDMOTHER_PAT") > 0 and father and not mother
    if gp_with_father:
        if m is None:
            return Result(unsupported="JADDA_MAA_IBNIHA")
        khilaf.add(K_JADDA_TARITH if m == "HANBALI" else K_JADDA_MAHJUBA)

    # مَن يحجب الإخوةَ (لغير أم) حجبَ حرمان: الفرعُ الذكر، والأب، والجدُّ على قول أبي حنيفة
    ikhwa_out = male_far or father or (jadd and m == "HANAFI")
    # وولدُ الأم يحجبه كلُّ فرعٍ وارث وكلُّ أصلٍ ذكرٍ وارث
    walad_umm_out = far or father or jadd

    groups = []

    def fard(members, share, equal=False):
        members = {h: k for h, k in members.items() if k > 0}
        if members and share:
            groups.append(_Group("fard", members, share, equal))

    # ── الفروض المقدّرة ─────────────────────────────────────────────────────────────
    spouse = F(0)
    if n("HUSBAND"):
        spouse = F(1, 4) if far else F(1, 2)
        fard({"HUSBAND": 1}, spouse)
    elif n("WIFE"):
        spouse = F(1, 8) if far else F(1, 4)
        fard({"WIFE": n("WIFE")}, spouse)

    # الأم: السدسُ مع الفرع الوارث أو جمعٍ من الإخوة؛ وفي الغرّاوين ثلثُ الباقي بعد أحد الزوجين؛ وإلا الثلث
    gharrawan = mother and father and spouse and not far and ikhwa_count < 2
    if mother:
        if far or ikhwa_count >= 2:
            fard({"MOTHER": 1}, F(1, 6))
        elif gharrawan:
            fard({"MOTHER": 1}, (1 - spouse) / 3)
        else:
            fard({"MOTHER": 1}, F(1, 3))
    else:
        # الجدّات: السدسُ لهنّ واحدةً أو أكثر؛ تحجبهنّ الأم، وأمَّ الأب ابنُها إلا عند أحمد
        grans = {"GRANDMOTHER_MAT": n("GRANDMOTHER_MAT")}
        if not (father and m != "HANBALI"):
            grans["GRANDMOTHER_PAT"] = n("GRANDMOTHER_PAT")
        fard(grans, F(1, 6))

    # البنات: النصفُ للواحدة والثلثان للأكثر، إلا أن يعصّبهنّ الابن
    if daughters and not sons:
        fard({"DAUGHTER": daughters}, F(1, 2) if daughters == 1 else F(2, 3))
    # بنات الابن: كالبنات عند عدمهنّ، والسدسُ تكملةُ الثلثين مع البنت الواحدة، ويسقطن بالبنتين
    # إلا أن يعصّبهنّ ابنُ ابنٍ في درجتهنّ أو أنزلَ منهنّ (القريب المبارك) — والأنزلُ لا يعصّبها
    # إلا إذا احتاجته؛ ويحجبهنّ الابن.
    sd_fard = F(0)
    if sd and not sons and not ss:
        if daughters == 0:
            sd_fard = F(1, 2) if sd == 1 else F(2, 3)
        elif daughters == 1:
            sd_fard = F(1, 6)
        fard({"SON_DAUGHTER": sd}, sd_fard)

    # الأب والجدّ: السدسُ فرضاً مع الفرع الوارث (والباقي تعصيباً إن كان الفرع أنثى، أدناه)
    asl_father = "FATHER" if father else ("GRANDFATHER" if jadd else None)
    if asl_father and far and not zayd:
        fard({asl_father: 1}, F(1, 6))

    # ولدُ الأم: السدسُ للواحد والثلثُ للأكثر، ذكرهم كأنثاهم
    walad_umm = None
    if ms and not walad_umm_out:
        walad_umm = _Group("fard", {"MAT_SIBLING": ms}, F(1, 6) if ms == 1 else F(1, 3), equal=True)
        groups.append(walad_umm)

    # الأخوات لغير أم: لهنّ الفرضُ ما لم يُعصَّبن بأخٍ أو بفرعٍ أنثى (فيصرن عصبةً مع الغير)،
    # ومع الجدّ على قول زيد يقاسمنه (إلا الأكدرية، أدناه)
    fs_fard = F(0)
    if fs and not ikhwa_out and not zayd and not fb and not female_far:
        fs_fard = F(1, 2) if fs == 1 else F(2, 3)
        fard({"FULL_SISTER": fs}, fs_fard)
    # الأخت لأب: يحجبها الأخُ الشقيق، والشقيقةُ العصبةُ مع الغير، والشقيقتان إلا أن يعصّبها أخوها
    if ps and not ikhwa_out and not zayd and not fb and not pb and not female_far:
        if fs == 0:
            fard({"PAT_SISTER": ps}, F(1, 2) if ps == 1 else F(2, 3))
        elif fs == 1:
            fard({"PAT_SISTER": ps}, F(1, 6))

    # ── المشرّكة (الحماريّة) ─────────────────────────────────────────────────────────
    # الإخوةُ الأشقّاء عصبةٌ لم تُبقِ لهم الفروضُ شيئاً، وولدُ الأم آخذٌ الثلث: عمرُ (ومالكٌ والشافعيّ)
    # شرّكهم معهم في الثلث «هبْ أنّ أبانا كان حماراً»، وعليٌّ (وأبو حنيفة وأحمد) أسقطهم.
    fards_sum = sum((g.share for g in groups), F(0))
    mushtaraka = (walad_umm is not None and ms >= 2 and fb > 0 and not ikhwa_out and not jadd
                  and fards_sum >= 1)
    if mushtaraka:
        if m is None:
            return Result(unsupported="MUSHARRAKA")
        if m in ("MALIKI", "SHAFII"):
            khilaf.add(K_TASHRIK)
            groups.remove(walad_umm)
            fard({"MAT_SIBLING": ms, "FULL_BROTHER": fb, "FULL_SISTER": fs}, walad_umm.share, equal=True)
        else:
            khilaf.add(K_NO_TASHRIK)

    # ── الجدّ مع الإخوة على قول زيد ─────────────────────────────────────────────────
    if zayd:
        _zayd(e, m, groups, khilaf, far)
    else:
        _asaba(e, groups, khilaf, father, jadd, male_far, female_far, ikhwa_out, mushtaraka and K_TASHRIK in khilaf)

    total = sum((g.share for g in groups), F(0))
    bayt = F(0)
    radd = False
    if total < 1 and not any(g.kind != "fard" or _is_asaba_father(g) for g in groups):
        # فضلٌ بلا عاصب: الردُّ على أهل الفروض غيرِ الزوجين (أبو حنيفة وأحمد)، أو لبيت المال (مالكٌ
        # والشافعيّ على المشهور المتقدّم). وأحدُ الزوجين وحده: لا يُردّ عليه عند الأئمة الأربعة على
        # الأصل، لكنّ متأخّري الحنفية ردّوا عليه عند عدم ذوي الأرحام، والحنابلةُ يقدّمون ذوي الأرحام
        # ثم بيتَ المال — فهو موضعٌ يُعلن ولا يُحسم إلا عند مالكٍ والشافعيّ (بيت المال).
        radd_groups = [g for g in groups if not any(h in SPOUSES for h in g.members)]
        if not radd_groups:
            if m in ("MALIKI", "SHAFII"):
                khilaf.add(K_BAYT_AL_MAL)
                bayt = 1 - total
            else:
                return Result(unsupported="RADD_ALA_ZAWJ")
        elif m is None:
            return Result(unsupported="RADD")
        elif m in ("HANAFI", "HANBALI"):
            khilaf.add(K_RADD)
            radd = True
            rest = 1 - spouse
            s = sum((g.share for g in radd_groups), F(0))
            for g in radd_groups:
                g.share = g.share / s * rest
        else:
            khilaf.add(K_BAYT_AL_MAL)
            bayt = 1 - total

    total = sum((g.share for g in groups), F(0))
    # العول: إن زادت الفروض على المال نقصت كلُّها بنسبتها
    awl = total > 1
    scale = 1 / total if awl else F(1)

    per_head = {h: F(0) for h in e}
    for g in groups:
        unit = g.share * scale / g.heads
        for h in g.members:
            per_head[h] += unit * g.weights[h]

    # التصحيح: أصلُ المسألة من مقامات الفروض (أو عولُها)، ثم يُضرب في أقلّ ما يُذهب الانكسار على الرؤوس
    if radd:
        asl = 1
    else:
        asl = 1
        for g in groups:
            if g.kind == "fard" or (g.kind == "jadd" and g.jadd_fard):
                asl = lcm(asl, g.fard_den)
        if awl:
            asl = int(total * asl)
    corrected = asl
    for v in list(per_head.values()) + [bayt]:
        corrected = lcm(corrected, v.denominator)
    return Result(per_head=per_head, bayt_al_mal=bayt, corrected=corrected, khilaf=frozenset(khilaf))


def _is_asaba_father(g):
    return getattr(g, "with_residue", False)


def _asaba(e, groups, khilaf, father, jadd, male_far, female_far, ikhwa_out, tashrik):
    """التعصيب: الباقي بعد الفروض لأقرب عاصبٍ بترتيب الجهات، ومَن دونه لا شيء له."""
    n = lambda h: e.get(h, 0)  # noqa: E731
    rest = 1 - sum((g.share for g in groups), F(0))
    fb, fs, pb, ps = n("FULL_BROTHER"), n("FULL_SISTER"), n("PAT_BROTHER"), n("PAT_SISTER")
    daughters = n("DAUGHTER")
    # ترتيب العصبات بالنفس وبالغير ومع الغير، الأقربُ فالأقرب
    order = [
        {"SON": n("SON"), "DAUGHTER": daughters} if n("SON") else None,
        {"SON_SON": n("SON_SON"), "SON_DAUGHTER": n("SON_DAUGHTER")} if n("SON_SON") else None,
        # ابنُ ابن الابن يعصّب بنتَ الابن فوقه إذا لم يبقَ لها من الثلثين شيء (بنتان فأكثر)
        ({"SON_SON_LOWER": n("SON_SON_LOWER"), "SON_DAUGHTER": n("SON_DAUGHTER") if daughters >= 2 else 0}
         if n("SON_SON_LOWER") else None),
        "FATHER" if father else None,
        "GRANDFATHER" if jadd else None,
    ]
    if not ikhwa_out and not tashrik:
        order += [
            {"FULL_BROTHER": fb, "FULL_SISTER": fs} if fb else None,
            {"FULL_SISTER": fs} if (fs and female_far) else None,          # عصبةٌ مع الغير كالشقيق
            {"PAT_BROTHER": pb, "PAT_SISTER": ps} if pb else None,
            {"PAT_SISTER": ps} if (ps and female_far) else None,
        ]
    elif tashrik:
        order.append("STOP")   # الأشقّاء شُرِّكوا في الثلث فلا تعصيبَ لهم ولا لمن دونهم
    for h in ("FULL_NEPHEW", "PAT_NEPHEW", "FULL_UNCLE", "PAT_UNCLE", "FULL_COUSIN", "PAT_COUSIN"):
        order.append({h: n(h)} if n(h) else None)

    for item in order:
        if item is None:
            continue
        if item == "STOP":
            return
        if isinstance(item, str):
            # الأب أو الجدّ: مع الفرع الذكر فرضُه السدس ولا تعصيب، ومع الأنثى السدسُ والباقي، وبلا فرعٍ الباقي
            if male_far:
                continue
            existing = next((g for g in groups if item in g.members), None)
            if rest > 0:
                if existing is not None:
                    existing.share += rest
                    existing.with_residue = True
                else:
                    g = _Group("asaba", {item: 1}, rest)
                    groups.append(g)
            return
        members = {h: k for h, k in item.items() if k > 0}
        if rest > 0:
            groups.append(_Group("asaba", members, rest))
        return


def _zayd(e, m, groups, khilaf, far):
    """الجدّ مع الإخوة لغير أم على قول زيد (مالك والشافعي وأحمد)."""
    n = lambda h: e.get(h, 0)  # noqa: E731
    fb, fs, pb, ps = n("FULL_BROTHER"), n("FULL_SISTER"), n("PAT_BROTHER"), n("PAT_SISTER")
    others = sum((g.share for g in groups), F(0))
    # الأكدرية: زوجٌ وأمٌّ وجدٌّ وأختٌ (شقيقةٌ أو لأب) وحدها — يُفرض لها النصف وللجدّ السدس فتعول
    # إلى تسعة، ثم يُجمع نصيباهما فيُقسم بينهما للذكر مثل حظّ الأنثيين (من 27). والمعتبرُ مَن يرث
    # فعلاً: المحجوبُ (ابنُ عمٍّ بالجدّ، أو جدّةٌ بالأم) لا يُخرجها عن صورتها.
    takers = {h for g in groups for h in g.members}
    if (n("HUSBAND") and n("MOTHER") and not far and fb + pb == 0 and fs + ps == 1
            and takers == {"HUSBAND", "MOTHER"}):
        khilaf.add(K_AKDARIYYA)
        sister = "FULL_SISTER" if fs else "PAT_SISTER"
        g = _Group("jadd", {"GRANDFATHER": 1, sister: 1}, F(1, 6) + F(1, 2))
        g.jadd_fard, g.fard_den = True, 6
        groups.append(g)
        return
    rest = 1 - others
    # المالكيّة وشبهها (مالكٌ وحده): زوجٌ وأمٌّ أو جدّةٌ وجدٌّ وولدا أمٍّ فأكثر وإخوةٌ لأبٍ أو أشقّاء —
    # لولا الجدُّ لأخذ ولدُ الأمّ الثلث ولم يبقَ للإخوة شيء، فيقول الجدّ: أنا أحجب ولدَ الأمّ فآخذ ثلثهم.
    # والعلّة أنّ الإخوة لولا الجدُّ **لم يرثوا شيئاً**: فهي في الإخوة العصبة لا في أعيان الذكور — الأختُ
    # مع أخيها (عصبةً بالغير) كهو، والأختُ لأبٍ مع الشقيق محجوبةٌ به. أمّا الشقيقةُ مع الأخ لأب فلها
    # النصفُ فرضاً لولا الجدّ (فتعول المسألة)، فليست مالكيّةً بل على قول زيد.
    # ولا فرعَ وارث: ولدُ الأم محجوبٌ بالفرع أصلاً فلا يبقى للجدّ ما «يأخذه عنهم».
    if (m == "MALIKI" and not far and n("HUSBAND") and (n("MOTHER") or n("GRANDMOTHER_MAT") or n("GRANDMOTHER_PAT"))
            and n("MAT_SIBLING") >= 2 and (fb > 0 or (fs == 0 and pb > 0))):
        khilaf.add(K_MALIKIYYA)
        g = _Group("jadd", {"GRANDFATHER": 1}, rest)
        g.jadd_fard, g.fard_den = True, 3
        groups.append(g)
        return
    # للجدّ الأحظُّ: المقاسمةُ (يُعدّ كأخ، والأشقّاءُ يعدّون الإخوةَ لأبٍ عليه)، وثلثُ المال إن لم يكن
    # صاحبُ فرض؛ ومع صاحب الفرض الأحظُّ من المقاسمة وثلثِ الباقي وسدسِ جميع المال.
    heads = 2 + 2 * (fb + pb) + fs + ps
    muqasama = rest * F(2, heads) if rest > 0 else F(0)
    if others == 0:
        options = [(muqasama, False), (F(1, 3), True)]
    else:
        options = [(muqasama, False), (rest / 3, True), (F(1, 6), True)]
    best = max(o[0] for o in options)
    # عند التساوي يُذكر الفرضُ المقدَّر في الأصل (لا يغيّر نصيباً)
    is_fard = not any(o[0] == best and not o[1] for o in options)
    g = _Group("jadd", {"GRANDFATHER": 1}, best)
    g.jadd_fard = is_fard
    groups.append(g)
    s = rest - best
    if s <= 0:
        return
    if (fb + fs) and (pb + ps):
        khilaf.add(K_MUADDA)
    if fb:
        # الشقيقُ يستردّ ما للإخوة لأب كلَّه
        groups.append(_Group("asaba", {"FULL_BROTHER": fb, "FULL_SISTER": fs}, s))
    elif fs:
        # الشقيقةُ تأخذ إلى تمام فرضها (النصف، أو الثلثين للأكثر) وما فضل للإخوة لأب؛ ومع البنت عصبةٌ
        # مع الغير فتأخذ الباقي كلّه (ولا يبلغ الباقي هنا فرضَها أصلاً)
        cap = F(1, 2) if fs == 1 else F(2, 3)
        take = s if (pb + ps == 0 or far) else min(s, cap)
        groups.append(_Group("asaba", {"FULL_SISTER": fs}, take))
        if s - take > 0:
            groups.append(_Group("asaba", {"PAT_BROTHER": pb, "PAT_SISTER": ps}, s - take))
    else:
        groups.append(_Group("asaba", {h: k for h, k in (("PAT_BROTHER", pb), ("PAT_SISTER", ps)) if k}, s))


# ── المناسخة الواحدة (2026-10-27) ────────────────────────────────────────────────────────
@dataclass
class Munasakha:
    """ناتجُ المناسخة: كلُّ سهمٍ هنا **سهمُ الرأس من الجامعة** عدداً صحيحاً.

    `state` كما يُصدّره الحلّال: `("u1", رمز)` الأولى لم تُحلّ · `("nosahm",)` لا سهمَ للميّت الثاني فيها فلا
    مناسخة · `("u2", رمز)` الثانية لم تُحلّ · `("ok",)` حُلّتا. و`out_of_scope` ما خرج عن نطاق هذا المرجع.
    """
    r1: Result
    r2: Result
    state: tuple = ("ok",)
    siham: int = 0                                   # سهامُ الميّت الثاني (رأساً) من مصحّ الأولى
    nisba: str | None = None                         # "INQISAM" · "TAWAFUQ" · "TABAYUN"
    wafq: int = 0                                    # القاسمُ المشترك بين سهامه ومسألته
    first_mult: int = 0                              # ما تُضرب فيه سهامُ الأولى
    second_mult: int = 0                             # ما تُضرب فيه سهامُ الثانية
    jamia: int = 0
    first: dict = field(default_factory=dict)        # صنفٌ بقي من ورثة الأولى ← سهمُ رأسه من الجامعة
    second: dict = field(default_factory=dict)       # صنفٌ من ورثة الثانية ← سهمُ رأسه من الجامعة
    bayt: int = 0                                    # سهامُ بيت المال من الجامعة
    out_of_scope: str | None = None

    @property
    def solved(self):
        return self.state == ("ok",) and self.out_of_scope is None


def _siham(r: Result, h: str) -> int:
    """سهامُ رأسٍ من مصحّ مسألته: نصيبُه من التركة × المصحّ (عددٌ صحيحٌ ضرورةً)."""
    v = r.per_head.get(h, F(0)) * r.corrected
    assert v.denominator == 1, (h, v)
    return int(v)


def munasakha(first, deceased, second, madhhab=None):
    """المناسخة كما في كتب الفرائض (المغني، كتاب الفرائض ص90؛ والرحبيّة):

    ١. صحِّح مسألةَ الميّت الأوّل، واعرف سهامَ الميّت الثاني منها (وهو رأسٌ واحدٌ من صنفه).
    ٢. صحِّح مسألتَه بورثته.
    ٣. قابِل سهامَه بمصحّ مسألته: فإن **انقسمت** عليه صحّتا ممّا صحّت منه الأولى؛ وإلّا فإن **وافقته** ضربتَ
       وفقَ مسألته في الأولى، وإن **باينته** ضربتَ مسألتَه كلَّها فيها — فما بلغ فهو الجامعة.
    ٤. مَن له شيءٌ من الأولى أخذه مضروباً فيما ضُربت فيه، ومَن له شيءٌ من الثانية أخذه مضروباً في وفق سهام
       الميّت (أو في سهامه كلِّها عند التباين، أو في خارج قسمتها على مسألته عند الانقسام).

    والأولى إن لم تُحسم أُعلنت برمزها، وكذا الثانية؛ والميّتُ الذي لا سهمَ له فيها لا مناسخةَ بموته.
    """
    if first.get(deceased, 0) < 1:
        raise ValueError(f"الميّت الثاني ليس من ورثة الأولى: {deceased}")
    r1, r2 = solve(first, madhhab), solve(second, madhhab)
    if r1.out_of_scope:
        return Munasakha(r1, r2, out_of_scope=r1.out_of_scope)
    if r1.unsupported:
        return Munasakha(r1, r2, state=("u1", r1.unsupported))
    siham = _siham(r1, deceased)
    if siham == 0:
        return Munasakha(r1, r2, state=("nosahm",))
    if r2.out_of_scope:
        return Munasakha(r1, r2, out_of_scope=r2.out_of_scope)
    if r2.unsupported:
        return Munasakha(r1, r2, state=("u2", r2.unsupported), siham=siham)
    c1, c2 = r1.corrected, r2.corrected
    if siham % c2 == 0:                                   # تنقسم سهامُه على مسألته
        nisba, wafq, first_mult, second_mult = "INQISAM", c2, 1, siham // c2
    elif gcd(siham, c2) > 1:                              # توافق: وفقُ المسألة ووفقُ السهام
        w = gcd(siham, c2)
        nisba, wafq, first_mult, second_mult = "TAWAFUQ", w, c2 // w, siham // w
    else:                                                 # تباين: المسألةُ كلُّها والسهامُ كلُّها
        nisba, wafq, first_mult, second_mult = "TABAYUN", 1, c2, siham
    res = Munasakha(r1, r2, siham=siham, nisba=nisba, wafq=wafq, first_mult=first_mult,
                    second_mult=second_mult, jamia=c1 * first_mult)
    for h, k in first.items():
        heads = k - (1 if h == deceased else 0)
        if heads > 0 and h in r1.per_head:
            res.first[h] = _siham(r1, h) * first_mult
    for h in second:
        if h in r2.per_head:
            res.second[h] = _siham(r2, h) * second_mult
    res.bayt = int(r1.bayt_al_mal * c1) * first_mult + int(r2.bayt_al_mal * c2) * second_mult
    return res


def munasakha_mal(res: Munasakha, heritable: F, mawquf: F) -> dict:
    """قسمةُ مال الأوّل بسهام الجامعة: نصيبُ الرأس = المال × سهمُه ÷ الجامعة (والموقوفُ إن رُدّ كذلك).

    وموقوفٌ على الإجازة مع بيت مالٍ في الجامعة لا يُقسم: مَن يُجيز عن بيت المال؟ (`WASIYYA_MAA_BAYT_AL_MAL`).
    المفاتيحُ مفاتيحُ الحلّال: `first:<صنف>` و`second:<صنف>` و`bayt_al_mal`.
    """
    if mawquf > 0 and res.bayt > 0:
        return {"unsupported": "WASIYYA_MAA_BAYT_AL_MAL"}
    keys = {f"first:{h}": v for h, v in res.first.items()} | {f"second:{h}": v for h, v in res.second.items()}
    if res.bayt:
        keys["bayt_al_mal"] = res.bayt
    return {"unsupported": None,
            "per_head": {k: heritable * v / res.jamia for k, v in keys.items()},
            "refused": {k: mawquf * v / res.jamia for k, v in keys.items()}}


# ── الحقوقُ قبل الوصايا والإرث: التجهيزُ والدينُ المتعلّق بالعين والدينُ المرسَل (D-227) ──────────────
# مرآةُ طبقة التركة (`TarikaSolver`) في ترتيب هذه الحقوق وحده، مكتوبةً من القاعدة: الحقوقُ طابورٌ يُقضى
# كلٌّ منها بقدر ما بقي من التركة، وترتيبُ الطابور هو موضعُ الخلاف حين لا تكفي التركةُ التجهيزَ والمتعلّقَ
# بالعين معاً — فإن كفتهما فلا أثرَ للترتيب (التجهيزُ ثم الدينُ كلُّه).
K_DAYN_AL_AYN_AWWALAN = "khilaf:dayn_al_ayn_qabla_al_tajhiz"   # المالكيّة والشافعيّة (الخرشي ص198 · الباجوري ص44)
K_TAJHIZ_AWWALAN = "khilaf:al_tajhiz_qabla_dayn_al_ayn"        # الحنابلة (الشرح الكبير ص4)
T_TAJHIZ = "tarika:tajhiz"
T_TAJHIZ_LA_YAKFI = "tarika:al_tarika_la_takfi_al_tajhiz"
T_DAYN = "tarika:dayn"
T_ISTIGHRAQ = "tarika:istighraq_al_dayn"
HUQUQ_CODES = (K_DAYN_AL_AYN_AWWALAN, K_TAJHIZ_AWWALAN, T_TAJHIZ, T_TAJHIZ_LA_YAKFI, T_DAYN, T_ISTIGHRAQ)
# مَن يقدّم ماذا: والحنفيّةُ لا نصَّ لهم في المخزن، فهم وبلا مذهبٍ سواءٌ: يُعلن ولا يُرجَّح
_AWWAL = {"MALIKI": K_DAYN_AL_AYN_AWWALAN, "SHAFII": K_DAYN_AL_AYN_AWWALAN, "HANBALI": K_TAJHIZ_AWWALAN}


def huquq(gross: int, funeral: int = 0, debts: int = 0, secured: int = 0, madhhab: str | None = None) -> dict:
    """ما يُقضى من التركة قبل الوصايا: `funeral_paid` · `funeral_unpaid` · `debts_paid` · `debts_unpaid` (المرسلُ
    والمتعلّقُ بالعين معاً) · `baqi` · `istighraq` · `codes` بترتيب القضاء — أو `{"unsupported": "DAYN_BI_AYN"}`."""
    khilaf = None
    if secured > 0 and funeral > 0 and funeral + secured > gross:   # ولا تزاحمَ بلا تجهيز: ذاك استغراق (D-236)
        khilaf = _AWWAL.get(madhhab)
        if khilaf is None:
            return {"unsupported": "DAYN_BI_AYN"}
    if khilaf == K_DAYN_AL_AYN_AWWALAN:
        queue = (("ayn", secured), ("tajhiz", funeral), ("mursal", debts))
    else:
        queue = (("tajhiz", funeral), ("ayn", secured), ("mursal", debts))
    left, paid, codes = gross, {}, [khilaf] if khilaf else []
    for name, amount in queue:
        paid[name] = min(amount, left)
        left -= paid[name]
        code = T_TAJHIZ if name == "tajhiz" else T_DAYN
        if paid[name] > 0 and code not in codes:
            codes.append(code)
        if name == "tajhiz" and paid[name] < amount:
            codes.append(T_TAJHIZ_LA_YAKFI)
    owed = debts + secured
    if left == 0 and owed > 0:
        codes.append(T_ISTIGHRAQ)
    return {"unsupported": None, "funeral_paid": paid["tajhiz"], "funeral_unpaid": funeral - paid["tajhiz"],
            "debts_paid": paid["ayn"] + paid["mursal"], "debts_unpaid": owed - paid["ayn"] - paid["mursal"],
            "baqi": left, "istighraq": left == 0, "codes": codes}
