# -*- coding: utf-8 -*-
"""Remove wormuzz.dispersion from WG + Mir Tanks installers (always purge leftovers)."""
from __future__ import print_function
import os
import re
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INSTALLER = os.path.join(ROOT, "installer")


def _must(ok, msg):
    if not ok:
        raise SystemExit("FAIL: " + msg)
    print("OK", msg)


def _rep_exact(text, old, new, label):
    n = text.count(old)
    _must(n >= 1, "missing (%d): %s" % (n, label))
    return text.replace(old, new, 1 if n == 1 else n)


def _renumber_cases(text, start_old, end_old, label):
    """Renumber case labels from end_old down to start_old: N -> N-1."""
    for old_n in range(end_old, start_old - 1, -1):
        old = "    %d: Txt :=" % old_n
        new = "    %d: Txt :=" % (old_n - 1)
        _must(old in text, "%s case %d" % (label, old_n))
        text = text.replace(old, new, 1)
        print("OK renumber", old_n, "->", old_n - 1, label)
    return text


def patch_wg(path):
    bak = path + ".bak_pre_remove_dispersion"
    if not os.path.isfile(bak):
        shutil.copy2(path, bak)
        print("backup:", bak)
    text = open(path, "r", encoding="utf-8-sig").read()

    text = _rep_exact(
        text,
        '#define DispersionMod "wormuzz.dispersion.wotmod"\n',
        "",
        "wg define",
    )
    text = _rep_exact(
        text,
        'Name: "rvf\\dispersion"; Description: "  \u2022 \u0423\u043c\u0435\u043d\u044c\u0448\u0435\u043d\u0438\u0435 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u043f\u0440\u0438\u0446\u0435\u043b\u0430 (wormuZZ)"; Types: custom\n',
        "",
        "wg component",
    )
    text = _rep_exact(
        text,
        "; \u0423\u043c\u0435\u043d\u044c\u0448\u0435\u043d\u0438\u0435 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u043f\u0440\u0438\u0446\u0435\u043b\u0430 (wormuZZ.dispersion) \u2014 \u00d70.5814, \u0411\u0415\u0417 collide/\u043b\u0438\u043f\u043a\u043e\u0441\u0442\u0438; Pruszko purge on install\n"
        'Source: "{#DispersionMod}"; DestDir: "{code:GetModsDir}"; Components: "rvf\\dispersion"; Flags: ignoreversion\n',
        "",
        "wg source+comment",
    )
    # gameface Components OR (two Source lines)
    text = text.replace(
        "or rvf\\dispersion or rvf\\smartcoach",
        "or rvf\\smartcoach",
    )
    _must("rvf\\dispersion" not in text.split("[Code]")[0] or 'Components: "rvf\\dispersion"' not in text,
          "wg Files section no dispersion install")
    # preview keys
    text = _rep_exact(
        text,
        "Keys.CommaText := 'mods,f10,wintik,clearshot,gunmarks,hits,dispersion,responsive,baldist,xpfilter,nidin,smartcoach,xvm,tach,capture';",
        "Keys.CommaText := 'mods,f10,wintik,clearshot,gunmarks,hits,responsive,baldist,xpfilter,nidin,smartcoach,xvm,tach,capture';",
        "wg preview keys",
    )
    # help case 6 (dispersion description) — multiline
    m = re.search(
        r"    6: Txt := 'Уменьшение размера прицела \(wormuZZ\.dispersion[^']*'.*?';\n",
        text,
        flags=re.S,
    )
    _must(m is not None, "wg help case 6")
    text = text[: m.start()] + text[m.end() :]
    print("OK wg help case 6 removed")
    text = _renumber_cases(text, 7, 14, "wg")

    text = _rep_exact(
        text,
        "WizardSelectComponents('rvf,rvf\\core,rvf\\wintik,rvf\\clearshot,rvf\\gunmarks,rvf\\hits,rvf\\dispersion,rvf\\responsive,rvf\\baldist,rvf\\xpfilter,rvf\\nidin,xvm,xvm\\tachometer,xvm\\capturesound,!rvf\\smartcoach');",
        "WizardSelectComponents('rvf,rvf\\core,rvf\\wintik,rvf\\clearshot,rvf\\gunmarks,rvf\\hits,rvf\\responsive,rvf\\baldist,rvf\\xpfilter,rvf\\nidin,xvm,xvm\\tachometer,xvm\\capturesound,!rvf\\smartcoach');",
        "wg WizardSelect",
    )
    text = _rep_exact(
        text,
        "  // Always purge Pruszko dispersion — replaced by wormuzz.dispersion\n"
        "  DeleteMaskInAllModsVersions('pruszko.dispersion_reticle_*.wotmod');\n"
        "  DeleteMaskInRel(ModsRel, 'pruszko.dispersion_reticle_*.wotmod');\n"
        "  if not WizardIsComponentSelected('rvf\\dispersion') then\n"
        "    DeleteMaskInRel(ModsRel, 'wormuzz.dispersion*.wotmod');\n",
        "  // Pruszko dispersion + wormuzz.dispersion сняты из модпака — удаляем всегда.\n"
        "  DeleteMaskInAllModsVersions('pruszko.dispersion_reticle_*.wotmod');\n"
        "  DeleteMaskInRel(ModsRel, 'pruszko.dispersion_reticle_*.wotmod');\n"
        "  DeleteMaskInAllModsVersions('wormuzz.dispersion*.wotmod');\n"
        "  DeleteMaskInRel(ModsRel, 'wormuzz.dispersion*.wotmod');\n",
        "wg always-purge dispersion",
    )
    text = _rep_exact(
        text,
        "  Result := WizardIsComponentSelected('rvf\\wintik') or\n"
        "    WizardIsComponentSelected('rvf\\gunmarks') or WizardIsComponentSelected('rvf\\dispersion');",
        "  Result := WizardIsComponentSelected('rvf\\wintik') or\n"
        "    WizardIsComponentSelected('rvf\\gunmarks') or WizardIsComponentSelected('rvf\\smartcoach') or\n"
        "    WizardIsComponentSelected('xvm\\capturesound');",
        "wg GameFaceSelected",
    )
    _must('Name: "rvf\\dispersion"' not in text, "wg no component")
    _must("Components: \"rvf\\dispersion\"" not in text, "wg no Source component")
    _must("WizardIsComponentSelected('rvf\\dispersion')" not in text, "wg no conditional select")
    open(path, "w", encoding="utf-8", newline="\r\n").write(text)
    print("wrote", path)


def patch_mt(path):
    bak = path + ".bak_pre_remove_dispersion"
    if not os.path.isfile(bak):
        shutil.copy2(path, bak)
        print("backup:", bak)
    text = open(path, "r", encoding="utf-8-sig").read()

    text = _rep_exact(
        text,
        'Name: "rvf\\dispersion"; Description: "  \u2022 \u0423\u043c\u0435\u043d\u044c\u0448\u0435\u043d\u0438\u0435 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u043f\u0440\u0438\u0446\u0435\u043b\u0430 (wormuZZ)"; Types: custom\n',
        "",
        "mt component",
    )
    text = _rep_exact(
        text,
        "; \u041a\u0440\u0443\u0433 \u0441\u0432\u0435\u0434\u0435\u043d\u0438\u044f \u00d70.5814 \u0438 \u0435\u0433\u043e \u043c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u044b\u0439 \u0440\u0430\u0437\u043c\u0435\u0440 (wormuzz.dispersion 0.1.3); Pruszko purge on install\n"
        'Source: "mir_tanki_mods\\dispersion\\mods\\payload\\wormuzz.dispersion.mtmod"; DestDir: "{code:GetModsDir}"; Components: "rvf\\dispersion"; Flags: ignoreversion\n',
        "",
        "mt source+comment",
    )
    text = _rep_exact(
        text,
        "Keys.CommaText := 'mods,f10,wintik,clearshot,gunmarks,hits_lesta,dispersion,responsive,baldist,xpfilter,nidin,smartcoach,xvm,expromt,tach,capture';",
        "Keys.CommaText := 'mods,f10,wintik,clearshot,gunmarks,hits_lesta,responsive,baldist,xpfilter,nidin,smartcoach,xvm,expromt,tach,capture';",
        "mt preview keys",
    )
    m = re.search(
        r"    6: Txt := 'Уменьшение размера прицела \(wormuZZ\.dispersion[^']*'.*?';\n",
        text,
        flags=re.S,
    )
    _must(m is not None, "mt help case 6")
    text = text[: m.start()] + text[m.end() :]
    print("OK mt help case 6 removed")
    text = _renumber_cases(text, 7, 15, "mt")

    text = _rep_exact(
        text,
        "WizardSelectComponents('rvf,rvf\\core,rvf\\wintik,rvf\\clearshot,rvf\\gunmarks,rvf\\hits,rvf\\dispersion,rvf\\responsive,rvf\\baldist,rvf\\xpfilter,rvf\\nidin,xvm,xvm\\expromt,xvm\\tachometer,xvm\\capturesound,!rvf\\smartcoach');",
        "WizardSelectComponents('rvf,rvf\\core,rvf\\wintik,rvf\\clearshot,rvf\\gunmarks,rvf\\hits,rvf\\responsive,rvf\\baldist,rvf\\xpfilter,rvf\\nidin,xvm,xvm\\expromt,xvm\\tachometer,xvm\\capturesound,!rvf\\smartcoach');",
        "mt WizardSelect",
    )
    text = _rep_exact(
        text,
        "  if not WizardIsComponentSelected('rvf\\dispersion') then\n"
        "    DeleteMaskInRel(ModsRel, 'wormuzz.dispersion*.mtmod');\n",
        "  // Круг сведения (wormuzz.dispersion) снят из модпака — удаляем всегда.\n"
        "  DeleteMaskInRel(ModsRel, 'wormuzz.dispersion*.mtmod');\n",
        "mt always-purge dispersion",
    )
    _must('Name: "rvf\\dispersion"' not in text, "mt no component")
    _must("Components: \"rvf\\dispersion\"" not in text, "mt no Source component")
    _must("WizardIsComponentSelected('rvf\\dispersion')" not in text, "mt no conditional select")
    open(path, "w", encoding="utf-8", newline="\r\n").write(text)
    print("wrote", path)


def main():
    patch_wg(os.path.join(INSTALLER, "installer.iss"))
    patch_mt(os.path.join(INSTALLER, "installer_mirtanks.iss"))
    print("done")


if __name__ == "__main__":
    main()
