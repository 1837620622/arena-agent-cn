"""通过原生 Arena 依次检查、求解和导图，返回结构化验收结果。"""

from hashlib import sha256
import math
from pathlib import Path

from . import core


def validate(a, model, replications=1, png_path=None, view_name=None, pixels_per_unit=None, *, timeout=None,
             width=None, height=None, dpi=None, preset=None):
    from .snapshot import DEFAULT_DPI, check_dpi, size_options
    if type(replications) is not int or replications < 1:
        raise core.ArenaError("replications must be a positive integer")
    width, height = size_options(width, height, preset)
    dpi = DEFAULT_DPI if dpi is None else check_dpi(dpi)
    if png_path is None and (view_name is not None or pixels_per_unit is not None or width is not None
                             or height is not None or dpi != DEFAULT_DPI):
        raise core.ArenaError("provide png_path to use export options")
    if png_path is not None and Path(png_path).suffix.lower() != ".png":
        raise core.ArenaError("png_path must end in .png")
    if pixels_per_unit is not None and (not math.isfinite(pixels_per_unit) or pixels_per_unit <= 0):
        raise core.ArenaError("pixels_per_unit must be positive and finite")
    if pixels_per_unit is not None and (width is not None or height is not None):
        raise core.ArenaError("give either pixels_per_unit or width/height, not both")
    path = Path(model).resolve()
    if not path.is_file():
        raise core.ArenaError(f"no such model file: {path}")
    # Arena 14 在完成态仍保留运行模式，原生 Check 前必须退出该状态。
    core.end_other_runs(a, operation="validation")
    m = core.open_model(a, str(path))
    if view_name is not None and view_name not in core.named_view_regions(m):
        raise core.ArenaError(f"unknown named view {view_name!r}; list the model views first")
    initial_hash = sha256(path.read_bytes()).digest()
    status = core.info(a)
    result = {"ok": False, "model": str(path), "arena_version": status["version"],
              "compatibility_mode": status["compatibility_mode"]}
    checked = result["check"] = core.check(a, str(path))
    if checked["ok"]:
        replay = core.run(a, str(path), reps=replications, timeout=timeout)
        run_ok = (replay["ok"] and replay.get("replications") == replications
                  and bool(replay.get("results_source")) and bool(replay.get("statistics")))
        result["run"] = {
            "ok": run_ok,
            "replications": replay.get("replications"),
            "end_time": replay.get("end_time"),
            "results_source": replay.get("results_source"),
            "statistics_count": len(replay.get("statistics", {})),
            "errors": replay["errors"],
            "results_note": replay.get("results_note"),
        }
        if replay.get("timed_out"):
            result["run"]["timed_out"] = True
        result["ok"] = run_ok and not checked["layout_warnings"]
        if run_ok and png_path is not None:
            from .snapshot import snapshot
            try:
                result["screenshot"] = snapshot(a, str(path), png_path, ppu=pixels_per_unit, view_name=view_name,
                                                width=width, height=height, dpi=dpi)
            except (core.ArenaError, OSError) as exc:
                result["screenshot"] = {"error": str(exc)}
                result["ok"] = False
    result["model_file_unchanged"] = sha256(path.read_bytes()).digest() == initial_hash
    result["ok"] = result["ok"] and result["model_file_unchanged"]
    return result
