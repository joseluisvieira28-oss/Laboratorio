import csv
import datetime as dt
import decimal
import json
import re
from pathlib import Path

FOMC = dt.datetime.fromisoformat("2026-12-09T19:00:00+00:00")
ROOT = Path("research/cpi_diamante_001")
MAGNITUDE = r"([\d.]+)\s+percent"
DIRECTION = r"(increased|rose|advanced|decreased|declined|fell|dropped)"


def parse_description(text, clause):
    match = re.search(clause + r".{0,48}?\b" + DIRECTION + r"\s+" + MAGNITUDE, text, re.I)
    if not match:
        return None
    direction, magnitude = match.groups()
    sign = -1 if direction.lower() in {"decreased", "declined", "fell", "dropped"} else 1
    return decimal.Decimal(magnitude) * sign


def surprises(release):
    consensus = {"headline_mom_pct": "-0.1", "headline_yoy_pct": "3.7",
                 "core_mom_pct": "0.2", "core_yoy_pct": "2.9"}
    text = (release or {}).get("release_excerpt", "").replace("’", "'")
    intro = text.split("The energy index", 1)[0] if "The energy index" in text else text
    headline = parse_description(intro, r"Consumer Price Index for All Urban Consumers\s*\(CPI-U\)")
    headline_y = parse_description(intro, r"(?:the )?all items index")
    core_sentences = [s for s in re.split(r"(?<=[a-z%])\.\s+", text, flags=re.I) if "all items less food and energy" in s.lower()]
    core, core_y = None, None
    for sentence in core_sentences:
        if re.search(r"12.month|past year|over the year", sentence, re.I):
            core_y = core_y if core_y is not None else parse_description(sentence, "all items less food and energy")
        elif re.search(r"in November|seasonally adjusted", sentence, re.I):
            core = core if core is not None else parse_description(sentence, "all items less food and energy")
    actual = dict(zip(consensus, (headline, headline_y, core, core_y)))
    return {field: {"consensus_pct": median, "official_pct": str(actual[field]) if actual[field] is not None else None,
                    "surprise_pp": str(actual[field] - decimal.Decimal(median)) if actual[field] is not None else None}
            for field, median in consensus.items()}


def fomc_oi(folder):
    output = {}
    for path in folder.glob("vision_um_metrics_*.csv"):
        measured = []
        with path.open(newline="") as handle:
            for row in csv.DictReader(handle):
                try:
                    stamp = dt.datetime.fromisoformat(row["create_time"]).replace(tzinfo=dt.timezone.utc)
                    value = float(row["sum_open_interest"])
                except (KeyError, TypeError, ValueError):
                    continue
                measured.append((stamp, value))
        results = {}
        for title, offset in [("baseline", -5)] + [(f"T+{k}", k) for k in (1, 5, 15, 30, 60, 120)]:
            cutoff = FOMC + dt.timedelta(minutes=offset)
            usable = [(stamp, value) for stamp, value in measured if dt.timedelta(0) <= cutoff - stamp <= dt.timedelta(minutes=5)]
            if usable:
                stamp, value = max(usable)
                results[title] = {"source_utc": stamp.isoformat(), "open_interest": value}
        output[path.stem] = results
    return output


def load(path):
    return json.loads(path.read_text()) if path.exists() else {}


def main():
    analysis = load(Path("final-analysis/cpi-summary.json"))
    macro = load(Path("final-macro/summary.json"))
    found = surprises(macro.get("bls"))
    evidence = {
        "verdict": "INCONCLUSIVO",
        "cpi_macro_surprises_to_cross_check": found,
        "cpi": analysis,
        "macro": macro,
        "fomc_open_interest": fomc_oi(Path("final-fomc")),
    }
    ROOT.joinpath("closeout_evidence.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    lines = [
        "# CPI-DIAMANTE-001 — Fecho automático", "", "Veredito científico e económico: INCONCLUSIVO.",
        "Um evento permite observar a reação e estimar cenários condicionais. A classificação H03/H04 requer dados adicionais e os gates congelados.",
        "", "## Publicação e surpresa", "",
        "| Rubrica | Consenso Reuters (%) | BLS extraído (%) | Surpresa (p.p.) |",
        "|---|---:|---:|---:|",
    ]
    for name, row in found.items():
        lines.append("| " + " | ".join([name] + [str(row[x]) if row[x] is not None else "Indisponível" for x in ("consensus_pct", "official_pct", "surprise_pp")]) + " |")
    bls = (macro.get("bls") or {}).get("url")
    lines.extend(["", "Extração automática sujeita à conferência com o texto BLS original." if bls else "O coletor macro não confirmou acesso à publicação BLS.",
                  bls or "https://www.bls.gov/news.release/archives/cpi_12102026.htm", "", "## Captura e execução", ""])
    if analysis:
        lines.append(f"Mensagens capturadas e recontadas com SHA-256: {sum(analysis['counts'].values()):,}.")
        lines.append("")
        for key, data in analysis["markets"].items():
            values = data["samples"]
            horizons = ", ".join(f"{p} {v['return_bps']:.2f} pb" for p, v in values.items() if v["return_bps"] is not None)
            result = ", ".join(f"{x['capital_usdt']} USDT: {x['net_usdt']:.4f} USDT" for x in data["shadow_ioc_spot"])
            lines.append(f"- {key}. {horizons or 'Horizontes sem preços válidos.'} H01={data['H01']}, H02={data['H02']}. {result or 'Sem cenário spot executável calculado.'}")
    else:
        lines.append("Sem análise CPI final confirmada. Consultar o run de captura e o replay.")
    lines.extend(["", "## Artefactos", "",
                  "- https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/48553367000",
                  "- https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/48554004265",
                  "- https://github.com/joseluisvieira28-oss/Laboratorio/actions/runs/48553625445",
                  "- STATUS.md contém os retornos FOMC verificados e os limites de cobertura.",
                  "- closeout_evidence.json contém os valores por mercado, contagens, OI FOMC e a referência original do BLS, quando disponível.", ""])
    ROOT.joinpath("CLOSEOUT.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main()
