"""Charge les fonctions de notebooks/05_integration/05_1_pipeline.ipynb hors de Jupyter.

L'API et le tableau de bord réutilisent ainsi exactement le code des notebooks, sans le recopier."""
import json
import re
from pathlib import Path

import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "data" / "results"
RUN_LINE = re.compile(r'^%run "\{(?:ROOT|NB)\}/(?:notebooks/)?(.+?\.ipynb)"', re.M)
TESTS = re.compile(r"^run_tests\(.*?\)\s*\Z", re.M | re.S)


def _run_notebook(rel: str, ns: dict, done: set) -> None:
    """Exécute les cellules de code d'un notebook dans `ns`, en suivant ses %run, sans lancer ses tests."""
    if rel in done:
        return
    done.add(rel)
    path = ROOT / "notebooks" / rel
    for cell in json.loads(path.read_text(encoding="utf-8"))["cells"]:
        source = "".join(cell["source"])
        if cell["cell_type"] != "code":
            continue
        dependencies = RUN_LINE.findall(source)
        if dependencies:                       # cellule d'initialisation : on suit les %run
            for dependency in dependencies:
                _run_notebook(dependency, ns, done)
        else:
            exec(compile(TESTS.sub("", source), str(path), "exec"), ns)


def load_pipeline() -> dict:
    """Retourne les fonctions du pipeline : analyze_call, ask, save_result..."""
    ns = {"__name__": "voicemind_pipeline"}
    _run_notebook("05_integration/05_1_pipeline.ipynb", ns, set())
    ns["cfg_asr"]["model"] = ns["cfg_asr"]["demo_model"]     # modèle léger pour une démo sur CPU
    return ns


def analyze_file(ns: dict, path, call_id: str) -> dict:
    """Analyse un fichier audio : méthode « channels » si stéréo, « alternate » si mono."""
    stereo = sf.info(str(path)).channels == 2
    result = ns["analyze_call"](path, "channels" if stereo else "alternate")
    result["call_id"] = call_id
    if not stereo:
        result["warnings"].append("audio mono : séparation client / agent approximative (méthode alternate)")
    return result
